---
title: "pig postgres"
description: "初始化、启停、查看和维护本机的 PostgreSQL 实例。"
weight: 160
icon: fas fa-database
categories: [参考]
tags: [postgres]
---

`pig postgres`（别名 `pig pg`）以数据库操作系统用户身份运行本机的 PostgreSQL 工具，用于管理独立实例。Patroni 集群请用 [pig pt](/zh/pt/)，从备份回退实例请用 [pig pitr](/zh/pitr/)。

## 常用操作 {#quick-start}

```bash
pig pg status  # 查看本机实例及相关服务
pig pg psql postgres -c 'SHOW data_directory'  # 确认当前 SQL 连接的是哪个数据目录
pig pg ps -d app  # 列出 app 库上的会话
pig pg vacuum app -t orders  # 清理 orders 表
pig pg log list  # 列出日志文件、大小和修改时间
```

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
| [`vacuum`](#pg-vacuum) | `vac`、`vc` | 执行 `VACUUM`，可选 `VACUUM FULL` |
| [`analyze`](#pg-analyze) | `ana`、`az` | 刷新优化器统计信息 |
| [`freeze`](#pg-freeze) | | 执行 `VACUUM (FREEZE)` |
| [`repack`](#pg-repack) | `rp` | 用 `pg_repack` 在线重建膨胀的表 |
| [`tune`](#pg-tune) | `tuning` | 按本机硬件输出调优参数 |
| [`log`](#pg-log) | `l` | 查看 PostgreSQL 日志 |
| [`svc`](#pg-svc) | `service`、`s` | 控制 `postgres` systemd 服务 |
{.full-width}

## 选择实例 {#global-options}

`-D DIR` 为 `pg_ctl` 与 `initdb` 指定数据目录，默认 `/pg/data`。用 `-v 17` 选择 PostgreSQL 17，用 `-U USER`（`--dbsu`）选择数据库操作系统用户，默认先取 `$PIG_DBSU`，再取 `postgres`。该用户需要拥有数据目录并能运行 PostgreSQL 工具。

SQL 命令使用数据库操作系统用户的默认连接。在有多个实例的主机上，先在该用户环境中设置 `PGHOST`、`PGPORT`，用 `SHOW data_directory` 确认目标，再做维护。本版单给 `-D` 不会为 SQL 连接选择套接字或端口。

## 实例控制 {#service-control-commands}

### pg init {#pg-init}

用 `initdb` 初始化空目录。默认传入编码 `UTF8` 和 locale `C`，可用 `-E` 和 `--locale` 修改。`-k` 显式开启数据校验和，其他 `initdb` 参数放在 `--` 后。

```bash
pig pg init -v 17 -D /pg/data-demo -k  # 创建启用校验和的 PostgreSQL 17 实例
pig pg init -D /pg/data-demo -- --waldir=/pg/wal-demo  # 初始化时把 WAL 放到另一个卷
```

> [!WARNING]
> 目录中已有初始化的实例时，`--force`（`-f`）授权删除整个目录并重新初始化。PIG 会检查该目录上是否有 PostgreSQL 在运行。使用前请核对路径、停止实例并保留备份。

### pg start {#pg-start}

用 `pg_ctl start` 启动已初始化的数据目录。`-l FILE` 指定启动日志，`--timeout`（`-t`）以秒为单位，默认取 `PGCTLTIMEOUT`，未设置时为 60 秒。`--no-wait`（`-W`）不等待就绪。若实例已运行，PIG 默认报错；`-y` 允许继续尝试启动。

```bash
pig pg start -D /pg/data-demo -l /pg/data-demo/start.log -O '-p 5433'  # 在 5433 端口启动，记录启动输出
```

### pg stop {#pg-stop}

`pig pg stop` 默认用 `pg_ctl stop` 快速关库。`-m smart` 等所有客户端断开，`-m immediate` 立即终止进程，下次启动时须执行崩溃恢复。用 `-t 秒数` 调整等待时间，`-W` 直接返回。由 Patroni 托管时，先处理 Patroni 服务。

```bash
pig pg stop -D /pg/data-demo -m fast  # 回滚未提交事务并停止实例
```

```bash
pig pg stop -D /pg/data-demo --plan  # 预览停库计划
```

### pg restart {#pg-restart}

重启会中断客户端连接。关闭模式和超时选项与 `stop` 相同。`--options` 可传入新的服务器启动参数。

```bash
pig pg restart -D /pg/data-demo -O '-p 5433'  # 用 5433 端口重启实例
```

```bash
pig pg restart -D /pg/data-demo --plan  # 查看重启计划
```

### pg reload {#pg-reload}

不重启实例，重新加载 `postgresql.conf` 和 `pg_hba.conf`（即 `pg_ctl reload`，发送 `SIGHUP`）。

```bash
pig pg reload
pig pg reload -D /data/pg18
```

### pg status {#pg-status}

`pig pg status -D /pg/data-demo` 查看 `pg_ctl status`、进程和本机服务。即使实例已经停止，文本状态汇总也可能返回 0。应阅读实际状态，或用 `pg_isready` 检查目标端口。

### pg promote {#pg-promote}

`pig pg promote -D /pg/data-demo` 调用 `pg_ctl promote`。提升会结束恢复并将备库变为可写，执行前先核对恢复的数据。`-t` 调整等待时间，`-W` 不等待。Patroni 管理的集群请用集群切换命令。

### pg role {#pg-role}

`pig pg role` 输出 `primary`、`replica` 或 `unknown`，加 `-V` 可看判断依据。PIG 会检查本机进程、SQL 和恢复标记。多实例环境请连到目标服务器执行 `SELECT pg_is_in_recovery()` 核实。

## 连接与查询 {#connection-and-query-commands}

### pg psql {#pg-psql}

```bash
pig pg psql app  # 打开 app 库的交互式会话
pig pg psql postgres -c 'SELECT 1'  # 返回 1
pig pg psql app -f /srv/sql/migrate.sql  # 执行数据库系统用户可读的脚本
```

需要遇错即停时，请在脚本首行写 `\set ON_ERROR_STOP on`。省略数据库名时，连接 `postgres`。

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

先列出匹配会话，再加 `-x` 终止连接。`-c -x` 只取消查询。`--pid` 选择单个进程，`-u`、`-d`、`-s`、`-q` 分别按用户、数据库、状态、查询文本筛选。`-a` 包括后台进程，`--watch N` 每隔 N 秒重复执行。

```bash
pig pg kill -d app -s idle  # 列出 app 库的空闲客户端
pig pg kill -d app -s idle -x  # 断开上述连接
```

`--pid` 请传正整数。值为 0 时可能退回到按过滤条件选择会话。启用 `-x` 前，请用相同参数预览并核对 PID。

## 数据库维护 {#database-maintenance-commands}

省略库名时使用 `postgres`，`-a` 将操作应用到多个数据库。用 `--schema 模式 -t 表名` 指定一张表，加 `-V` 输出详细信息。

对 `vacuum`、`analyze` 和 `freeze` 使用 `-a` 时，本版忽略 `--schema` 和 `-t`，逐库处理整个数据库。要限制到一张表，请逐个指定库名和表名。

### pg vacuum {#pg-vacuum}

```bash
pig pg vacuum app --schema public -t orders  # 清理 public.orders 的死元组
pig pg vacuum app -t orders --full  # 持排他锁重写 orders 表
```

`--full` 重写期间会阻塞该表的读写。请安排维护窗口，指定该选项即执行。

单给 `--schema` 时，本版在 `DO` 块中逐表执行。模式中有表时 PostgreSQL 拒绝 `VACUUM` 和 `VACUUM (FREEZE)`。按模式 `ANALYZE` 可以执行。

### pg analyze {#pg-analyze}

```bash
pig pg analyze app -t orders  # 批量写入后刷新 orders 的查询规划统计
pig pg analyze -a  # 为各库刷新统计信息
```

### pg freeze {#pg-freeze}

```bash
pig pg freeze app --schema public -t orders  # 冻结表中的旧事务 ID
```

### pg repack {#pg-repack}

先安装 `pg_repack` 软件包，并在每个目标数据库创建同名扩展。在线重建表和索引时仍需短暂的排他锁。可指定表或模式，`-j N` 指定并行任务数，默认 1。

```bash
pig pg repack app -t orders --plan  # 预览重建操作
pig pg repack app -t orders  # 重建指定表
```

预览也可写作 `--dry-run`。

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

| 配置 | 适用场景 | 特点 |
|:---|:---|:---|
| `oltp` | 事务型负载 | 连接数、缓存与并行度均衡 |
| `olap` | 分析型负载 | 更多并行进程，更大的工作内存 |
| `tiny` | 小规格机器 | 内存占用小，并行度最低 |
| `crit` | 延迟敏感的核心系统 | 不使用并行收集，响应时间更稳定 |
{.full-width}

PIG 按指定的 PostgreSQL 大版本计算，探测失败时按 17 计算。目标版本为 18 或更高时都会输出 `io_workers`。写入配置前，请确认目标服务器支持这些参数。

文本输出里带有一行状态信息，请只把参数行复制到配置文件中，不要把整个输出重定向进去。脚本中
请读取 `-o json` 结果里的 `data.parameters`。按各参数的要求重新加载或重启 PostgreSQL。

## 日志 {#log-commands}

CSV 日志默认放在 `/pg/log/postgres`，可用 `--log-dir DIR` 改写。省略文件名时选择最新的 CSV 日志。

### pg log {#pg-log}

在下面选择日志操作。单独执行 `pig pg log` 显示子命令帮助。

### pg log list {#pg-log-list}

列出日志文件。

```bash
pig pg log list
pig pg log list --log-dir /var/log/postgresql
```

### pg log tail {#pg-log-tail}

```bash
pig pg log tail -n 25  # 先显示末尾 25 行，再持续跟踪，默认 50 行
```

### pg log cat {#pg-log-cat}

```bash
pig pg log cat postgresql-Mon.csv -n 20  # 查看末尾 20 行后退出，默认 100 行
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

本机需安装 PostgreSQL 客户端和服务端工具。当前账号就是数据库操作系统用户时直接执行，root 用 `su` 切换，普通用户通过 `sudo` 切换。`pg svc` 调用 `systemctl` 操作名为 `postgres` 的 unit，非 root 用户执行时会调用 sudo。

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/63e2bd95844854d8e60ba5e065c8cba6458ecfe2/content/docs/pig/pg.md)

按本版命令和运行结果校订。
