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
| `--dcs-url` | `-d` | 覆盖 DCS 地址（别名 `--dcs`），显式传空值会报错 |
| `--insecure` | `-k` | 允许不校验证书的 TLS 连接 |
{.full-width}

`-c` 的含义取决于它的位置：

```bash
pig pt -c /path/patroni.yml list pg-meta  # 在命令之前：PIG 的配置文件参数
pig pt query -c 'select 1'                # 在命令之后：patronictl query 的 SQL 参数
```

## 配置文件查找顺序 {#config-file-resolution}

PIG 按以下顺序选定配置文件，交给 patronictl：

1. 命令之前给出的 `-c` / `--config-file`；
1. 非空的环境变量 `PATRONICTL_CONFIG_FILE`；
1. `/etc/patroni/patroni.yml`，前提是数据库用户可读；
1. `/infra/conf/patronictl.yml`，前提是数据库用户可读；
1. 以上都不满足时用 `/etc/patroni/patroni.yml`，由 patronictl 报告文件不存在。

`-c` 或环境变量给出相对路径时，PIG 在切换用户前按调用者的当前目录解析。即使文件不存在，也不会回退到其他候选。服务管理命令和原生帮助不需要配置文件。

每次调用独立选择配置。
`pig context -m patroni` 使用自己的默认选项采集状态。为 `pig pt` 指定的 DCS 地址和 TLS 选项仅用于该条命令。

## 命令分发与输出 {#command-dispatch-and-output}

`set`、`status`、`service`、`start`、`stop`、`log` 由 PIG 自己处理，其余命令一律转发。
如果某个 patronictl 命令与本地命令重名，在它前面加 `--`：`pig pt -- COMMAND ...`。

转发的命令保留 patronictl 的交互提示、编辑器会话、流式输出和退出码。要 JSON 请用 patronictl
自己的 `--format json`。在原生命令前指定 PIG 的 `-o json`、`-o json-pretty` 或 `-o yaml` 时，PIG 在读取配置和启动 patronictl 前以 2 退出。
本地的 `set`、`status`、`service` 支持 PIG 的[结构化输出](/zh/cmd/#automation)，
日志的输出格式见 [pt log](#pt-log)。

## pt set {#pt-set}

`pt set` 修改配置文件所指集群的动态配置，省去手写 patronictl 的 `--set` 与 `--pg` 路径：

```bash
pig pt set KEY=VALUE [KEY=VALUE ...] [--plan] [--yes]
```

PIG 把每个键归入三类之一：

- 下列 Patroni 标量配置转换为原生 `--set`：`loop_wait`、`ttl`、`retry_timeout`、`primary_race_backoff`、
  `maximum_lag_on_failover`、`maximum_lag_on_syncnode`、`max_timelines_history`、`primary_start_timeout`、
  `primary_stop_timeout`、`synchronous_mode`、`synchronous_mode_strict`、`synchronous_node_count`、
  `failsafe_mode`、`check_timeline`、`member_slots_ttl`。`pause` 不在其中，请用原生的 `pause` 与 `resume`。
- 以 `postgresql.`、`standby_cluster.`、`slots.`、`ignore_slots.` 开头的键会被拒绝，
  这些结构请用 `pig pt edit-config` 修改。
- 其余的键都视为 PostgreSQL 参数，转换为原生 `--pg`，包括 `timescaledb.telemetry_level` 这类带点的自定义参数。

所有键值对合并成一次 `edit-config` 调用，只需看一次差异、确认一次：

```bash
pig pt set ttl=60 max_connections=200 synchronous_mode=on
# 实际执行：patronictl -c <配置文件> edit-config \
#   --set ttl=60 --pg max_connections=200 --set synchronous_mode=on
```

- 以 `-` 开头的键会被拒绝。
- 值按 YAML 解析。`KEY=null` 和 `KEY=` 都会删除该键。
- 不加 `--yes` 时，由 patronictl 展示差异并请求确认；`--yes` 会传入原生的 `--force`。
  使用 JSON 或 YAML 输出时必须加 `--yes`，见[计划与确认](/zh/cmd/#plan-and-confirm)。
- `--plan` 预览选中的配置文件和有序的原生命令参数，不修改集群或 `~/.pig/config.yml`。计划会显示删除参数的操作，以及 `ttl=60`、`shared_buffers=4GB` 等可识别的标量设置。连接串、自定义 GUC 等其他值显示为 `<redacted>`。要应用含遮蔽值的改动，请在原命令上加 `--yes` 重新执行。
- 计划中的后续命令和执行后的提示都会带上选定配置的绝对路径和实际使用的 `--dbsu`，包括从环境变量取得的值。安全的 `--dcs-url` 和 `--insecure` 也会保留。PIG 会遮蔽 DCS 地址中的凭据、查询串和片段，对有歧义的端点整体遮蔽。当目标被遮蔽时，每一步后续操作都应使用原来的目标选项。如果只有设置值被遮蔽，仍可复制集群核验命令。
- PostgreSQL 参数需要重启时，先用 `pig pt list` 确认哪些成员处于待重启状态，再对同一目标执行 `pig pt restart CLUSTER --pending`。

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

`pt log` 与 `pt log show` 支持 `-o json`，输出 JSON Lines。持续跟踪和 `grep` 只支持文本。PIG 在查找 Patroni 配置文件前检查日志格式和行数。指定的 `-n` 必须大于零。

## 运行要求与权限 {#requirements-and-privileges}

PIG 以数据库用户身份执行 patronictl 并读取日志，规则见[以数据库用户执行](/zh/cmd/#run-as-dbsu)。
服务管理命令需要 systemd 与 root 权限。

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
