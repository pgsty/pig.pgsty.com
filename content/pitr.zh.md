---
title: "pig pitr"
description: "用 pgBackRest 备份把 PostgreSQL 实例回退到指定时间点，服务的停止与启动一并处理"
weight: 185
icon: fas fa-clock-rotate-left
categories: [参考]
tags: [pitr, pgbackrest]
---

有人执行了不带 `WHERE` 的 `DELETE`，或者 09:30 上线的数据迁移出了问题。有 pgBackRest 备份和连续的 WAL 归档，就能把 PostgreSQL 恢复到它们覆盖的任意时刻。

`pig pitr` 校验目标、stanza 和备份，然后请求确认。原地恢复时，如果本机的 `patroni` systemd 单元在运行，PIG 会先停止它，再停止 PostgreSQL、恢复文件，并默认启动 PostgreSQL。由你核对数据，决定何时提升实例或重新启动 Patroni。

## 恢复之前 {#before-recovery}

需要满足：

- 已安装并配置 pgBackRest，stanza 状态正常。所选备份必须能沿连续的 WAL 回放到目标。`pig pb info` 给出已归档 WAL 的首尾段名。预检会检查 stanza 和备份集，恢复演练才能验证到达目标所需的 WAL 都可读取。
- 在数据目录所在的主机上，以 root 或有 `sudo` 权限的账号执行。PIG 要启停服务，并以
  [数据库操作系统用户](/zh/cmd/#run-as-dbsu)身份运行 PostgreSQL 和 pgBackRest。

按你希望 PIG 代劳的程度选择命令：

| 步骤 | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| 本机 `patroni` systemd 单元 | 原地恢复时，单元在运行就停止它 | 原地恢复时，单元在运行就拒绝执行 |
| 停止 PostgreSQL | 自动停止，失败会重试 | 必须事先停止 |
| 用 pgBackRest 恢复文件 | 是 | 是 |
| 启动 PostgreSQL | 自动启动，除非指定 `--no-restart` | 由你启动 |
| 验证、提升、恢复 Patroni | 由你执行，PIG 打印好命令 | 由你执行 |
{.full-width}

如果服务启停已经写在脚本或运维手册里，用 [`pig pb restore`](/zh/pb/#pb-restore)。

> [!WARNING]
> 原地恢复会覆盖目标数据目录，该实例会丢失恢复目标之后的变更。PIG 只检查本机 `patroni` 单元状态，不核对它管理哪个 PGDATA。确认前先查明正在运行的单元确属目标实例。其他集群成员会继续运行，并可能选出新主库。应事先确定该成员如何重新加入集群、应用连接到哪里。在运行中的主机上查看历史数据可用[旁路恢复](#managed-directory-and-side-restore)。

## 快速上手 {#quick-start}

从 repo1 将 `lab` stanza 恢复到受管目录。在 Bash 中按实际配置设置以下变量，选择备份和归档 WAL 覆盖的时间。

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
data=/pg/data-lab
backup=(-c "$cfg" -s lab -r 1 -U "$dbsu")
target='2025-01-15 09:30:00+08'
pig pb info "${backup[@]}"
pig pitr "${backup[@]}" -D "$data" -t "$target" --plan -- --delta
```

核对计划中的 stanza、仓库、数据目录，确认是原地恢复，再在同一终端执行。

```bash
pig pitr "${backup[@]}" -D "$data" -t "$target" -- --delta &&
  pig pg psql -U "$dbsu" -D "$data"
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
| `--xid` | | 十进制事务 ID，范围为 `1` 到 `4294967295`，不能有前导零 |
{.full-width}

要恢复到事务 2000，请写 `--xid 2000`。如果所用的 PIG 版本接受 `02000`，PostgreSQL 可能按八进制解析，停在事务 1024。
如果以前用过带前导零的事务 ID，请核对 PostgreSQL 恢复日志和恢复出的数据，确认回放实际停在哪里。

### 备份集与目标参数 {#backup-and-target-options}

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--set` | `-b` | 起始备份标签，从所选 stanza 和仓库的 `pig pb info` 结果中选取。默认由 pgBackRest 选择。 |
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
| `--stanza` | `-s` | 主配置文件只有一个 stanza 时自动选用，有多个时必须指定 |
| `--config` | `-c` | `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | 由 pgBackRest 选择 |
| `--dbsu` | `-U` | `$PIG_DBSU`，否则 `postgres` |
| `--data` | `-D` | [受管目录](#managed-directory-and-side-restore)，依次取主配置中解析出的路径、`$PGDATA`、`/pg/data` |
{.full-width .wide .expand}

相对路径的 `-c` 与 `-D` 以当前目录为基准解析。

### 原生恢复参数 {#native-restore-options}

额外的 `pgbackrest restore` 参数放在 `--` 之后。下列两种计划沿用[快速上手的变量](#quick-start)。

```bash
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta --tablespace-map=ts1=/data/ts1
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
需要区分同一秒内的变更时，可用命名还原点或已知的 LSN。执行前请核对计划中的实际恢复时间。
如果只指定时分秒，PIG 会在本次操作开始时确定日期。稍后执行时请使用计划中带日期和时区的完整时间。

## 受管目录与旁路恢复 {#managed-directory-and-side-restore}

PIG 只从 pgBackRest 主配置文件查找受管目录，按文件顺序取所选 stanza 中第一条 `pgN-path` 或 `pg-path`。请在主文件的相应 stanza 中把本机 `pg1-path` 放在其他实例路径之前。如果路径只写在 `conf.d` 中，即使显式传了 `-s`，PIG 仍可能回退到 `$PGDATA`，再到 `/pg/data`。

`-D` 指定实际恢复目录。如果该路径解析后与受管目录相同（包括经过符号链接），PIG 就按原地恢复处理。该目录应包含已初始化的实例，或是属于数据库操作系统用户的空目录。请在计划中核对目录和恢复方式。

`-D` 解析到其他目录时，就是旁路恢复。PIG 要求指定 `--no-restart`，本机 Patroni 可继续运行。
在源实例目录之外新建一个属于数据库操作系统用户的空目录。目录属主检查会调用 GNU `stat -c`，
在 macOS 上，数据库操作系统用户的命令搜索路径需能找到 GNU 版 `stat`。pgBackRest 默认将表空间恢复到原路径，
普通符号链接则恢复为副本目录内的文件或目录。下面的示例把备份中的表空间映射到新位置，并关闭副本的
WAL 归档。备份开始后新建的表空间不受该映射约束。如果回放期间有建表空间操作，请选用在它建好之后、
恢复目标之前完成的备份，或在存储独立的主机上恢复。
如果配置中启用了 `link-all` 或设置了链接映射，请在恢复前把每个保留的链接指向副本专用的位置。
[pgBackRest 恢复选项](https://pgbackrest.org/command.html#command-restore)

```bash
dbsu=postgres
backup=(-c /etc/pgbackrest/pgbackrest.conf -s lab -r 1 -U "$dbsu")
target='2025-01-15 09:30:00+08'
drill=$(sudo -u "$dbsu" mktemp -d /tmp/pg-restore.XXXXXX)
side="${drill:?}/data"
sudo -u "$dbsu" mkdir -m 700 "$side" "$drill/tablespaces"
pig pitr "${backup[@]}" -D "$side" -t "$target" --no-restart --plan -- \
  --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

确认计划将 `$side` 识别为旁路恢复目录后再执行。

```bash
pig pitr "${backup[@]}" -D "$side" -t "$target" --no-restart -- \
  --tablespace-map-all="$drill/tablespaces" --archive-mode=off
```

启动前确认副本有自己独立的 `postgresql.conf` 和 `postgresql.auto.conf`。如果源实例把配置放在别处，
先复制配置，并检查其中引用的文件和绝对路径。配置里的 `data_directory` 优先于 `-D`，要在副本的主配置
中明确指定。其余设置追加到副本的自动配置文件，以保留 pgBackRest 写入的恢复目标和 `restore_command`。
示例使用 5433 端口和副本专用的 Unix 套接字。[PostgreSQL 文件位置](https://www.postgresql.org/docs/current/runtime-config-file-locations.html)

```bash
printf "\ndata_directory = '%s'\n" "$side" | sudo -u "$dbsu" tee -a "$side/postgresql.conf" >/dev/null
sudo -u "$dbsu" tee -a "$side/postgresql.auto.conf" >/dev/null <<EOF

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
pig pg start -U "$dbsu" -D "$side" &&
  pig pg psql -U "$dbsu" -D "$side"
```

到点暂停时，等 `pg_get_wal_replay_pause_state()` 返回 `paused` 后再复制数据。用完后执行 `pig pg stop -U "$dbsu" -D "$side"` 停止副本。

## 执行流程 {#execution-flow}

自动启动的恢复流程会在停服务和写入数据目录之前核对备份大版本、目标目录与服务端工具。备份跨大版本时，用 `--set` 选定备份集。恢复清除了 `postmaster.opts` 时，PIG 仍会核对恢复后的 `PG_VERSION` 和预检选中的安装。无法确认归属时，先手动停妥目标实例，再用 `--no-restart` 恢复并自行核实启动路径。若仍需 PIG 停库，它会先核对 `pg_ctl`，工具选择失败时 `--force-stop` 也不会升级停库方式。

自动启动且使用 `--default` 或 `--target-action=promote` 时，PIG 还会在停服务前检查 `psql` 是否可用。每次查询恢复状态或 LSN 时，PIG 都会在同一行结果中核对数据目录。只有目标实例的结果才能确认恢复完成。绑定实例的客户端会忽略 `PGHOSTADDR`、`PGSERVICE` 和 `PGSERVICEFILE`。

1. 校验参数、配置文件、目标目录、stanza 状态与备份；指定了 `--set` 时确认该备份集存在。
2. 显示执行计划并请求确认，指定 `--yes` 时跳过。
3. 原地恢复时，如果本机 `patroni` systemd 单元在运行，先停止它。旁路恢复时该单元可继续运行。
4. 停止 Patroni 后，先等 PostgreSQL 自行退出。如果目标目录上的 PostgreSQL 仍在运行，
   则请求快速关闭，失败时重试。指定 `--force-stop` 时，
   会退而使用立即关闭，最后使用 `kill -9`。
5. 执行 `pgbackrest restore`。
6. 除非指定 `--no-restart`，启动 PostgreSQL。恢复目标为 `--default` 或指定了
   `--target-action=promote` 时，等待 `pg_is_in_recovery()` 返回 `false`。对于到点暂停的恢复，
   PIG 只检查服务已启动。请连接数据库，检查 WAL 回放是否已在目标处暂停。
7. 打印后续步骤需要的命令。

在确认提示处拒绝，实例保持原状。执行早期失败时，返回结果可能只有错误信息。

- 如果停止 Patroni 或 PostgreSQL 失败，文件恢复尚未开始。原地恢复时，在本机用 `systemctl is-active patroni` 和 `pig pg status -U "$dbsu" -D "$data"` 核对服务和实例状态。旁路恢复时，用 `pig pg status -U "$dbsu" -D "$side"` 核对副本状态。
- 如果文件恢复失败，目录可能只恢复了一部分。在本机查看该 stanza 的 pgBackRest 日志，排除原因后用相同参数重新预览恢复。
- 如果启动失败或超时，已恢复的文件仍在目标目录中。在本机查看 PostgreSQL 日志。

PIG 停止的 Patroni 单元会保持停止。请按[集群重新接纳该成员的安排](#post-recovery-actions)决定何时启动它。

## 更多示例 {#more-examples}

以下各例分别预览一种恢复方式，沿用[快速上手的变量](#quick-start)。

```bash
# 恢复到归档 WAL 的末尾
pig pitr "${backup[@]}" -D "$data" -d --plan -- --delta

# 恢复到所选备份刚达到一致的时刻
pig pitr "${backup[@]}" -D "$data" -I --plan -- --delta

# 从指定备份集开始（将标签换成该仓库中的实际标签）
label=20250101-120000F
pig pitr "${backup[@]}" -D "$data" -d -b "$label" --plan -- --delta

# 恢复文件后保持停库
pig pitr "${backup[@]}" -D "$data" -d --no-restart --plan -- --delta

# 回放到指定时间后自动提升
pig pitr "${backup[@]}" -D "$data" -t "$target" --target-action=promote --plan -- --delta
```

## 用命名还原点验证恢复结果 {#verify-a-restore-point}

在隔离主机上准备一个可丢弃的单机实例，开启 `hot_standby`。在主配置文件的 `lab` stanza 中设置 `pg1-path=/pg/data-lab`。在 Bash 中向 repo1 做一次全量备份，成功后连接该实例的 `postgres` 数据库。

```bash
cfg=/etc/pgbackrest/pgbackrest.conf
dbsu=postgres
data=/pg/data-lab
backup=(-c "$cfg" -s lab -r 1 -U "$dbsu")
pig pb backup full "${backup[@]}" &&
  pig pg psql -U "$dbsu" -D "$data" postgres
```

在此会话写入标记并切换 WAL。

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

查询应同时返回 `after` 和 `before`。切换 WAL 后，用 `\q` 退出 `psql`，检查归档并预览恢复。重复演练时请换用新的实例和还原点名称。

```bash
pig pb check -c "$cfg" -s lab -U "$dbsu" &&
  pig pitr "${backup[@]}" -D "$data" --name pig_drill_cut --target-action=pause --plan -- --delta
```

确认计划的目标是隔离主机上的 `/pg/data-lab`，再执行恢复并重新连接同一数据库。

```bash
pig pitr "${backup[@]}" -D "$data" --name pig_drill_cut --target-action=pause -- --delta &&
  pig pg psql -U "$dbsu" -D "$data" postgres
```

等 `pg_get_wal_replay_pause_state()` 返回 `paused`。
此时 `SELECT marker FROM pitr_drill ORDER BY marker;` 应该只返回 `before` 一行，稍后提交的 `after` 应已消失。
Pigsty 多节点集群的恢复步骤见[集群恢复手册](https://pigsty.cc/docs/pgsql/backup/restore/)。

## 恢复后操作 {#post-recovery-actions}

原地恢复后，沿用[恢复计划](#quick-start)中核实的数据目录、数据库操作系统用户和备份参数。[旁路恢复](#managed-directory-and-side-restore)请按该节步骤单独启动副本。

1. 连接恢复后的实例。若指定了 `--no-restart`，准备好开始回放时，先执行 `pig pg start -U "$dbsu" -D "$data"`。

   ```bash
   pig pg psql -U "$dbsu" -D "$data"
   ```

2. 如果目标动作是暂停，等 `replay_state` 返回 `paused` 后，再检查要验证的表和数据。

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_get_wal_replay_pause_state() END AS replay_state;
   ```

3. 回放已暂停、数据已核实且需要恢复写入时，再提升实例。提升会结束恢复并开启新时间线。使用 `--default` 或 `--target-action=promote` 完成恢复后，实例已经可写。

   ```bash
   pig pg promote -U "$dbsu" -D "$data"
   ```

4. 如果本机 `patroni` 单元确实管理该实例，等到集群重新接纳该成员的方案要求启动时，再执行 `pig pt start`。

5. 在恢复后的可写主库上，核对 stanza 的本机 `pg1-path` 与 `$data` 一致。在同一仓库创建新的全量备份，并核对备份标签。

   ```bash
   pig pb backup full "${backup[@]}" &&
     pig pb info "${backup[@]}"
   ```

## 结构化输出 {#structured-output}

使用[快速上手的变量](#quick-start)输出 JSON 格式的恢复计划。

```bash
pig pitr "${backup[@]}" -D "$data" -t "$target" --plan -o json -- --delta
```

以 `-o json` 或 `-o yaml` 执行时必须指定 `--yes`。成功结果会列出请求的和实际使用的数据目录、是否为旁路恢复，并在 `next_actions` 中给出后续命令。使用这些命令前，给验证和提升命令补齐本次恢复的数据目录和数据库操作系统用户，给备份命令补齐原配置文件、stanza、仓库和数据库操作系统用户。[自动化](/zh/cmd/#automation)

## 设计记录 {#design-record}

[PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)解释了为什么 `pig pb restore` 与 `pig pitr`
要保持为两个职责不同的独立命令。
