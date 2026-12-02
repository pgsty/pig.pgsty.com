---
title: "pig pitr"
description: "用 pgBackRest 备份把 PostgreSQL 实例回退到指定时间点，服务的停止与启动一并处理"
weight: 185
icon: fas fa-clock-rotate-left
categories: [参考]
tags: [pitr, pgbackrest]
---

有人执行了不带 `WHERE` 的 `DELETE`，或者 09:30 上线了一个有问题的数据迁移。只要有 pgBackRest
备份和持续的 WAL 归档，就能把 PostgreSQL 恢复到它们覆盖范围内的任意时刻。原地恢复时，如果实例由
本机 Patroni 管理，先停 Patroni，再停 PostgreSQL。接下来用所选恢复参数执行 `pgbackrest restore`，
启动 PostgreSQL，确认数据无误后再让实例恢复可写。

`pig pitr` 先校验目标参数，检查 stanza 和备份，并请你确认。原地恢复后，默认启动 PostgreSQL。
由你核对恢复的数据，决定何时提升实例或重新启动 Patroni。

## 恢复之前 {#before-recovery}

需要满足：

- 已安装并配置 pgBackRest，stanza 状态正常。所选备份必须能沿连续的 WAL 回放到目标。`pig pb info` 给出已归档 WAL 的首尾段名。预检会检查 stanza 和备份集，恢复演练才能验证到达目标所需的 WAL 都可读取。
- 在数据目录所在的主机上，以 root 或有 `sudo` 权限的账号执行。PIG 要启停服务，并以
  [数据库操作系统用户](/zh/cmd/#run-as-dbsu)身份运行 PostgreSQL 和 pgBackRest。

按你希望 PIG 代劳的程度选择命令：

| 步骤 | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| 停止目标目录上的 Patroni | Patroni 在运行时自动停止 | Patroni 在运行时拒绝执行 |
| 停止 PostgreSQL | 自动停止，失败会重试 | 必须事先停止 |
| 用 pgBackRest 恢复文件 | 是 | 是 |
| 启动 PostgreSQL | 自动启动，除非指定 `--no-restart` | 由你启动 |
| 验证、提升、恢复 Patroni | 由你执行，PIG 打印好命令 | 由你执行 |
{.full-width}

如果服务启停已经写在脚本或运维手册里，用 [`pig pb restore`](/zh/pb/#pb-restore)。

> [!WARNING]
> 恢复会覆盖目标数据目录，该实例上恢复目标之后的所有修改都会丢失。`pig pitr` 只停止本机的
> Patroni 服务；在集群中，其他成员会继续运行，并可能在本实例离线期间选出新的主库。动手之前，
> 先想清楚恢复后的实例如何重新加入集群、应用连接指向哪里。如果只是想查看旧数据而不影响正在
> 运行的实例，请使用[旁路恢复](#managed-directory-and-side-restore)。

## 快速上手 {#quick-start}

把受管数据目录恢复到某个时间点，时间戳换成你的恢复目标：

```bash
pig pb info                                                  # 确认备份与 WAL 范围
pig pitr -t "2025-01-15 09:30:00+08" --plan -- --delta       # 查看执行计划
pig pitr -t "2025-01-15 09:30:00+08" -- --delta              # 恢复并启动 PostgreSQL
pig pg psql -D /pg/data                                      # 检查恢复后的数据
```

`--delta` 让 pgBackRest 保留现有目录中校验和与备份一致的文件，减少需要复制的数据量。
PIG 在做任何改动之前会要求输入 `y` 或 `yes` 确认；`--yes` 跳过确认。

恢复目标是时间、还原点名称、LSN、事务 ID 或 `--immediate` 时，默认动作是到达目标后暂停回放。
`hot_standby=on` 时，等回放暂停，用只读连接核对数据，再按需提升实例。`hot_standby=off` 时，
PostgreSQL 到达目标后会关机。[恢复后操作](#post-recovery-actions) · [PostgreSQL 恢复目标设置](https://www.postgresql.org/docs/current/runtime-config-wal.html#RUNTIME-CONFIG-WAL-RECOVERY-TARGET)

## 参数 {#parameters}

### 恢复目标 {#recovery-target}

必须且只能选一个。省略目标时，文本模式打印帮助，JSON 和 YAML 模式返回参数错误（退出码 2）。

| 参数 | 简写 | 恢复到 |
|:---|:---|:---|
| `--default` | `-d` | 已归档 WAL 的末尾，即备份能达到的最新状态 |
| `--immediate` | `-I` | 所选备份刚达到一致的时刻 |
| `--time` | `-t` | 指定时间，见[时间格式](#time-format) |
| `--name` | | 用 `pg_create_restore_point()` 创建的还原点 |
| `--lsn` | | WAL 位置，例如 `0/7C82CB8` |
| `--xid` | | 事务 ID |
{.full-width}

### 备份集与目标参数 {#backup-and-target-options}

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--set` | `-b` | 起始备份集，取自 `pig pb info` 中的标签；默认由 pgBackRest 选择 |
| `--target-action` | | 到达目标后：`pause`（pgBackRest 默认）、`promote` 或 `shutdown` |
| `--target-timeline` | `-T` | 沿哪条时间线恢复：`latest`、`current`、数字或 `0xHEX` |
| `--exclusive` | `-X` | 停在目标之前，而不是之后 |
{.full-width}

`--set` 决定从哪里开始回放，而不是停在哪里，因此总要搭配一个恢复目标。参数之间还有以下约束：

- `--target-action` 不能与 `--default` 同时使用，后者会回放全部 WAL 后直接提升。
- `--exclusive` 只能与 `--time`、`--lsn` 或 `--xid` 搭配。
- `--target-action=shutdown` 必须同时指定 `--no-restart`，因为 PostgreSQL 一到达目标就会退出。
  准备好回放时再自行启动。

### 流程控制 {#flow-control}

| 参数 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--plan` | | false | 执行检查并显示计划，不做任何改动 |
| `--yes` | `-y` | false | 跳过确认提示 |
| `--no-restart` | | false | 恢复文件后不启动 PostgreSQL |
| `--timeout` | | 120 | 等待启动与恢复完成的秒数 |
| `--force-stop` | | false | 快速关闭失败时，允许立即关闭，最后使用 `kill -9` |
{.full-width}

`--plan` 需要能读取配置文件、数据目录和备份仓库，但不会停止任何服务、也不恢复任何文件。
参见[计划与确认](/zh/cmd/#plan-and-confirm)。

### 配置 {#configuration}

| 参数 | 简写 | 默认值 |
|:---|:---|:---|
| `--stanza` | `-s` | 配置文件中的第一个 stanza；有多个时请显式指定 |
| `--config` | `-c` | `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | 由 pgBackRest 选择 |
| `--dbsu` | `-U` | `$PIG_DBSU`，否则 `postgres` |
| `--data` | `-D` | stanza 的 `pg1-path`，否则依次取 `$PGDATA`、`/pg/data` |
{.full-width .wide .expand}

相对路径的 `-c` 与 `-D` 以当前目录为基准解析。

### 原生恢复参数 {#native-restore-options}

额外的 `pgbackrest restore` 参数放在 `--` 之后：

```bash
pig pitr -d -- --delta
pig pitr -d -- --tablespace-map=ts1=/data/ts1
```

`--delta`、`--tablespace-map`、`--link-map`、`--link-all` 等恢复参数会原样传递。会改变计划
内容的参数则被拒绝：恢复目标与备份集（`--type`、`--target*`、`--set`、`--recovery-option`）、
stanza 与配置（`--stanza`、`--config*`）、仓库（`--repo` 及所有 `--repoN-*` 参数）、数据路径
（`--pg1-path` 及其变体），也包括它们的 `--no-` 和 `--reset-` 形式。这些请用 PIG 自己的参数设置。

## 时间格式 {#time-format}

时间戳中缺少的部分用本地日期和时区补齐：

| 写法 | 示例 | 含义 |
|:---|:---|:---|
| 完整时间戳 | `2025-01-01 12:00:00+08` | 就是这一时刻 |
| 不带时区 | `2025-01-01 12:00:00` | 本地时区的这一时刻；分隔符也可以用 `T` |
| 只有日期 | `2025-01-01` | 当天零点，本地时间 |
| 只有时间 | `12:00:00` | 今天的这一时刻，本地时间 |
{.full-width}

脚本中请用带时区、精确到整秒的时间戳。PIG 会截掉完整时间戳中的小数秒。例如，某天的
`09:30:00.800+08` 会按当天 `09:30:00+08` 恢复，其后 800 毫秒内提交的事务可能被排除。
需要区分同一秒内的变更时，可用命名还原点或已知的 LSN。执行前请核对计划中展开的时间。

## 受管目录与旁路恢复 {#managed-directory-and-side-restore}

默认情况下，`pig pitr` 恢复的是受管数据目录：依次取 stanza 的 `pg1-path`、`$PGDATA`、`/pg/data`。
该目录要么已经包含初始化过的实例，要么是属于数据库操作系统用户的空目录。`-D` 指向的路径如果
（比如经过符号链接）解析到同一个目录，仍然按受管目录处理。

`-D` 解析到其他目录时，就是旁路恢复。PIG 要求指定 `--no-restart`，本机 Patroni 可继续运行。
在源实例目录之外新建一个属于数据库操作系统用户的空目录。目录属主检查会调用 GNU `stat -c`，
在 macOS 上，数据库操作系统用户的命令搜索路径需能找到 GNU 版 `stat`。pgBackRest 默认将表空间恢复到原路径，
普通符号链接则恢复为副本目录内的文件或目录。下面的示例把备份中的表空间映射到新位置，并关闭副本的
WAL 归档。备份开始后新建的表空间不受该映射约束。如果回放期间有建表空间操作，请选用在它建好之后、
恢复目标之前完成的备份，或在存储独立的主机上恢复。
如果配置中启用了 `link-all` 或设置了链接映射，请在恢复前把每个保留的链接指向副本专用的位置。
[pgBackRest 恢复选项](https://pgbackrest.org/command.html#command-restore)

```bash
drill=$(sudo -u postgres mktemp -d /tmp/pg-restore.XXXXXX)
side="$drill/data"
sudo -u postgres mkdir -m 700 "$side" "$drill/tablespaces"
pig pitr -t "2025-01-15 09:29:00+08" -D "$side" --no-restart --plan -- --tablespace-map-all="$drill/tablespaces" --archive-mode=off
pig pitr -t "2025-01-15 09:29:00+08" -D "$side" --no-restart -- --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

启动前确认副本有自己独立的 `postgresql.conf` 和 `postgresql.auto.conf`。如果源实例把配置放在别处，
先复制配置，并检查其中引用的文件和绝对路径。配置里的 `data_directory` 优先于 `-D`，要在副本的主配置
中明确指定。其余设置追加到副本的自动配置文件，以保留 pgBackRest 写入的恢复目标和 `restore_command`。
示例使用 5433 端口和副本专用的 Unix 套接字。[PostgreSQL 文件位置](https://www.postgresql.org/docs/current/runtime-config-file-locations.html)

```bash
printf "\ndata_directory = '%s'\n" "$side" | sudo -u postgres tee -a "$side/postgresql.conf" >/dev/null
sudo -u postgres tee -a "$side/postgresql.auto.conf" >/dev/null <<EOF

port = 5433
hot_standby = on
listen_addresses = ''
unix_socket_directories = '$side'
external_pid_file = ''
log_directory = 'log'
archive_cleanup_command = ''
recovery_end_command = ''
EOF
```

以数据库操作系统用户执行与备份主版本匹配的 `postgres -D "$side" -C data_directory`
和 `postgres -D "$side" -C archive_mode`。确认前者指向副本目录、后者为 `off` 后再启动。

```bash
pig pg start -D "$side"
pig pg psql -D "$side"           # 检查恢复状态并读取旧数据
```

对于到点暂停的恢复，等 `pg_get_wal_replay_pause_state()` 返回 `paused` 后再复制数据。
用完后执行 `pig pg stop -D "$side"` 停止旁路实例。

## 执行流程 {#execution-flow}

1. 校验参数、配置文件、目标目录、stanza 状态与备份；指定了 `--set` 时确认该备份集存在。
2. 显示执行计划并请求确认，指定 `--yes` 时跳过。
3. 恢复受管目录时，如果本机 Patroni 服务在运行，先停止它。
4. 停止 Patroni 后，先等 PostgreSQL 自行退出。如果目标目录上的 PostgreSQL 仍在运行，
   则请求快速关闭，失败时重试。指定 `--force-stop` 时，
   会退而使用立即关闭，最后使用 `kill -9`。
5. 执行 `pgbackrest restore`。
6. 除非指定 `--no-restart`，启动 PostgreSQL。恢复目标为 `--default` 或指定了
   `--target-action=promote` 时，等待 `pg_is_in_recovery()` 返回 `false`。对于到点暂停的恢复，
   PIG 只检查服务已启动。请连接数据库，检查 WAL 回放是否已在目标处暂停。
7. 打印后续步骤需要的命令。

在确认提示处拒绝，不会有任何改动。之后的步骤失败时，PIG 会说明停在了哪一步、留下了什么状态：

- 如果停止 Patroni 或 PostgreSQL 失败，此时恢复尚未开始。重试前检查本机服务，并用 `pig pg status -D <目标目录>` 核对实例状态。
- 恢复失败：数据目录可能只恢复了一部分。查看 `pig pb log`，排除问题后重新执行 `pig pitr`。
- 启动失败或超时：已恢复的文件保持原样，查看 PostgreSQL 日志。

只要 Patroni 是由 PIG 停止的，无论哪种情况它都会保持停止，不会拉起恢复了一半的实例。
确认数据无误后再启动它。

## 更多示例 {#more-examples}

```bash
# 备份能达到的最新状态
pig pitr -d -- --delta

# 最新备份刚达到一致的时刻
pig pitr -I -- --delta

# 从指定备份集开始
pig pitr -d -b 20251225-120000F -- --delta

# 只恢复文件，检查之后再自行启动 PostgreSQL
pig pitr -d --no-restart -- --delta

# 到达目标后自动提升
pig pitr -t "2025-01-15 09:30:00+08" --target-action=promote -- --delta
```

## 用命名还原点验证恢复结果 {#verify-a-restore-point}

在隔离主机上准备一个可丢弃的单机实例，使用专属的 pgBackRest stanza。以下假设 stanza 名为 `lab`，其
`pg1-path` 指向这个测试实例。先执行 `pig pb backup full --stanza lab` 并等备份完成，再在测试库的 `psql` 中执行：

```sql
BEGIN;
CREATE TABLE pitr_drill (marker text PRIMARY KEY);
INSERT INTO pitr_drill VALUES ('before');
COMMIT;
SELECT pg_create_restore_point('pig_drill_cut');
BEGIN;
INSERT INTO pitr_drill VALUES ('after');
COMMIT;
SELECT marker FROM pitr_drill ORDER BY marker;
SELECT pg_switch_wal();
```

此时查询应同时返回 `after` 和 `before`。执行 `pig pb check --stanza lab` 并确认 WAL 归档成功。重复演练时请使用新的测试实例和还原点名称。
在隔离主机上核对计划中的目标数据目录，然后执行恢复：

```bash
pig pitr --stanza lab --name pig_drill_cut --target-action=pause --plan -- --delta
pig pitr --stanza lab --name pig_drill_cut --target-action=pause -- --delta
```

重新连接同一个数据库，等 `pg_get_wal_replay_pause_state()` 返回 `paused`。
此时 `SELECT marker FROM pitr_drill ORDER BY marker;` 应该只返回 `before` 一行，稍后提交的 `after` 应已消失。
Pigsty 多节点集群的恢复步骤见[集群恢复手册](https://pigsty.cc/docs/pgsql/backup/restore/)。

## 恢复后操作 {#post-recovery-actions}

提升会结束恢复并开启一条新的时间线，此后实例无法再继续回放。所以先验证，再提升：

1. 连接恢复后的实例：

   ```bash
   pig pg psql -D /pg/data
   ```

2. 如果目标动作是暂停，等 `replay_state` 返回 `paused` 后，再检查要验证的表和数据。

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_get_wal_replay_pause_state() END AS replay_state;
   ```

3. 数据无误后，把它提升为可写主库：

   ```bash
   pig pg promote -D /pg/data
   ```

4. 在 Patroni 集群中，按恢复前定好的方案处理该成员，然后用 `pig pt start` 启动 Patroni。

5. 用 `pig pb backup full` 做一次新的全量备份，让以后的恢复从新的时间线开始。

## 结构化输出 {#structured-output}

`pig pitr -d --plan -o json` 以 JSON 返回执行计划。使用 `-o json` 或 `-o yaml` 执行时不会提示确认，
必须指定 `--yes`，见[自动化](/zh/cmd/#automation)。成功的结果会给出请求的和实际使用的数据目录、
是否为旁路恢复，并在 `next_actions` 中列出后续命令。

## 设计记录 {#design-record}

[PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)解释了为什么 `pig pb restore` 与 `pig pitr`
要保持为两个职责不同的独立命令。
