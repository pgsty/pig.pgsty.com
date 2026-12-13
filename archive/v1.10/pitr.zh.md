---
title: "pig pitr"
description: "用 pgBackRest 备份把 PostgreSQL 实例回退到指定时间点，服务的停止与启动一并处理"
weight: 185
icon: fas fa-clock-rotate-left
categories: [参考]
tags: [pitr, pgbackrest]
---

有人执行了不带 `WHERE` 的 `DELETE`，或者 09:30 上线了一个有问题的数据迁移。只要有 pgBackRest
备份和持续的 WAL 归档，就能把 PostgreSQL 恢复到它们覆盖范围内的任意时刻。手工操作要按固定顺序
走好几步：先停 Patroni，免得它重新拉起实例或触发故障切换；再停 PostgreSQL；用正确的恢复参数执行
`pgbackrest restore`；启动 PostgreSQL；确认数据无误后再让实例恢复可写。

`pig pitr` 把这一串步骤合成一条命令。它先检查备份和恢复目标，展示执行计划并请你确认；恢复完成后
启动 PostgreSQL，并打印验证数据、提升实例、恢复 Patroni 所需的命令。在你确认恢复结果之前，
Patroni 一直保持停止。

## 恢复之前 {#before-recovery}

需要满足：

- 已安装并配置 pgBackRest，stanza 状态正常，至少有一个备份。`pig pb info` 会列出备份集和
  已归档 WAL 的范围，恢复目标必须落在这个范围内。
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

`--delta` 让 pgBackRest 保留现有目录中校验和与备份一致的文件，比恢复到空目录快得多。
PIG 在做任何改动之前会要求输入 `y` 或 `yes` 确认；`--yes` 跳过确认。

恢复目标是时间、还原点名称、LSN、事务 ID 或 `--immediate` 时，PostgreSQL 到达目标后会暂停回放，
并接受只读连接。检查数据后，按[恢复后操作](#post-recovery-actions)提升实例。

## 参数 {#parameters}

### 恢复目标 {#recovery-target}

必须且只能选一个。不指定时，命令打印帮助后退出。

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

切换系统用户时请给 `-c`、`-D` 传绝对路径。

### 原生恢复参数 {#native-restore-options}

额外的 `pgbackrest restore` 参数放在 `--` 之后：

```bash
pig pitr -d -- --delta
pig pitr -d -- --tablespace-map=ts1=/data/ts1
```

用 `--delta` 复用已有文件，用 `--tablespace-map` 或 `--link-map` 重定向外部路径。PIG 会拒绝覆盖恢复目标、备份集、stanza、配置文件、仓库或数据目录的原生参数，例如 `--target`、`--set`、`--config`、`--repo1-path` 和 `--pg1-path`。 本版的检查未覆盖所有 `--no-` 和 `--reset-` 形式。请始终通过 PIG 参数或配置文件选择目标和仓库，以免实际还原偏离计划。

## 时间格式 {#time-format}

时间戳中缺少的部分用本地日期和时区补齐：

| 写法 | 示例 | 含义 |
|:---|:---|:---|
| 完整时间戳 | `2025-01-01 12:00:00+08` | 就是这一时刻 |
| 不带时区 | `2025-01-01 12:00:00` | 本地时区的这一时刻；分隔符也可以用 `T` |
| 只有日期 | `2025-01-01` | 当天零点，本地时间 |
| 只有时间 | `12:00:00` | 今天的这一时刻，本地时间 |
{.full-width}

脚本中请写带时区的完整时间戳。执行计划和打印出的后续命令都会展开成完整时间戳，重复执行时恢复目标不会变。

## 受管目录与旁路恢复 {#managed-directory-and-side-restore}

默认情况下，`pig pitr` 恢复的是受管数据目录：依次取 stanza 的 `pg1-path`、`$PGDATA`、`/pg/data`。
该目录要么已经包含初始化过的实例，要么是属于数据库操作系统用户的空目录。`-D` 指向的路径如果
（比如经过符号链接）解析到同一个目录，仍然按受管目录处理。

`-D` 解析到其他目录时，就是旁路恢复。它不碰 Patroni，也不碰正在运行的实例，是回答
"这张表在 09:29 是什么样子"最安全的办法：恢复到一个临时目录，用空闲端口启动，把需要的数据
拷出来，生产实例全程照常服务。

旁路恢复要求：

- 目录已经存在，属于数据库操作系统用户（可以是空目录）；
- 指定 `--no-restart`，因为恢复出来的配置仍然使用原端口；
- 备份中有表空间或链接时，在 `--` 之后用 `--tablespace-map` 或 `--link-map` 重新映射，
  因为 `-D` 只移动数据目录本身。

```bash
sudo install -d -m 700 -o postgres -g postgres /tmp/pg-restore   # 准备目录
pig pitr -t "2025-01-15 09:29:00+08" -D /tmp/pg-restore --no-restart
# 先核对副本配置中的数据目录、外部路径和归档设置
pig pg start -D /tmp/pg-restore -O "-p 5433"                      # 用空闲端口启动
pig pg psql -D /tmp/pg-restore                                    # 读取旧数据
```

用完后执行 `pig pg stop -D /tmp/pg-restore` 停止旁路实例，再删除该目录。

## 执行流程 {#execution-flow}

1. 校验参数、配置文件、目标目录、stanza 状态与备份；指定了 `--set` 时确认该备份集存在。
2. 显示执行计划并请求确认，指定 `--yes` 时跳过。
3. 恢复受管目录时，如果本机 Patroni 服务在运行，先停止它。
4. 等待 PostgreSQL 停止，然后用快速关闭模式停止它，失败会重试几次。指定 `--force-stop` 时，
   会退而使用立即关闭，最后使用 `kill -9`。
5. 执行 `pgbackrest restore`。
6. 除非指定 `--no-restart`，启动 PostgreSQL。恢复目标为 `--default` 或指定了
   `--target-action=promote` 时，等待恢复结束、实例变为可写。
7. 打印后续步骤需要的命令。

在确认提示处拒绝，不会有任何改动。之后的步骤失败时，PIG 会说明停在了哪一步、留下了什么状态：

- 停止失败：Patroni 保持停止，尚未恢复任何文件。重试前先用 `pig pg status` 检查实例。
- 恢复失败：数据目录可能只恢复了一部分。查看 `pig pb log`，排除问题后重新执行 `pig pitr`。
- 启动失败或超时：已恢复的文件保持原样，查看 PostgreSQL 日志。

只要 Patroni 是由 PIG 停止的，无论哪种情况它都会保持停止，不会拉起恢复了一半的实例。
确认数据无误后再启动它。

如果无法判定正在运行的 PostgreSQL 的 PID，停库步骤会中止，恢复不会继续。请先核实目标实例的进程身份。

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

## 恢复后操作 {#post-recovery-actions}

提升会结束恢复并开启一条新的时间线，此后实例无法再继续回放。所以先验证，再提升：

1. 连接恢复后的实例：

   ```bash
   pig pg psql -D /pg/data
   ```

2. 确认恢复停在了预期的位置，再检查你关心的表和数据：

   ```sql
   SELECT pg_is_in_recovery() AS recovering,
          CASE WHEN pg_is_in_recovery() THEN pg_is_wal_replay_paused() END AS paused;
   ```

3. 数据无误后，把它提升为可写主库：

   ```bash
   pig pg promote -D /pg/data
   ```

4. 在 Patroni 集群中，按恢复前定好的方案处理该成员，然后用 `pig pt start` 启动 Patroni。

5. 用 `pig pb backup full` 做一次新的全量备份，让以后的恢复从新的时间线开始。

例如，备份时表里只有 `base`，后来写入 `keep`、创建了命名恢复点，又写入 `discard`。恢复到这个命名点并提升后，应能读到 `base` 和 `keep`，查不到 `discard`。

## 结构化输出 {#structured-output}

`pig pitr -d --plan -o json` 以 JSON 返回执行计划。使用 `-o json` 或 `-o yaml` 执行时不会提示确认，
必须指定 `--yes`，见[自动化](/zh/cmd/#automation)。成功的结果会给出请求的和实际使用的数据目录、
是否为旁路恢复，并在 `next_actions` 中列出后续命令。

## 设计记录 {#design-record}

[PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)解释了为什么 `pig pb restore` 与 `pig pitr`
要保持为两个职责不同的独立命令。

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期中文命令参考](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/pitr.zh.md)

按本版命令和运行结果校订。
