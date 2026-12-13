---
title: "pig pgbackrest"
description: "不用反复指定 stanza、配置文件和数据库用户，一条命令完成 pgBackRest 备份、查看与清理"
weight: 180
icon: fas fa-database
categories: [参考]
tags: [pgbackrest]
---

`pig pgbackrest`（别名 `pig pb`）以数据库操作系统用户身份调用本机的 pgBackRest，用于配置 stanza、创建物理备份并把文件还原到已停止的数据目录。还需要启停 PostgreSQL 时，请用 [pig pitr](/zh/pitr/)。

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

## 命令概览 {#command-overview}

| 命令 | 别名 | 用途 |
|:---|:---|:---|
| `info` | `i` | 查看备份及归档 WAL |
| `ls` | `list`, `l` | 列出备份、仓库或 stanza |
| `backup` | `bk`, `b` | 创建全量、差异或增量备份 |
| `expire` | `ex`, `e` | 应用保留策略或清理指定备份集 |
| `restore` | `rt`, `r`, `pitr` | 还原文件并写入恢复设置 |
| `create` / `upgrade` | `cr` / `up` | 创建 stanza 或在数据库大版本升级后更新 stanza |
| `delete` | `del`, `rm` | 删除 stanza 及全部备份 |
| `check` | `ck` | 检查仓库和 WAL 归档 |
| `start` / `stop` | `on` / `off` | 允许或暂停 pgBackRest 操作 |
| `log` | `lg` | 列出或读取备份日志 |
{.full-width}

## 全局参数 {#global-options}

`-c 文件` 指定配置文件（默认 `/etc/pgbackrest/pgbackrest.conf`），`-s 名称` 选择 stanza，`-r 编号` 选择备份仓库，`-U 用户` 选择操作系统用户，默认取 `$PIG_DBSU`，其次为 `postgres`。省略 `-s` 时取第一个非全局 stanza，一台机器管理多个集群时请显式指定。

## 信息查询 {#information-commands}

### pb info {#pb-info}

```bash
pig pb info -s pg-meta  # 查看备份标签、时间与 WAL 范围
pig pb info --raw --raw-output json  # 读取 pgBackRest 原生 JSON
```

用 `--set 标签` 查看一个备份集。应复制完整标签，包括差异或增量备份的后缀。

`pig pb info -o json` 返回 PIG 的结果对象，pgBackRest 原始格式请用 `--raw`。

### pb list {#pb-ls}

列出备份集（默认）、已配置的仓库或 stanza。

```bash
pig pb ls              # 备份集，来自 pgbackrest info
pig pb ls repo         # pgbackrest.conf 中定义的仓库
pig pb ls stanza       # pgbackrest.conf 中定义的 stanza
```

## 备份 {#backup-commands}

### pb backup {#pb-backup}

PIG 先检查本机探测到的数据库角色。多实例主机上，应连到目标库，用 SQL 核实它确实是主库。`--force` 可跳过 PIG 的角色检查，pgBackRest 仍会检查 stanza 和仓库。

```bash
pig pb backup full  # 建立一条新备份链
pig pb backup diff  # 备份自全量备份以来的变化
pig pb backup incr  # 备份自上一份备份以来的变化
```

省略类型时使用 pgBackRest 默认的增量备份；空仓库的第一份备份会转为全量。完成后用 `pig pb info` 核对新标签。

### pb expire {#pb-expire}

在 `pgbackrest.conf` 的 `[global]` 段单独写一行 `repo1-retention-full=2`，即可保留最近两份全量备份。注释应另起一行。

```bash
pig pb expire --plan  # 查看 pgBackRest 将清理的内容
pig pb expire  # 按配置的保留策略清理
```

`--set 标签` 清理该备份及所有依赖它的备份。若备份链是全量 → 差异 → 增量，清理差异备份会同时删除后面的增量备份，保留前面的全量备份。本版直接执行指定标签的清理，先用同一标签预览。

`--dry-run` 是 `--plan` 的别名。

## 恢复 {#restore-commands}

### pb restore {#pb-restore}

选择一个恢复目标。`-d` 回放到归档 WAL 的末尾，`-I` 回放到备份一致点，`-t 时间`、`-n 名称`、`-l LSN`、`-x XID` 分别按时间、命名恢复点、WAL 位置或事务 ID 恢复。`-b 标签` 指定起始备份，仍需给出恢复目标。对时间、事务或 LSN 目标加 `-X` 可停在目标之前，`-P` 表示到达目标后提升。

`-D` 指定 pgBackRest 写入的数据目录。省略时依次取 stanza 的 `pg1-path`、`$PGDATA`、`/pg/data`。先停掉该目录上的实例，并防止 Patroni 重新拉起它。文本模式显示操作内容后倒数五秒，期间按 Ctrl+C 可取消，倒数结束即执行；`-y` 跳过倒数。需要复用已有文件时，可在 `[global:restore]` 中配置 `delta=y`。本版由 PIG 组装还原参数。

`pb restore` 的结构化输出模式完成检查后立即还原，不经过文本模式的倒数，也不要求显式给出 `--yes`。选择 JSON 输出就会执行恢复。

```bash
sudo install -d -m 700 -o postgres -g postgres /pg/restore-test  # 准备由 postgres 拥有的空目录
pig pb restore -s pg-meta -I -P -D /pg/restore-test  # 恢复到备份一致点，副本保持停止
```

启动副本前先选空闲端口，核对表空间和链接目标。使用独立存储和另一数据目录时，原实例可继续服务。若全量备份中只有 `base` 一行，按一致点恢复的副本启动后也只查到 `base`。文件还原操作不会启动任何服务。[时间格式与实例恢复](/zh/pitr/#time-format)

## Stanza 管理 {#stanza-management-commands}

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

> [!WARNING]
> 确认该 stanza 正在下线，先断开数据库向它发送 WAL 的归档配置，并另存仍需保留的备份。`pig pb stop` 只暂停 pgBackRest 操作，PostgreSQL 仍可提供查询。确认删除后，PIG 调用 `pgbackrest --force stanza-delete`，在线数据库的最后一份全量备份和归档 WAL 也会被删除。

```bash
pig pb stop -s pg-old  # 暂停已下线 stanza 的备份操作
pig pb delete -s pg-old --force  # 授权在倒数结束后删除
```

文本模式必须给 `--force`；`--yes` 可跳过五秒倒数。只给 `--yes` 会失败。

使用 JSON 或 YAML 输出时，`--force` 会授权立即删除。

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

本版读取 `/pg/log/pgbackrest`。`log` 后的第一个参数选择操作，省略时列出文件名。若日志位于其他目录，请用原生工具读取实际路径。

```bash
pig pb log list  # 列出备份日志文件
pig pb log cat pg-meta-backup.log -n 30  # 查看该文件末尾 30 行
pig pb log tail -n 30  # 从末尾 30 行开始跟踪最新日志
```

## 默认值与权限 {#paths-and-privileges}

路径请使用数据库操作系统用户能够访问的绝对路径。当前账号就是该用户时直接执行；root 通过 `su` 切换，普通账号需要 sudo 权限。命令表以外的原生操作请直接使用 `pgbackrest`。

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/63e2bd95844854d8e60ba5e065c8cba6458ecfe2/content/docs/pig/pb.md)

按本版命令和运行结果校订。
