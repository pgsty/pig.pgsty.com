---
title: "pig pgbackrest"
description: "不用反复指定 stanza、配置文件和数据库用户，一条命令完成 pgBackRest 备份、查看与清理"
weight: 180
icon: fas fa-database
categories: [参考]
tags: [pgbackrest]
---

Pigsty 的 PostgreSQL 备份由 [pgBackRest](https://pgbackrest.org/) 完成。手工执行时，
每次都要先切到 `postgres` 用户，再带上 `--stanza` 和 `--config`。`pig pgbackrest`（别名 `pig pb`）
替你做了这些：以[数据库操作系统用户](/zh/cmd/#run-as-dbsu)身份执行 pgBackRest，从
`pgbackrest.conf` 里读出 stanza，把备份、查看、清理、管理 stanza、看日志这些日常操作各缩成一条短命令。

`pig pb restore` 只负责恢复文件，PostgreSQL 的停止与启动由你自己处理。要把正在运行的实例或
Patroni 成员回退到某个时间点，请用 [`pig pitr`](/zh/pitr/)，它连同服务启停一起处理。

## 命令概览 {#command-overview}

| 命令 | 别名 | 对应 pgBackRest | 用途 |
|:---|:---|:---|:---|
| `pb info` | `i` | `info` | 查看备份集与已归档 WAL 的范围 |
| `pb list` | `ls` | `info`、配置文件 | 列出备份集、仓库或 stanza |
| `pb backup` | `b` | `backup` | 执行全量、差异或增量备份 |
| `pb expire` | `e` | `expire` | 按保留策略或备份标签删除备份 |
| `pb restore` | `r` | `restore` | 把备份文件恢复到已停止的数据目录 |
| `pb create` | `c` | `stanza-create` | 首次备份前初始化 stanza |
| `pb upgrade` | `u` | `stanza-upgrade` | PostgreSQL 大版本升级后更新 stanza |
| `pb delete` | `d` | `stanza-delete` | 删除 stanza 及其全部备份 |
| `pb check` | `ck` | `check` | 检查配置、仓库可达性与 WAL 归档 |
| `pb start` | `up` | `start` | 恢复 pgBackRest 操作 |
| `pb stop` | `dw` | `stop` | 维护期间阻止新的 pgBackRest 操作 |
| `pb log` | `l` | | 查看、列出或跟踪 pgBackRest 日志 |
{.full-width}

## 第一次备份 {#quick-start}

第一次备份之前，pgBackRest 需要三样东西：一个备份仓库；`pgbackrest.conf` 里指向数据目录的
stanza；PostgreSQL 通过 pgBackRest 归档 WAL。Pigsty 会把这三样都配好。自己搭建的主机，
最小配置如下：

```ini
# /etc/pgbackrest/pgbackrest.conf
[global]
repo1-path=/pg/backup
repo1-retention-full=2

[pg-meta]
pg1-path=/pg/data
```

```ini
# postgresql.conf（修改 archive_mode 需要重启）
archive_mode = on
archive_command = 'pgbackrest --stanza=pg-meta archive-push %p'
```

仓库类型等其他配置见 [pgBackRest 用户指南](https://pgbackrest.org/user-guide.html)。
然后创建 stanza、确认归档正常，再做一次全量备份：

```bash
pig pb create          # 在仓库中初始化 stanza
pig pb check           # 确认 WAL 归档与仓库访问正常
pig pb backup full     # 第一次全量备份
pig pb info            # 查看备份集与已归档的 WAL 范围
```

## 全局参数 {#global-options}

以下参数对所有 `pig pb` 子命令生效：

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--stanza` | `-s` | stanza 名称；省略时从配置文件中探测 |
| `--config` | `-c` | 配置文件，默认 `/etc/pgbackrest/pgbackrest.conf` |
| `--repo` | `-r` | 配置了多个仓库时，指定仓库编号（`1`、`2`……） |
| `--dbsu` | `-U` | 数据库操作系统用户，默认取 `$PIG_DBSU`，再退回 `postgres` |
{.full-width}

不带 `-s` 时，PIG 使用配置文件中第一个名称不以 `global` 开头的小节。如果文件里定义了多个
stanza，PIG 会给出警告但仍使用第一个，所以这种情况请显式指定 `-s`。`pb delete` 从不猜测：
存在多个 stanza 时必须指定 `-s`。

有多个仓库时，用 `-r` 指定备份到哪里、查看哪个仓库：

```bash
pig pb backup -r 2     # 备份到 repo2
pig pb info -r 2       # 只看 repo2
```

## 信息查询 {#information-commands}

### pb info {#pb-info}

列出每个备份集的类型、时间和大小，以及已归档 WAL 的范围。WAL 范围决定了恢复最远能到哪个时间点。

```bash
pig pb info                            # 格式化摘要
pig pb info --set 20250101-120000F     # 查看单个备份集
pig pb info --raw --raw-output json    # pgBackRest 原生 JSON
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--set` | | 只看指定备份集 |
| `--raw` | `-R` | 原样输出 pgBackRest 的结果 |
| `--raw-output` | | 配合 `--raw` 使用的格式：`text` 或 `json` |
{.full-width}

### pb list {#pb-ls}

列出备份集（默认）、已配置的仓库或 stanza。

```bash
pig pb ls              # 备份集，来自 pgbackrest info
pig pb ls repo         # pgbackrest.conf 中定义的仓库
pig pb ls stanza       # pgbackrest.conf 中定义的 stanza
```

## 备份 {#backup-commands}

### pb backup {#pb-backup}

执行物理备份。pgBackRest 从主库备份，所以 PIG 会先检查本机实例的角色：如果是从库、没有运行，
或者无法判断角色，就不会执行。

```bash
pig pb backup          # pgBackRest 默认：增量；还没有全量备份时自动做全量
pig pb backup full     # 全量：复制全部数据
pig pb backup diff     # 差异：自上次全量以来的变化
pig pb backup incr     # 增量：自上次任意类型备份以来的变化
```

全量备份最慢，恢复最简单；增量备份最省，但恢复时需要从上一个全量备份起的整条备份链。
常见做法是每周一次全量、每天一次增量。

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--force` | `-f` | 跳过 PIG 的主库检查；pgBackRest 自身的检查仍然生效 |
{.full-width}

只有当你的 pgBackRest 配置自己处理了角色问题时，才使用 `--force`。

完整备份集的标签以 `F` 结尾。差异备份与增量备份的完整标签还包含后缀，末尾分别为 `D` 和 `I`。从 `pig pb info` 复制完整标签传给 `--set`。 本版从备份输出提取标签时可能只保留全量备份部分。

主库检查可能用到本机其他实例的进程信息。一台主机有多个实例时，先连接 stanza 对应的端口，确认 `SELECT pg_is_in_recovery()` 返回 `false`。

### pb expire {#pb-expire}

删除保留策略不再需要的备份和已归档 WAL。保留策略写在 `pgbackrest.conf` 里：

```ini
[global]
# 保留最近两个全量备份及依赖它们的备份
repo1-retention-full=2
# 差异保留数为四，全量备份也计入
repo1-retention-diff=4
```

```bash
pig pb expire --plan                       # 试运行：看看会删掉什么
pig pb expire                              # 按保留策略清理
pig pb expire --set 20250101-120000F -y    # 删除指定备份集
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--plan` | | 执行 pgBackRest 试运行，列出将被删除的内容 |
| `--set` | | 删除该备份集，以及所有依赖它的备份 |
| `--yes` | `-y` | 跳过 `--set` 所需的确认 |
{.full-width}

`--set` 需要确认，因为基于该备份集的增量和差异备份会一并删除。WAL 保留策略仍然生效。
具体规则见 [`pgbackrest expire`](https://pgbackrest.org/command.html#command-expire)。

例如仓库中依次有全量、差异、增量三份备份。用差异备份的完整标签运行 `pig pb expire --set LABEL --plan` 后，三份都还在。确认执行后，差异备份和依赖它的增量备份消失，全量备份仍在。

## 恢复 {#restore-commands}

### pb restore {#pb-restore}

把备份文件恢复到数据目录，并写好恢复配置。执行前 PostgreSQL 必须已经停止，恢复后由你来启动。
两个恢复命令的区别在于 PIG 替你做多少：

| 步骤 | `pig pitr` | `pig pb restore` |
|:---|:---|:---|
| 停止目标目录上的 Patroni | Patroni 在运行时自动停止 | Patroni 在运行时拒绝执行 |
| 停止 PostgreSQL | 自动停止，失败会重试 | 必须事先停止 |
| 用 pgBackRest 恢复文件 | 是 | 是 |
| 启动 PostgreSQL | 自动启动，除非指定 `--no-restart` | 由你启动 |
| 验证、提升、恢复 Patroni | 由你执行，PIG 打印好命令 | 由你执行 |
{.full-width}

服务启停已经由你掌控时（比如写在脚本里，或者是单机实例），用 `pb restore`；其他情况用
[`pig pitr`](/zh/pitr/)。

```bash
pig pb restore -d                               # 最新状态：回放全部已归档 WAL
pig pb restore -t "2025-01-01 12:00:00+08"      # 停在某个时间点
pig pb restore -I                               # 备份一致后立即停止
pig pb restore -b 20251225-120000F -d           # 从指定备份集开始
pig pb restore -d --plan                        # 只看计划，不做任何改动
pig pb restore -d -- --delta                    # 复用已有目录中校验一致的文件
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--default` | `-d` | 恢复到已归档 WAL 的末尾 |
| `--immediate` | `-I` | 恢复到备份的一致性点 |
| `--time` | `-t` | 恢复到指定时间 |
| `--name` | | 恢复到命名还原点 |
| `--lsn` | | 恢复到指定 LSN |
| `--xid` | | 恢复到指定事务 ID |
| `--set` | `-b` | 起始备份集，需与恢复目标同时使用 |
| `--data` | `-D` | 目标数据目录，默认依次取 `pg1-path`、`$PGDATA`、`/pg/data` |
| `--exclusive` | `-X` | 停在目标之前，而不是之后 |
| `--target-action` | | 到达目标后：`pause`、`promote` 或 `shutdown` |
| `--target-timeline` | `-T` | 时间线：`latest`、`current`、数字或 `0xHEX` |
| `--plan` | | 只显示计划，不执行恢复 |
| `--yes` | `-y` | 跳过确认提示 |
{.full-width .wide .expand}

必须且只能指定一个恢复目标；不指定时命令打印帮助后退出。恢复目标的组合规则、时间格式，以及
`--` 之后可以追加哪些 pgBackRest 参数，都与 `pig pitr` 相同，见[恢复目标](/zh/pitr/#recovery-target)、
[时间格式](/zh/pitr/#time-format)和[原生恢复参数](/zh/pitr/#native-restore-options)。
恢复会覆盖目标目录，因此[需要确认](/zh/cmd/#plan-and-confirm)。

手工恢复 `/pg/data` 上一个单机实例的完整流程：

```bash
pig pg stop -D /pg/data
pig pb restore -D /pg/data -t "2025-01-01 12:00:00+08" --plan   # 先看计划
pig pb restore -D /pg/data -t "2025-01-01 12:00:00+08" -- --delta
pig pg start -D /pg/data
pig pg psql -D /pg/data         # 检查数据；此时恢复暂停在目标点
pig pg promote -D /pg/data      # 数据无误后提升为可写主库
```

在空的备用目录中用 `-I` 恢复一份完整备份，命令返回时文件已就位，备用实例仍处于停止状态。在另一个端口启动后，只能读到备份一致点之前的数据。

## Stanza 管理 {#stanza-management-commands}

stanza 是 pgBackRest 的概念，指一个 PostgreSQL 集群的备份配置，以及仓库中为它保存的备份。

### pb create {#pb-create}

在仓库中初始化 stanza。第一次备份前执行一次即可。

```bash
pig pb create                  # PostgreSQL 正在运行（常规情况）
pig pb create --no-online      # PostgreSQL 没有运行
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--no-online` | | 不连接 PostgreSQL，直接创建 stanza |
| `--force` | `-f` | 向 `stanza-create` 传递 `--force` |
{.full-width}

### pb upgrade {#pb-upgrade}

PostgreSQL 大版本升级后（比如从 17 升到 18），更新 stanza，让它接受新版本的备份和 WAL。
升级前的备份仍保留在仓库中。

```bash
pig pb upgrade
pig pb upgrade --no-online     # PostgreSQL 没有运行
```

### pb delete {#pb-delete}

删除一个 stanza，连同它的全部备份和已归档 WAL。

> [!WARNING]
> 确认该 stanza 正在下线，先断开数据库向它发送 WAL 的归档配置，并另存仍需保留的备份。`pig pb stop` 只暂停 pgBackRest 操作，PostgreSQL 仍可提供查询。确认删除后，PIG 调用 `pgbackrest --force stanza-delete`，在线数据库的最后一份全量备份和归档 WAL 也会被删除。

```bash
pig pb stop -s pg-old                # pgBackRest 要求先停止该 stanza
pig pb delete -s pg-old --plan       # 查看将被删除的内容
pig pb delete -s pg-old              # 需要输入 y 或 yes 确认
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--plan` | | 只显示删除计划，不执行 |
| `--yes` | `-y` | 跳过确认提示 |
{.full-width}

## 运行控制 {#control-commands}

### pb check {#pb-check}

检查 stanza 配置是否正确、仓库是否可达、PostgreSQL 能否通过 pgBackRest 归档 WAL。
每次改完配置都应该跑一次。

```bash
pig pb check
```

`check` 不读取备份文件。要校验已存储备份与 WAL 的校验和，请直接运行 pgBackRest 的
[`verify`](https://pgbackrest.org/command.html#command-verify) 命令。

### pb start {#pb-start}

`pb stop` 之后，重新允许 pgBackRest 操作。

```bash
pig pb start
```

### pb stop {#pb-stop}

阻止本机启动新的 pgBackRest 进程，用于维护期间。

```bash
pig pb stop            # 正在运行的操作会继续完成
pig pb stop --force    # 同时终止正在运行的操作
```

停止期间 `archive-push` 同样会失败，WAL 会在 `pg_wal` 中堆积，直到执行 `pig pb start`。

## 日志 {#log-commands}

### pb log {#pb-log}

读取配置文件中 `log-path` 指定目录下的 pgBackRest 日志，未配置时使用 `/pg/log/pgbackrest`。
当前账号没有权限读取该目录时，PIG 以数据库操作系统用户身份读取。

```bash
pig pb log             # 最新日志的最后 50 行
pig pb log -n 200      # 最后 200 行
pig pb log -f          # 跟踪最新日志
pig pb log list        # 列出日志文件，最新的在前
pig pb log show        # 等同于 pig pb log（别名 cat）
pig pb log tail        # 跟踪日志（别名 t、f、follow）
```

| 参数 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--lines` | `-n` | 50 | 显示的行数 |
| `--follow` | `-f` | false | 跟踪日志；`tail` 始终跟踪 |
{.full-width}

`pb log` 与 `pb log show` 可以用 `-o json` 输出 JSON Lines；跟踪模式只输出文本。

`show` 和 `tail` 都取最新的日志。查看旧文件时，先运行 `pig pb log list` 找到文件名，再在日志目录中用 `less` 打开。

## 默认值与权限 {#paths-and-privileges}

| 设置 | 默认值 |
|:---|:---|
| 配置文件 | `/etc/pgbackrest/pgbackrest.conf` |
| stanza | 配置文件中第一个非 `global` 小节 |
| 日志目录 | `log-path`，否则 `/pg/log/pgbackrest` |
| 恢复数据目录 | `--data`，否则依次取 `pg1-path`、`$PGDATA`、`/pg/data` |
{.full-width}

pgBackRest 以[数据库操作系统用户](/zh/cmd/#run-as-dbsu)身份运行，该用户需要能读取配置文件，
并能访问数据目录和备份仓库。切换系统用户时请给 `-c`、`-D` 传绝对路径。PIG 没有封装的
pgBackRest 命令，请直接运行 `pgbackrest`。

## 设计记录 {#design-record}

[PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)解释了为什么 `pb restore` 这个底层原语
和 `pig pitr` 这个编排流程要保持为两个独立的命令。

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/33bf2befce88a042a4b0e34e56e9e71163c07c78/content/docs/pig/pb.md)

按本版命令和运行结果校订。
