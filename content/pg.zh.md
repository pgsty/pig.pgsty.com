---
title: "pig postgres"
description: "启停、连接、维护、调优和复制本机的 PostgreSQL 实例，不用记二进制路径、端口和用户切换"
weight: 160
icon: fas fa-database
categories: [参考]
tags: [postgres]
---

`pig postgres`（别名 `pig pg`）用来操作本机上的 PostgreSQL 实例。手工做这些事，得记住每个大版本的
二进制装在哪、实例用的是哪个数据目录和端口，每条命令前还要切到 `postgres` 用户。`pig pg` 按 Pigsty
的约定补全这些信息（数据目录 `/pg/data`、操作系统用户 `postgres`、已安装的大版本），并封装了
`initdb`、`pg_ctl`、`psql` 和 `pg_repack`：启动实例、清理数据库、杀掉卡住的会话，都只要一条短命令。
会删数据或中断服务的操作，执行前先给出计划并请你确认。

它还能做一件原生工具做不到的事：[`pig pg fork`](#pg-fork) 把正在运行的实例完整复制一份可写副本，
用来演练迁移、复现问题或验证备份恢复，原实例不受影响。在支持写时复制（CoW）的文件系统上，副本与源实例
共享数据块，复制很快，在两者产生差异之前几乎不占额外空间。

由 Patroni 管理的实例请用 [`pig pt`](/zh/pt/)；从 pgBackRest 备份恢复请用 [`pig pitr`](/zh/pitr/)。

## 常用操作 {#quick-start}

下面的例子沿用 Pigsty 默认布局：数据在 `/pg/data`，日志在 `/pg/log/postgres`。
操作其他数据目录时加 `-D DIR`。

```bash
# 这台机器上跑着什么？
pig pg status                                   # 进程、控制文件摘要、相关服务
pig pg role                                     # primary、replica 或 unknown

# 以数据库超级用户打开 psql
pig pg psql                                     # 交互式会话
pig pg psql app -c 'SELECT count(*) FROM orders'

# 找出并结束卡住的会话
pig pg ps -d app                                # app 库上的会话
pig pg kill -d app -s 'idle in transaction'     # 演练：只列出将被终止的会话
pig pg kill -d app -s 'idle in transaction' -x  # 真正终止

# 日常维护
pig pg vacuum app                               # 对一个库执行 VACUUM
pig pg analyze -a                               # 对所有库执行 ANALYZE

# 按本机硬件给出 postgresql.conf 的参考值
pig pg tune -p olap

# 复制整个实例做一次性副本，并在空闲端口上启动
pig pg fork dev --start
```

安装 PostgreSQL 并创建第一个实例，请看[快速上手](/zh/start/)。

## 命令概览 {#command-overview}

| 命令 | 别名 | 用途 |
|:---|:---|:---|
| [`init`](#pg-init) | `initdb`、`i` | 用 `initdb` 创建数据目录 |
| [`start`](#pg-start) | `boot`、`up` | 用 `pg_ctl` 启动实例 |
| [`stop`](#pg-stop) | `halt`、`down` | 停止实例 |
| [`restart`](#pg-restart) | `reboot` | 重启实例 |
| [`reload`](#pg-reload) | `hup` | 重新加载配置文件 |
| [`status`](#pg-status) | `st`、`stat` | 查看实例状态与相关服务 |
| [`promote`](#pg-promote) | `pro` | 把备库提升为可写主库 |
| [`role`](#pg-role) | `r` | 报告 primary、replica 或 unknown |
| [`psql`](#pg-psql) | `sql`、`connect` | 打开 psql 或执行 SQL |
| [`ps`](#pg-ps) | `activity`、`act` | 从 `pg_stat_activity` 列出会话 |
| [`kill`](#pg-kill) | `k` | 取消或终止会话（默认只演练） |
| [`clone`](#pg-clone) | | 在实例内复制一个数据库 |
| [`vacuum`](#pg-vacuum) | `vac`、`vc` | 执行 `VACUUM`，可选 `VACUUM FULL` |
| [`analyze`](#pg-analyze) | `ana`、`az` | 刷新优化器统计信息 |
| [`freeze`](#pg-freeze) | | 执行 `VACUUM (FREEZE)` |
| [`repack`](#pg-repack) | `rp` | 用 `pg_repack` 在线重建膨胀的表 |
| [`tune`](#pg-tune) | `tuning` | 按本机硬件输出调优参数 |
| [`fork`](#pg-fork) | | 创建、列出、启停和删除实例副本 |
| [`log`](#pg-log) | `l` | 查看 PostgreSQL 日志 |
| [`svc`](#pg-svc) | `service`、`s` | 控制 `postgres` systemd 服务 |
{.full-width .wide .expand}

有些操作会删数据或打断客户端，PIG 会先和你确认：`init --force`、`promote`、`clone` 和
`vacuum --full` 会提示确认；`fork rm`，以及只能退回完整复制时的 `fork init`，会倒数五秒，
给你按 Ctrl+C 取消的机会。使用结构化输出时，可用 `--yes` 确认执行这些操作。
`fork rm` 和 `fork init` 也接受 `--force` 作为确认，其中 `fork init --force` 还允许替换已有且已停止的副本。
详见[计划与确认](/zh/cmd/#plan-and-confirm)。`kill` 的规则不同：不加 `-x` 时只列出目标，
不会动手。

## 选择实例 {#global-options}

所有 `pig pg` 子命令都接受以下选项：

| 选项 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--version` | `-v` | 自动探测 | PostgreSQL 大版本 |
| `--data` | `-D` | `/pg/data` | 数据目录 |
| `--dbsu` | `-U` | `$PIG_DBSU`，其次 `postgres` | 执行 PostgreSQL 工具的数据库系统用户 |
{.full-width .wide .expand}

目标实例这样确定：

- 实例命令（`init`、`start`、`stop`、`restart`、`reload`、`status`、`promote`、`role`）
  作用于 `-D`，默认 `/pg/data`。
- SQL 命令（`psql`、`ps`、`kill`、`vacuum`、`analyze`、`freeze`、`repack`）只有显式给出 `-D`
  时才绑定数据目录。PIG 读取 `postmaster.pid`，核实进程、端口和套接字，无法确认目标时直接报错。
  切换到数据库系统用户后，PIG 会为本次客户端调用清除 `PGHOSTADDR`、`PGSERVICE` 和 `PGSERVICEFILE`。
  省略 `-D` 时沿用 libpq 的默认连接设置。
- 首选安装里的 `psql` 缺失或不可执行时，PIG 会在同大版本的其他安装中查找数据库系统用户可执行的 `psql`。服务端工具仍按实例归属选择。
- `clone` 用 `--port` 选择服务器；`fork` 用 `--src-data` 和 `--src-port`，`-D` 同样会设置复制源。
- 省略 `-v` 时，`start`、`stop` 等命令会读取 `PG_VERSION` 来选择程序。`init` 即使覆盖旧集群，也会使用探测到的默认安装。用 `-v` 指定新集群的大版本。
- `PG_VERSION` 决定服务端大版本。只装了一套时也要与 `postmaster.opts` 记录的 `postgres` 路径相符。没有记录时，PIG 只能自动选用该大版本唯一的安装。PGDG 和 Mimus 共存且无法确认归属时，请核实原安装，首次启动用它的 `pg_ctl` 绝对路径。启动后 PostgreSQL 会写入 `postmaster.opts`。
- 在运行中的实例上，`stop --plan` 和 `restart --plan` 会检查 `pg_ctl`。重启还会检查 `postgres`。检查失败时，计划不会要求执行该操作。

PIG 以数据库系统用户身份运行 PostgreSQL 工具，相对路径在切换用户之前按你的当前目录解析，
详见[以数据库用户执行](/zh/cmd/#run-as-dbsu)。

## 实例控制 {#service-control-commands}

`stop` 和 `restart` 遇到无效的 `--mode` 时以 2 退出，使用 `--plan` 时也一样。
文本模式直接显示 `pg_ctl` 的输出。启动和重启按 `pg_ctl` 的等待选项执行，返回后不再轮询 PID。
实例已停止时，`stop` 返回成功，`restart` 拒绝启动实例。确认提升后，文本模式由 `pg_ctl` 判断能否提升。

使用 [结构化输出](/zh/cmd/#automation) 时，PIG 还会核实实例状态。实例已停止时，`restart`、`reload` 和已确认的 `promote` 都会在调用 `pg_ctl` 前退出。
需要等待结果时，PIG 还会检查启动或重启后的 PID，以及提升后的实例角色。

### pg init {#pg-init}

用 `initdb` 创建新的数据目录，默认设置由 PIG 决定：

- 启用数据校验和，用 `-K` 关闭。
- 编码为 `UTF8`。PostgreSQL 17 及以上使用内置的 `C.UTF-8` locale；更早的版本使用系统的
  `C.UTF-8` locale，系统没有时用 `C`。需要其他 locale 或编码，请直接运行 `initdb`。
- 首次初始化时，目标目录必须为空，或者能由数据库系统用户创建。如果父目录对该用户不可写，先建好目录，例如
  `sudo install -d -m 700 -o postgres -g postgres /pg/data-demo`。

```bash
pig pg init                       # 初始化 /pg/data
pig pg init -v 18 -D /data/pg18   # 在另一个目录初始化 PostgreSQL 18
pig pg init -K                    # 不启用数据校验和
pig pg init -- --waldir=/wal      # 使用已准备好的空 WAL 目录
pig pg init -v 18 -D /data/pg18 --force  # 将这个已停止的集群重建为 PG 18
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--no-data-checksums` | `-K` | 关闭数据校验和 |
| `--force` | `-f` | 替换已停止且数据目录中有 `PG_VERSION` 的集群 |
| `--yes` | `-y` | 配合 `--force` 时跳过确认 |
{.full-width}

数据目录、编码、locale 和校验和选项由 PIG 管理。`--show`、`--sync-only`、`--version` 和 `--help` 也属于保留选项。把这些参数放在 `--` 之后会在初始化前报错。

> [!WARNING]
> 使用 `--force` 前先确认备份可恢复。数据库系统用户必须能在父目录中删除并重建数据目录。如果 PGDATA 是挂载点，或父目录不可写，递归删除可能已经删掉集群文件才报错。
>
> 确认后，PIG 核实实例已停止，再以数据库系统用户身份检查传给 `initdb` 的参数和服务端设置。外部 WAL 目录须使用绝对路径，该用户要能创建目录，或写入已有的空目录。`--pwfile` 应指向 PGDATA 之外可读、非空的普通文件，以免密码文件随旧目录一起删除。删除后初始化失败，须从备份恢复。使用 `-c NAME=VALUE` 等可能含敏感值的参数重试时，在原命令的 `--` 前加上 `--yes`。

### pg start {#pg-start}

用 `pg_ctl start` 启动实例。实例已经在运行时，PIG 打印其 PID 并返回成功。

```bash
pig pg start                      # 启动 /pg/data
pig pg start -D /data/pg18        # 另一个数据目录
pig pg start -O '-p 5433'         # 给 postgres 传参数
pig pg start -l /pg/log/start.log # 启动输出写到别处
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--options` | `-O` | 传给 `postgres` 的参数 |
| `--log` | `-l` | 启动输出文件，默认 `/tmp/pig-pg-start.log` |
| `--timeout` | `-t` | 等待秒数，默认取 `$PGCTLTIMEOUT`，其次 60 |
| `--no-wait` | | 不等待启动完成 |
{.full-width}

如果该数据目录由 Patroni 管理，请改用 `pig pt start`；由 systemd 管理的实例用
[`pig pg svc start`](#pg-svc)。

### pg stop {#pg-stop}

用 `pg_ctl stop` 停止实例。

```bash
pig pg stop                       # 快速关闭
pig pg stop -m smart              # 等客户端全部断开
pig pg stop -m immediate          # 立即中止，下次启动时做崩溃恢复
pig pg stop --plan                # 只看计划
```

| 选项 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--mode` | `-m` | `fast` | `smart`、`fast` 或 `immediate` |
| `--timeout` | `-t` | `$PGCTLTIMEOUT`，其次 60 | 等待秒数 |
| `--no-wait` | | | 不等待关闭完成 |
| `--plan` | | | 只看计划，不停止 |
{.full-width}

| 模式 | 效果 |
|:---|:---|
| `smart` | 等所有客户端断开 |
| `fast` | 回滚未提交事务、断开客户端，然后正常关闭 |
| `immediate` | 立即终止所有进程，下次启动执行崩溃恢复 |
{.full-width}

> [!WARNING]
> 在 Patroni 管理的实例上直接停止 PostgreSQL，Patroni 可能把它重新拉起，或者切换到备库。
> Patroni 服务在运行时 PIG 会给出警告。请先用 `pig pt svc stop` 停掉 Patroni，或者用 `pig pt`
> 完成切换和重启。

### pg restart {#pg-restart}

用 `pg_ctl restart` 重启实例。选项与 `stop` 相同，另外可以用 `-O` 给 `postgres` 传新参数。

省略 `-O` 时，计划和执行都会在停库前检查 `postmaster.opts`。文件必须可读，只有一行，以换行符结尾，大小不超过 1 MiB。
检查失败时，请先核实原启动参数。只有在知道完整替代参数时才使用 `-O`。已有记录中的程序路径仍须与本机安装匹配。

```bash
pig pg restart                    # 快速重启
pig pg restart -m immediate       # 立即重启
pig pg restart -O '-p 5433'       # 换一组 postgres 参数重启
pig pg restart --plan             # 只看计划
```

### pg reload {#pg-reload}

不重启实例，重新加载 `postgresql.conf` 和 `pg_hba.conf`（即 `pg_ctl reload`，发送 `SIGHUP`）。

```bash
pig pg reload
pig pg reload -D /data/pg18
```

### pg status {#pg-status}

查看所选实例的状态：`pg_ctl status`、`pg_controldata` 摘要、数据库系统用户名下的进程，以及
`patroni`、`pgbouncer`、`vip-manager`、`haproxy` 的服务状态。

```bash
pig pg status
pig pg status -D /data/pg18 -o json   # 数据目录、版本、PID、端口、控制文件信息
```

文本与结构化输出使用相同的退出码。实例已停和探测失败都会返回非零。权限不足返回 `3`（`130201`），
PID 元数据无效或无法确认进程身份返回 `1`（`130808`）。状态为 `unknown` 时，应先查清探测失败的原因，再决定能否强制初始化或执行 PITR。

### pg promote {#pg-promote}

把备库，或暂停在恢复目标上的实例，提升为可写主库。PIG 会请你确认，并等待实例退出恢复状态。

```bash
pig pg promote --plan             # 先看会发生什么
pig pg promote                    # 确认后提升 /pg/data
pig pg promote -D /data/pg18 -y   # 另一个目录，不提示
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--timeout` | `-t` | 等待秒数，默认取 `$PGCTLTIMEOUT`，其次 60 |
| `--no-wait` | | 不等待提升完成 |
| `--plan` | | 只看计划，不提升 |
| `--yes` | `-y` | 跳过确认 |
{.full-width}

在 Patroni 集群里，请用 `pig pt switchover` 或 `pig pt failover`，让整个集群对新主库达成一致。

### pg role {#pg-role}

输出 `primary`、`replica` 或 `unknown`。

```bash
pig pg role                       # 一个词，方便脚本使用
pig pg role -V                    # 说明角色是怎么判断出来的
```

PIG 先检查所选实例正在运行的 postmaster，再用 `pg_is_in_recovery()` 询问服务器，最后查看
`standby.signal`、`recovery.signal` 或 `recovery.conf`。实例停止时，仍可以根据这些文件报告它被
配置成的角色。

即使有多套同版本的服务端，PIG 也能通过目标实例的本地套接字查询角色和时间线。运行中的实例若无法通过 SQL 确认角色，也没有恢复进程或恢复文件等备库证据，角色返回 `unknown`。

## 连接与查询 {#connection-and-query-commands}

`pg psql` 接受数据库名，`pg ps` 和 `pg kill` 按数据库名或角色名筛选。使用连接串时请直接调用原生 `psql`。

### pg psql {#pg-psql}

以数据库超级用户打开 `psql`，或者非交互地执行 SQL。

```bash
pig pg psql                       # 交互式会话
pig pg psql mydb                  # 连接 mydb
pig pg psql 'sales-2026 west'     # 库名含空格时加引号
pig pg psql mydb -c 'SELECT 1'    # 执行一条语句
pig pg psql mydb -f migrate.sql   # 执行脚本，遇到第一个错误即停
pig pg psql -D /pg/data-dev       # 连接该目录对应的实例
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--command` | `-c` | 执行一条 SQL |
| `--file` | `-f` | 执行脚本文件，`-` 表示从标准输入读取 |
{.full-width}

`-f` 会设置 `ON_ERROR_STOP=1`：出错即停止，命令返回失败。脚本不会被包进一个事务，出错前已经
提交的语句不会回滚。结构化输出（`-o json` 或 `-o yaml`）需要配合 `-c` 或 `-f`。
PIG 在命令提示和结果元数据中省略 `-c` 的 SQL 正文。捕获的 psql 输出包含查询结果和原生诊断信息。

### pg ps {#pg-ps}

从 `pg_stat_activity` 列出当前会话。

```bash
pig pg ps                         # 客户端会话
pig pg ps -a                      # 包括后台进程
pig pg ps -u admin -d mydb        # 按用户和数据库过滤
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--all` | `-a` | 包括后台进程 |
| `--user` | `-u` | 按用户过滤 |
| `--database` | `-d` | 按数据库过滤 |
{.full-width}

### pg kill {#pg-kill}

终止或取消会话。不加 `-x` 时只列出将要处理的会话。

```bash
pig pg kill -d mydb               # 演练：列出 mydb 上的会话
pig pg kill -d mydb -x            # 终止这些会话
pig pg kill --pid 12345 -x        # 只处理一个后端进程
pig pg kill -s idle -x            # 终止空闲会话
pig pg kill -q 'pg_sleep' -c -x   # 取消匹配的查询，保留会话
pig pg kill -s idle --watch 5 -x  # 每 5 秒执行一次
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--execute` | `-x` | 真正执行；不加则只演练 |
| `--pid` | | 只选一个后端进程，优先于其他过滤条件 |
| `--user` | `-u` | 按用户过滤 |
| `--database` | `-d` | 按数据库过滤 |
| `--state` | `-s` | 按状态过滤：`active`、`idle`、`idle in transaction` 等 |
| `--query` | `-q` | 按查询文本过滤，不区分大小写 |
| `--all` | `-a` | 包括非客户端的后台进程 |
| `--cancel` | `-c` | 只取消正在执行的查询，不终止会话 |
| `--watch` | | 每 N 秒重复一次 |
| `--plan` | | 只看计划，不执行 |
{.full-width .wide .expand}

不加任何过滤条件时，`kill` 会选中除自己以外的所有客户端会话，加上 `-x` 就会全部断开。
务必先看一遍演练结果。

### pg clone {#pg-clone}

用 `CREATE DATABASE ... TEMPLATE` 在同一个实例内复制一个数据库，比如给开发人员一份生产数据的
副本。此命令要求 PostgreSQL 14 或更高版本。15 及以上使用 `STRATEGY FILE_COPY`。在 18 及以上版本，如果设置了
`file_copy_method = clone` 且文件系统支持写时复制，复制会以共享数据块的方式完成。要复制整个实例，
请用 [`pg fork`](#pg-fork)。

```bash
pig pg clone meta --plan          # 先看计划
pig pg clone meta                 # 复制 meta 为 meta_1（或下一个可用后缀）
pig pg clone meta meta_dev        # 复制为指定名称
pig pg clone meta meta_dev --owner dev --port 5433
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--port` | | 服务器端口，默认取 `$PG_PORT`，其次 `5432` |
| `--conn-db` | | 执行复制时连接的数据库，默认 `postgres`；复制 `postgres` 本身时用 `template1` |
| `--owner` | | 复制完成后修改新库的属主 |
| `--conn-limit` | | 新库的连接数上限：`-1` 不限，`0` 禁止连接 |
| `--plan` | | 只看计划，不复制 |
| `--yes` | `-y` | 跳过确认 |
{.full-width}

源库、目标库和 `--conn-db` 都接受普通库名。生成计划前会拒绝连接 URL 和包含 `=` 的名称。

PostgreSQL 无法复制仍有会话连接的数据库，所以 PIG 会在复制前一刻终止源库上的所有会话。请在
可以接受这次中断时执行；PIG 会先展示计划并请你确认。

## 数据库维护 {#database-maintenance-commands}

`vacuum`、`analyze`、`freeze`、`repack` 接受一个可选的数据库名（默认 `postgres`），或者用 `-a`
处理所有数据库。这里只接受数据库名，不接受连接串；需要连接串时请直接用原生客户端工具。数据库名
以 `-` 开头时，把选项放在前面，库名放在 `--` 之后，例如 `pig pg vacuum --full -- -weird-db`。

库名与 `--all` 互斥。`vacuum`、`analyze` 和 `freeze` 可以用 `--all -t orders` 逐库处理同名表。
这三个命令生成的 SQL 按 PostgreSQL 的规则把未加引号的名字转成小写，因此 `-t Orders` 会选中 `orders`。
要区分表名大小写，请直接执行原生 SQL 并给标识符加双引号。单独使用 `analyze --schema` 时，模式名须与系统目录中的大小写完全一致。

### pg vacuum {#pg-vacuum}

执行 `VACUUM`，回收死元组占用的空间。

```bash
pig pg vacuum                     # postgres 库
pig pg vacuum mydb                # 一个库
pig pg vacuum -a                  # 所有库
pig pg vacuum mydb --schema app -t orders   # 一张表
pig pg vacuum mydb -t orders --full         # 重写整张表（排他锁）
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--all` | `-a` | 所有数据库 |
| `--table` | `-t` | 指定表 |
| `--schema` | | `--table` 所在的模式 |
| `--verbose` | `-V` | 详细输出 |
| `--full` | `-F` | 执行 `VACUUM FULL` |
| `--plan` | | 只看计划，不执行 |
| `--yes` | `-y` | 跳过 `VACUUM FULL` 的确认 |
{.full-width}

`--schema` 必须配合 `--table`；要处理整个模式，请用 `vacuumdb --schema`。`VACUUM FULL` 会在
排他锁下重写每张表，期间读写全部阻塞，所以 PIG 会请你确认。想在不阻塞业务的前提下收缩表，请用
[`pg repack`](#pg-repack)。

### pg analyze {#pg-analyze}

执行 `ANALYZE` 刷新优化器统计信息，比如在批量导入数据之后。

```bash
pig pg analyze                    # postgres 库
pig pg analyze mydb               # 一个库
pig pg analyze -a                 # 所有库
pig pg analyze mydb --schema app  # 一个模式下的所有表
pig pg analyze mydb -t orders     # 一张表
```

选项 `-a`、`--schema`、`-t`、`-V` 与 `vacuum` 相同，但这里 `--schema` 可以单独使用。

### pg freeze {#pg-freeze}

执行 `VACUUM (FREEZE)`，提前冻结旧事务号，防止事务号回卷。

```bash
pig pg freeze mydb
pig pg freeze -a
```

选项 `-a`、`--schema`、`-t`、`-V` 与 `vacuum` 相同，`--schema` 必须配合 `--table`。

### pg repack {#pg-repack}

用 `pg_repack` 在线重建膨胀的表和索引，只在开始和结束时短暂持有排他锁。使用前先安装
`pg_repack` 软件包（`pig ext add pg_repack`），并在每个目标库中执行 `CREATE EXTENSION pg_repack`。
使用 `--all` 时不能限定模式或表。只重建某个模式或某张表时，请选择单个数据库。

```bash
pig pg repack mydb --plan         # 只列出要处理的表
pig pg repack mydb                # mydb 中的所有表
pig pg repack mydb -t orders      # 一张表
pig pg repack mydb --schema app   # 一个模式下的所有表
pig pg repack -a -j 4             # 所有库，4 个并行任务
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--all` | `-a` | 所有数据库 |
| `--schema` | | 一个模式下的所有表 |
| `--table` | `-t` | 指定表 |
| `--jobs` | `-j` | 并行任务数，默认 1 |
| `--verbose` | `-V` | 将 `pg_repack` 消息级别设为 `DEBUG` |
| `--plan` | | 只列出表，不执行 |
{.full-width}

## 参数调优 {#parameter-tuning-commands}

### pg tune {#pg-tune}

根据 CPU 核数、内存、磁盘容量、PostgreSQL 版本和负载类型，输出内存、并行与 WAL 相关参数的
建议起始值。计算公式假定使用 SSD。命令只打印结果，不修改任何配置文件。

```bash
pig pg tune                       # 自动探测硬件，使用 oltp 配置
pig pg tune -p olap               # 分析型负载
pig pg tune -c 8 -m 32768 -d 500  # 按另一台机器计算：8 核、32 GiB 内存、500 GB 磁盘
pig pg tune -C 500 -R 0.3         # 500 个连接，内存的 30% 给 shared_buffers
pig pg tune -o json               # 参数在 data.parameters 中
```

| 选项 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--profile` | `-p` | `oltp` | `oltp`、`olap`、`tiny` 或 `crit` |
| `--cpu` | `-c` | 自动探测 | CPU 核数 |
| `--mem` | `-m` | 自动探测 | 内存，单位 MB |
| `--disk` | `-d` | 自动探测 | 数据盘容量，单位 GB |
| `--max-conn` | `-C` | 100 | `max_connections` |
| `--shmem-ratio` | `-R` | 0.25 | `shared_buffers` 占内存的比例，范围 0.1 到 0.4 |
{.full-width}

在 Linux 和 macOS 上，PIG 默认按整机内存和数据目录所在文件系统的总容量计算。探测不到内存时，
PIG 会发出警告，按每核 2 GiB 估算。指定了 `--cpu` 时，估算采用该核数。在共享主机或容器中，
用 `--cpu`、`--mem` 和 `--disk` 指定分给 PostgreSQL 的资源。自动探测到的核数和内存可能超过容器配额。
看到磁盘容量警告时，请核对 WAL 大小。

| 配置 | 适用场景 | 特点 |
|:---|:---|:---|
| `oltp` | 事务型负载 | 连接数、缓存与并行度均衡 |
| `olap` | 分析型负载 | 更多并行进程，更大的工作内存 |
| `tiny` | 小规格机器 | 内存占用小，并行度最低 |
| `crit` | 延迟敏感的核心系统 | 不使用并行收集，响应时间更稳定 |
{.full-width}

PIG 只输出目标版本中存在的参数。找不到 PostgreSQL 安装时，EL 8 按 PG 18 计算，其他受支持平台按 PG 19 计算。例如
`io_workers` 只在 PostgreSQL 18 下出现，因为 PostgreSQL 19 会动态调整 I/O 工作进程数量。

文本输出里带有一行状态信息，请只把参数行复制到配置文件中，不要把整个输出重定向进去。脚本中
请读取 `-o json` 结果里的 `data.parameters`。按各参数的要求重新加载或重启 PostgreSQL。

## 实例副本 {#instance-fork}

### pg fork {#pg-fork}

fork 是本机实例的一份完整物理副本，放在新的数据目录里，使用独立的端口。需要用真实数据、又
不能碰原实例时就用它：演练迁移或升级、在生产规模的表上复现问题、跑一条很重的分析查询，或者
验证恢复出来的备份。用完直接删掉。

```bash
pig pg fork dev --plan            # 先看复制方式和目标位置
pig pg fork dev                   # 把 /pg/data 复制到 /pg/data-dev，不启动
pig pg fork start dev             # 在分配给副本的端口上启动
pig pg psql -D /pg/data-dev       # 连接这个副本
pig pg fork list                  # 列出副本及其端口、状态和存在时长
pig pg fork rm dev --stop         # 停止并删除
```

PIG 这样制作副本：

- 源实例在运行时，通过 PostgreSQL 的备份接口（配合快速检查点）在线复制出一致的副本；源实例
  已停止时直接复制文件。
- 源和目标位于同一个支持写时复制的文件系统上（开启 `reflink=1` 的 XFS、Btrfs、bcachefs 或
  OCFS2）时，文件以克隆方式复制。否则做完整复制，需要与源实例同样大小的空闲空间；此时 PIG 会
  给出警告并倒数五秒，你可以按 Ctrl+C 取消。
- PIG 会改写副本的配置，让它使用自己的数据目录和端口，关闭 WAL 归档，并清除恢复命令和复制状态。
  因此副本不会往源实例的备份仓库里写东西，也不会去跟随源实例的主库。
- 副本不会注册到 Pigsty、systemd 或 Patroni，只在你让它运行时运行。

按名称创建的副本放在 `/pg/data-<name>`，属于受管副本：`fork list` 能看到它们，启停和删除都按
名称操作。`--dst-data DIR` 会在别处创建非受管副本，它不出现在 `fork list` 中，之后的命令也要用
`--dst-data` 指定。PIG 会在每个副本里写入 `fork.json`，只替换或删除带有这个文件的目录（或空目录）；
`fork rm NAME -f` 还能清理元数据缺失的 `/pg/data-NAME`。正在运行的副本不会被替换，目标目录也
不能与源数据目录重叠。

副本可在 `fork.json` 的 `target.server_path` 中保留源实例的服务端路径。`--start`、稍后启动和换端口都会重新核对本机安装。仅复制时可以暂缺工具。旧副本没有路径记录且同一大版本有多套安装时，请先用正确安装的 `pg_ctl` 启动副本一次。

创建选项（`pig pg fork <name>` 是 `pig pg fork init <name>` 的简写）：

| 选项 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--src-data` | | `$PG_DATA`，其次 `/pg/data` | 源数据目录，`-D` 也可以设置 |
| `--src-port` | | `$PG_PORT`，其次 `5432` | 源实例端口 |
| `--dst-port` | | 从 15432 起第一个空闲端口 | 副本端口 |
| `--dst-data` | | `/pg/data-<name>` | 非受管副本的目标目录 |
| `--start` | `-s` | | 复制完成后启动副本 |
| `--timeout` | `-t` | 60 | 等待启动的秒数 |
| `--force` | `-f` | | 替换已停止的同名副本，并跳过等待 |
| `--yes` | `-y` | | 跳过确认等待 |
| `--plan` | | | 只看计划，不复制 |
{.full-width .wide .expand}

管理副本：

| 命令 | 选项 | 说明 |
|:---|:---|:---|
| `pig pg fork list` | `-o json` | 列出受管副本，也可直接执行 `pig pg fork --list`，省略副本名 |
| `pig pg fork start NAME` | `--dst-port`、`-t`、`--plan` | 启动副本，可以换一个端口 |
| `pig pg fork stop NAME` | `-m`、`-t`、`--plan` | 停止副本 |
| `pig pg fork rm NAME` | `--stop`、`-m`、`-t`、`-f`、`-y`、`--plan` | 删除副本；运行中的副本需要加 `--stop` |
{.full-width .wide .expand}

非受管副本把 `NAME` 换成 `--dst-data DIR`。`fork rm` 删除前会倒数五秒，加 `-y` 或 `-f` 可跳过。

`fork list` 输出 `NAME`、`PORT`、`STATE`、`PID`、`AGE`、`SOURCE`、`COPY`、`DATA` 几列。`STATE`
取值为 `running`、`stopped`、`orphan`（`/pg/data-*` 目录的副本元数据缺失或损坏）或 `unknown`；
处于 `unknown` 状态的副本不能启动、停止或删除。使用 `-o json` 时，记录位于 `data` 数组中，
包含源、目标、复制方式和管理命令。

## 日志 {#log-commands}

日志命令读取 `/pg/log/postgres` 下的 PostgreSQL CSV 日志，共用以下选项：

| 选项 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--log-dir` | | `/pg/log/postgres` | 日志目录 |
| `--lines` | `-n` | 50 | 显示的行数 |
| `--follow` | `-f` | | 持续跟踪最新日志（`pg log` 与 `pg log tail`） |
{.full-width}

当前用户读不了日志目录时，PIG 会通过 `sudo` 重试。`pg log -o json` 和 `pg log show -o json`
每条日志记录输出一个 JSON 对象（JSONL）。`pg log list` 支持 JSON 和 YAML，返回单个结果对象。持续跟踪、`less` 和 `grep` 只支持文本模式。

### pg log {#pg-log}

显示最新日志的末尾，或者用 `-f` 持续跟踪。

```bash
pig pg log                        # 最后 50 行
pig pg log -n 200                 # 最后 200 行
pig pg log -f                     # 持续跟踪
```

### pg log list {#pg-log-list}

列出日志文件。

```bash
pig pg log list
pig pg log list --log-dir /var/log/postgresql
```

### pg log tail {#pg-log-tail}

像 `tail -f` 一样跟踪日志文件。别名 `t`、`f`。

```bash
pig pg log tail                   # 最新的 CSV 日志
pig pg log tail postgresql-Mon.csv -n 100
```

### pg log show {#pg-log-show}

打印日志文件的末尾。别名 `cat`、`c`。

```bash
pig pg log show                   # 最新的 CSV 日志
pig pg log show postgresql-Mon.csv -n 100
```

### pg log less {#pg-log-less}

用 `less` 打开日志文件，并定位到末尾。别名 `vi`、`v`。

```bash
pig pg log less
pig pg log less postgresql-Mon.csv
```

### pg log grep {#pg-log-grep}

搜索日志文件。别名 `g`、`search`。

```bash
pig pg log grep ERROR             # 在最新日志中搜索
pig pg log grep -C 3 'deadlock'   # 带上下文 3 行
pig pg log grep --ignore-case timeout postgresql-Mon.csv
```

| 选项 | 简写 | 说明 |
|:---|:---|:---|
| `--ignore-case` | | 不区分大小写 |
| `--context` | `-C` | 每个匹配前后显示的行数 |
{.full-width}

## systemd 服务 {#pg-svc}

`pig pg svc`（也可写作 `service` 或 `s`）通过 `systemctl` 控制 Pigsty 安装的 `postgres` systemd
服务。实例由 systemd 托管时用它；前面的 `start`、`stop` 等命令则直接调用 `pg_ctl`。发行版自带的
服务（如 `postgresql-18`、`postgresql@18-main`）请直接用 `systemctl` 加真实的服务名操作。

| 命令 | 别名 |
|:---|:---|
| `pig pg svc start` | `boot`、`up` |
| `pig pg svc stop` | `halt`、`dn`、`down` |
| `pig pg svc restart` | `reboot`、`rt` |
| `pig pg svc reload` | `rl`、`hup` |
| `pig pg svc status` | `st`、`stat` |
{.full-width}

## 工具与权限 {#tools-and-privileges}

`pig pg` 调用所选 PostgreSQL 安装中的 `initdb`、`pg_ctl`、`psql` 和 `pg_repack`；`pig pg` 没有
提供的选项，请直接使用这些工具。它们以数据库系统用户身份运行（[PIG 如何切换用户](/zh/cmd/#run-as-dbsu)）。
`pg svc` 需要 root 权限和 systemd。这些命令面向 Linux。

## 设计记录 {#design-records}

- [七成正确的调优器：界定 pig pg tune 的边界](/zh/design/pg-tune/)
- [PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)
