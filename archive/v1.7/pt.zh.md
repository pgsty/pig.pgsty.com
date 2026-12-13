---
title: "pig patroni"
description: "用 patronictl 操作指定集群，修改动态配置，查看和管理本机 Patroni 服务。"
weight: 170
icon: fas fa-infinity
categories: [参考]
tags: [patroni]
---

在 Patroni 管理的集群上，`pig patroni`（别名 `pig pt`）会选好配置文件和操作系统用户，再运行本机安装的 `patronictl`。改参数、管理本机 Patroni 服务或查日志，也可以用 PIG 提供的本地命令。直接控制独立的 PostgreSQL 实例，请用 [pig pg](/zh/pg/)。

## 常用操作 {#quick-start}

在已配置 Patroni 的节点上执行，把 `pg-meta` 换成你的集群名。

```bash
pig pt list pg-meta         # 查看成员、角色、时间线与复制延迟
pig pt show-config pg-meta  # 查看 DCS 里当前生效的动态配置
pig pt status               # 查看本机服务、进程和集群成员
```

## 集群命令 {#command-overview}

以下命令的参数由本机安装的 `patronictl` 解析。需要同时指定集群与成员时，先写集群。

| 命令 | 结果 |
|:---|:---|
| `pig pt list [CLUSTER]` | 列出成员。加 `--format json` 可输出 JSON。 |
| `pig pt restart CLUSTER [MEMBER]` | 重启所选成员上的 PostgreSQL。`--pending` 只处理有待重启变更的成员。 |
| `pig pt reload CLUSTER` | 让集群成员重载配置。 |
| `pig pt reinit CLUSTER MEMBER` | 重建指定从库。 |
| `pig pt switchover CLUSTER` | 在计划内维护时切换主库。用 `--candidate MEMBER` 指定候选成员。 |
| `pig pt failover CLUSTER --candidate MEMBER` | 主库故障后，提升指定的候选成员。 |
| `pig pt pause CLUSTER` / `pig pt resume CLUSTER` | 暂停或恢复自动故障切换。 |
| `pig pt show-config CLUSTER` / `pig pt edit-config CLUSTER` | 查看或编辑集群动态配置。 |
{.full-width}

> [!WARNING]
> 重建从库会替换该成员的数据。手动故障切换可能丢失尚未复制到候选成员的事务。动手前先用 `pig pt list CLUSTER` 核对集群、成员角色和候选成员的复制延迟。

## PIG 参数 {#pig-options}

PIG 参数写在原生命令名之前。下面两处 `-c` 选取的输入不同。

```bash
pig pt -c /etc/patroni/patroni.yml list pg-meta  # 选择配置文件
pig pt query -c 'select 1'                       # 把 SQL 交给 patronictl query
```

| 参数 | 用途 |
|:---|:---|
| `-c`、`--config-file FILE` | 选择 Patroni 或 patronictl 配置文件。 |
| `--dbsu USER` | 以此操作系统用户运行 patronictl。默认取 `$PIG_DBSU`，再回退到 `postgres`。 |
| `-d`、`--dcs-url URL`、`--dcs URL` | 指定 DCS 地址。 |
| `-k`、`--insecure` | 允许 TLS 连接跳过证书校验。 |
{.full-width}

## 选择配置文件 {#config-file-resolution}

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

## 修改动态配置 {#pt-set}

本地命令 `set` 针对配置文件指向的集群，把键值对按输入顺序合并为一次 `edit-config` 调用。

```bash
pig pt set ttl=60 max_connections=200 --plan  # 预览 --set ttl=60 --pg max_connections=200
pig pt set ttl=60 max_connections=200         # 查看一次原生差异并确认
```

PIG 用 `--set` 修改下列 Patroni 参数。`loop_wait`、`ttl`、`retry_timeout`、`primary_race_backoff`、`maximum_lag_on_failover`、`maximum_lag_on_syncnode`、`max_timelines_history`、`primary_start_timeout`、`primary_stop_timeout`、`synchronous_mode`、`synchronous_mode_strict`、`synchronous_node_count`、`failsafe_mode`、`check_timeline`、`member_slots_ttl`。进出维护模式请用原生的 `pause` 和 `resume`。

对于以 `postgresql.`、`standby_cluster.`、`slots.`、`ignore_slots.` 开头的键，请用 `pig pt edit-config`。其余键（含带点的扩展参数）都转为 `--pg`。值由 patronictl 按 YAML 解析。`KEY=null` 和 `KEY=` 都会删除该设置。

`--plan` 会显示配置文件路径和输入的值，不会调用 patronictl。计划里若含有敏感值，请妥善保管。执行时请沿用原命令中的目标选项。`--yes`（`-y`）会附加 `--force`。使用 PIG 的 JSON 或 YAML 输出时，执行 `set` 必须加 `--yes`。若参数需要重启，先用 `pig pt list CLUSTER` 核对成员，再执行 `pig pt restart CLUSTER --pending`。

## 本机服务 {#service-management}

`pig pt svc`（`service`）管理本机的 `patroni` systemd 单元。可用操作有 `start`（`up`）、`stop`（`dn`）、`restart`（`rs`）、`reload`（`rl`）和 `status`（`st`）。`pig pt start` 和 `pig pt stop` 是快捷方式。`pig pt svc restart` 重启 Patroni 守护进程。停止守护进程也可能连带停止本机 PostgreSQL，具体取决于配置。

根级 `pt start`（`up`）和 `pt stop`（`dn`）是隐藏的快捷命令。可通过帮助查看的完整写法是 `pig pt service start` 和 `pig pt service stop`。

### 状态 {#pt-status}

`pig pt svc st` 单独显示服务单元状态。`pig pt st -o json` 返回 PIG 的集群摘要，包括主库、成员数和本机服务状态。若配置文件缺少 `scope`，PIG 可从成员列表中取集群名。

### 日志 {#pt-log}

PIG 读取 `patroni.log`，目录依次取 `--log-dir`、所选配置的 `log.dir`、`/pg/log/patroni`。快照默认显示最近 50 行。`show`（`cat`、`c`、`s`）支持 JSON Lines。`tail`（`t`、`f`、`follow`）与 `grep`（`g`、`search`）输出文本。`grep` 默认搜索整个文件，可用 `-n` 限制为末尾若干行。

```bash
pig pt log show -n 1 -o json  # 输出一条记录，字段为 component 和 message
pig pt log -f                 # 持续跟踪本机日志
pig pt log grep ERROR         # 打印匹配行
```

## 运行要求与权限 {#requirements-and-privileges}

调用者的 `PATH` 中须有 `patronictl`。集群命令和日志读取以数据库操作系统用户身份执行。当前用户若已是该用户，就直接运行。root 通过 `su` 切换，其他用户需有相应的 `sudo` 权限。改变 systemd 单元状态需要 root 或 sudo 权限，查看状态可用普通用户。

普通账号通过 `sudo -inu USER --` 切换用户，会启动登录 shell。原生命令含空格、引号或 shell 特殊字符时，请先登录数据库操作系统用户，再运行命令，以保留参数边界。

## 设计记录 {#design-record}

2026 年 7 月的设计记录解释了 PIG 将集群操作交给本机客户端的原因。[让 Patronictl 自己说话](https://pig.pgsty.com/zh/design/patronictl-passthrough/)

## 从 v1.5.x 迁移 {#migrating-from-v15x}

| 操作 | v1.5.x | 本版 |
|:---|:---|:---|
| 读取成员 JSON | `pt ls -o json`，PIG 结果对象 | `pt list --format json`，原生成员数组 |
| 重启单个成员 | `pt restart MEMBER` | `pt restart CLUSTER MEMBER` |
| 指定故障切换候选成员 | `pt fo MEMBER` | `pt failover CLUSTER --candidate MEMBER` |
| 查看或编辑配置 | `pt config show` / `pt config edit` | `pt show-config` / `pt edit-config` |
| 修改参数 | `pt config set K=V` 或 `pt config pg K=V` | `pt set K=V` |
| 指定操作系统用户 | `pt -U USER` | `pt --dbsu USER` |
{.full-width}

脚本里请写全原生命令名，持续刷新与确认选项以本机客户端为准。旧版集群命令的 `--plan` 和 `-y` 出现在原生命令名之后时，PIG 会将它们原样传下去。

---

[PIG v1.7.0](https://github.com/pgsty/pig/tree/a545292661fdd94d9e3e51aa0036da47bee8e40b) · [同期中文命令参考](https://github.com/pgsty/pig.pgsty.com/blob/80c7cf815fbb69d51cbdd9ccaf6449ff310166c0/content/pt.zh.md)

按本版命令和运行结果校订。
