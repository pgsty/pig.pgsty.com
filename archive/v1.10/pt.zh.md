---
title: "pig patroni"
description: "在 Pigsty 节点上原样运行 patronictl，并补充改参数与管理本机 Patroni 服务的辅助命令"
weight: 170
icon: fas fa-infinity
categories: [参考]
tags: [patroni]
---

`pig patroni`（别名 `pig pt`）是 `patronictl` 的一层薄封装。`list`、`switchover`、`edit-config`、
`restart` 等所有 patronictl 命令原样透传，参数、交互提示、输出和退出码都不变，
[patronictl 文档](https://patroni.readthedocs.io/en/latest/patronictl.html)照样适用。
PIG 只补上 patronictl 在节点上留给你自己处理的部分：找到配置文件、以数据库用户身份执行、
用 `pt set` 快捷修改参数，以及管理本机 Patroni 服务、查看状态和日志。

在 Patroni 托管的节点上做集群操作用 `pig pt`；直接控制单个独立的 PostgreSQL 实例，用 [`pig pg`](/zh/pg/)。

## 常用操作 {#quick-start}

在已安装并配置好 Patroni 的节点上执行，把 `pg-meta` 换成你的集群名：

```bash
pig pt list pg-meta                    # 成员、角色、时间线与复制延迟
pig pt show-config pg-meta             # 集群动态配置
pig pt set max_connections=500 --plan  # 预览一次参数修改
pig pt set max_connections=500         # 执行修改，patronictl 展示差异并请求确认
pig pt switchover pg-meta              # 计划内主从切换，patronictl 会交互询问细节
pig pt status                          # 本机服务、进程与集群概况
pig pt log -f                          # 跟踪本机 Patroni 日志
```

原生帮助由 patronictl 提供：`pig pt list --help` 查看单个命令，`pig pt -- --help` 查看根帮助。
单独运行 `pig pt` 显示的是 PIG 自己的帮助。

## 命令概览 {#command-overview}

透传给 `patronictl` 的命令：

| 示例 | 说明 |
|:---|:---|
| `pig pt list [CLUSTER]` | 列出集群成员；加 `--format json` 输出 JSON |
| `pig pt restart CLUSTER [MEMBER]` | 重启整个集群或某个成员的 PostgreSQL |
| `pig pt reload CLUSTER` | 重载 PostgreSQL 配置 |
| `pig pt reinit CLUSTER MEMBER` | 从主库重建某个成员 |
| `pig pt switchover CLUSTER [--candidate X]` | 计划内主从切换 |
| `pig pt failover CLUSTER --candidate MEMBER` | 手动故障切换 |
| `pig pt pause CLUSTER` / `pig pt resume CLUSTER` | 进入或退出维护模式 |
| `pig pt show-config CLUSTER` / `pig pt edit-config CLUSTER` | 查看或编辑动态配置 |
| `pig pt query -c 'select 1'` | 执行查询；这里的 `-c` 是 query 自己的 SQL 参数 |
{.full-width}

与 patronictl 一样，集群名写在成员名之前。

PIG 自己实现的命令：

| 命令 | 别名 | 说明 |
|:---|:---|:---|
| `pt set` | | 修改 PostgreSQL 参数或 Patroni 标量配置 |
| `pt status` | `st` | 本机 systemd 状态、Patroni 进程与集群成员 |
| `pt service` | `svc` | 管理本机 `patroni` systemd 服务 |
| `pt start` / `pt stop` | `up` / `dn` | `pt svc start` / `pt svc stop` 的快捷方式 |
| `pt log` | `l` | 查看、跟踪或搜索本机 Patroni 日志 |
{.full-width}

`pig pt restart CLUSTER` 通过 Patroni 重启 PostgreSQL；`pig pt svc restart` 重启的是本机 Patroni 守护进程本身。

## PIG 参数 {#pig-options}

PIG 参数必须写在原生命令之前。原生命令名一出现，后面的所有参数都交给 patronictl。

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--config-file` | `-c` | Patroni 或 patronictl 配置文件 |
| `--dbsu` | | 执行 patronictl 的操作系统用户（默认取 `$PIG_DBSU`，否则 `postgres`）；没有 `-U` 简写 |
| `--dcs-url` | `-d` | 覆盖 DCS 地址（别名 `--dcs`） |
| `--insecure` | `-k` | 允许不校验证书的 TLS 连接 |
{.full-width}

`-c` 的含义取决于它的位置：

```bash
pig pt -c /path/patroni.yml list pg-meta  # 在命令之前：PIG 的配置文件参数
pig pt query -c 'select 1'                # 在命令之后：patronictl query 的 SQL 参数
```

## 配置文件查找顺序 {#config-file-resolution}

PIG 依次检查下列来源，取第一个适用项。命令行或环境变量给出的相对路径会在切换操作系统用户之前转为绝对路径。

1. `-c FILE` 或 `--config-file FILE`。
2. 非空的环境变量 `PATRONICTL_CONFIG_FILE`。
3. 数据库操作系统用户可读的 `/etc/patroni/patroni.yml`。
4. 该用户可读的 `/infra/conf/patronictl.yml`。
5. 最后将默认路径 `/etc/patroni/patroni.yml` 交给 patronictl。

命令行或环境变量指定的文件即使不存在，PIG 也会沿用该路径。尚未配置集群时，仍可查看原生帮助或管理本机 systemd 服务。

## 命令分发与输出 {#command-dispatch-and-output}

`set`、`status`（`st`）、`service`（`svc`）、`start`（`up`）、`stop`（`dn`）、`log`（`l`）由 PIG 处理。其他命令名连同后面的所有参数都交给 patronictl。若与本地命令重名，可用 `pig pt -- COMMAND ...` 把它交给原生程序。

| 调用方式 | 由谁处理，有什么结果 |
|:---|:---|
| `pig pt` 或 `pig pt --help` | PIG 打印自己的帮助。 |
| `pig pt list --help` 或 `pig pt -- --help` | patronictl 打印子命令或根帮助。PIG 不附加配置选项。 |
| `pig -o json pt list pg-meta` | PIG 拒绝此次结构化输出，退出码为 2，尚未启动 patronictl。PIG 的 `-o yaml` 同理。 |
| `pig pt list pg-meta -o json` | patronictl 原样收到 `-o json`，由它判断是否接受。 |
| `pig pt list pg-meta --format json` | patronictl 输出原生的成员数组。 |
{.full-width}

已安装 `jq` 时，可从数组提取成员名。如果集群里有 `pg-meta-1` 和 `pg-meta-2` 两个成员，下面这行会打印 `pg-meta-1, pg-meta-2`。

```bash
pig pt list pg-meta --format json | jq -r 'map(.Member) | join(", ")'
```

交互提示、编辑器、持续刷新的输出、诊断和退出码均由 patronictl 提供。重启和主从切换也由它确认。用 `pig pt COMMAND --help` 查看本机版本支持的选项。

## pt set {#pt-set}

本地命令 `set` 针对配置文件指向的集群，把键值对按输入顺序合并为一次 `edit-config` 调用。

```bash
pig pt set ttl=60 max_connections=200 --plan  # 预览 --set ttl=60 --pg max_connections=200
pig pt set ttl=60 max_connections=200         # 查看一次原生差异并确认
```

PIG 用 `--set` 修改下列 Patroni 参数。`loop_wait`、`ttl`、`retry_timeout`、`primary_race_backoff`、`maximum_lag_on_failover`、`maximum_lag_on_syncnode`、`max_timelines_history`、`primary_start_timeout`、`primary_stop_timeout`、`synchronous_mode`、`synchronous_mode_strict`、`synchronous_node_count`、`failsafe_mode`、`check_timeline`、`member_slots_ttl`。进出维护模式请用原生的 `pause` 和 `resume`。

对于以 `postgresql.`、`standby_cluster.`、`slots.`、`ignore_slots.` 开头的键，请用 `pig pt edit-config`。其余键（含带点的扩展参数）都转为 `--pg`。值由 patronictl 按 YAML 解析。`KEY=null` 和 `KEY=` 都会删除该设置。

`--plan` 会显示配置文件路径和输入的值，不会调用 patronictl。计划里若含有敏感值，请妥善保管。执行时请沿用原命令中的目标选项。`--yes`（`-y`）会附加 `--force`。使用 PIG 的 JSON 或 YAML 输出时，执行 `set` 必须加 `--yes`。若参数需要重启，先用 `pig pt list CLUSTER` 核对成员，再执行 `pig pt restart CLUSTER --pending`。

## 服务管理 {#service-management}

`pt service`（别名 `pt svc`）管理本机的 `patroni` systemd 服务：

| 命令 | 别名 | 说明 |
|:---|:---|:---|
| `pt service start` | `pt svc up` | 启动 Patroni |
| `pt service stop` | `pt svc dn` | 停止 Patroni |
| `pt service restart` | `pt svc rs` | 重启 Patroni |
| `pt service reload` | `pt svc rl` | 重载 Patroni |
| `pt service status` | `pt svc st` | 查看服务状态 |
{.full-width}

`pt start` 与 `pt stop` 是前两个命令的快捷方式。

> [!WARNING]
> 视 Patroni 配置而定，停止 Patroni 可能连带停止本机的 PostgreSQL。如果这台是主库，
> 先想清楚集群会如何反应再停。

根级 `pt start`（`up`）和 `pt stop`（`dn`）是隐藏的快捷命令。可通过帮助查看的完整写法是 `pig pt service start` 和 `pig pt service stop`。

### pt status {#pt-status}

显示 systemd 服务状态、Patroni 进程，以及 patronictl 给出的集群成员。

```bash
pig pt status
pig pt st -o json                # 结构化输出
```

### pt log {#pt-log}

查看本机 Patroni 日志。日志目录取选定配置文件中的 `log.dir`，否则为 `/pg/log/patroni`；
`--log-dir` 可以覆盖两者。

```bash
pig pt log                     # 最近 50 行
pig pt log -f                  # 持续跟踪
pig pt log -n 100              # 最近 100 行
pig pt log show -o json        # JSONL 快照
pig pt log tail -n 100         # 先显示最近 100 行再持续跟踪
pig pt log grep ERROR          # 搜索日志
```

| 子命令 | 别名 | 说明 |
|:---|:---|:---|
| `show` | `cat, c, s` | 打印最近的日志 |
| `tail` | `t, f, follow` | 持续跟踪日志 |
| `grep` | `g, search` | 搜索日志 |
{.full-width}

| 参数 | 简写 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `--follow` | `-f` | false | 持续跟踪 |
| `--lines` | `-n` | 50 | `show` 与 `tail` 的行数；`grep` 默认搜索整个文件，指定 `-n` 时只搜最后 N 行 |
| `--log-dir` | | 自动 | 日志目录 |
{.full-width}

`pt log` 与 `pt log show` 支持 `-o json`，输出 JSON Lines；持续跟踪和 `grep` 只输出文本。

## 运行要求与权限 {#requirements-and-privileges}

调用者的 `PATH` 中须有 `patronictl`。集群命令和日志读取以数据库操作系统用户身份执行。当前用户若已是该用户，就直接运行。root 通过 `su` 切换，其他用户需有相应的 `sudo` 权限。改变 systemd 单元状态需要 root 或 sudo 权限，查看状态可用普通用户。

普通用户切换数据库用户时，PIG 使用 `sudo -H -u USER --`，原生命令的每个参数单独传递。

## 设计记录 {#design-record}

[让 Patronictl 自己说话](/zh/design/patronictl-passthrough/)记录了 PIG 为什么不再镜像上游命令树，
以及本地还保留哪些职责。

## 从 v1.5.x 迁移 {#migrating-from-v15x}

v1.6.0 起，PIG 自己的 Patroni 子命令改为原生 patronictl 语法。为 v1.5.x 写的脚本按下表调整：

| v1.5.x 用法 | v1.6.0 及以后 |
|:---|:---|
| `pig pt failover <candidate>` | `pig pt failover CLUSTER --candidate MEMBER`（位置参数现在是集群名） |
| `pig pt restart [member]`（自动推断集群） | `pig pt restart CLUSTER [MEMBER]`（必须写集群名） |
| `pig pt list -o json` | `pig pt list --format json`（原生 JSON，结构不同） |
| `pig pt config show` | `pig pt show-config` |
| `pig pt config edit` | `pig pt edit-config` |
| `pig pt config set K=V` / `pg K=V` | `pig pt set K=V` |
| `pig pt restart -y`（PIG 的确认） | 由 patronictl 原生确认；`pt set -y` 仍然可用 |
| `pig pt list -W` / `-w 5` | `pig pt list --watch`（patronictl 语义） |
| 别名 `ls/rs/rl/ri/so/fo/p/r/c` | 已移除，请写完整的原生命令名 |
| `--dbsu` / `-U` | 只保留 `--dbsu` |
{.full-width .wide .expand}

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期中文命令参考](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/pt.zh.md)

按本版命令和运行结果校订。
