---
title: "pig patroni"
description: "查看 Patroni 集群，重启成员，修改动态配置，管理本机 Patroni 服务。"
weight: 170
icon: fas fa-infinity
categories: [参考]
tags: [patroni]
---

在 Patroni 管理的集群上，用 `pig patroni`（别名 `pig pt`）查看成员、重启实例或切换主库。PIG 解析各子命令，再调用对应的 patronictl 或 systemctl 操作。命令表以外的原生操作可直接运行 `patronictl`。直接控制独立的 PostgreSQL 实例，请用 [pig pg](/zh/pg/)。

## 常用操作 {#quick-start}

在已配置 Patroni 的节点上执行，把 `pg-meta` 换成你的集群名。

```bash
pig pt list pg-meta         # 查看成员、角色、时间线与复制延迟
pig pt config show          # 查看 DCS 里当前生效的动态配置
pig pt status               # 查看本机服务、进程和集群成员
```

## 集群命令 {#command-overview}

| 命令 | 别名 | 结果 |
|:---|:---|:---|
| `pig pt list [CLUSTER]` | `ls` | 列出成员。省略集群名时使用配置文件指向的集群。 |
| `pig pt restart [MEMBER]` | `rs` | 重启一个成员或整个集群的 PostgreSQL。 |
| `pig pt reload` | `rl` | 让集群成员重载 PostgreSQL 配置。 |
| `pig pt reinit MEMBER` | `ri` | 重建指定从库。加 `--wait`（`-w`）等待重建完成。 |
| `pig pt switchover` | `so` | 在计划内维护时切换主库。 |
| `pig pt failover MEMBER` | `fo` | 主库故障后，提升指定的候选成员。 |
| `pig pt pause` / `pig pt resume` | `p` / `r` | 暂停或恢复自动故障切换。加 `--wait`（`-w`）等待各成员确认。 |
| `pig pt config [ACTION]` | `c` | 查看或编辑动态配置，默认执行 `show`。 |
{.full-width}

> [!WARNING]
> 重建从库会替换该成员的数据。手动故障切换可能丢失尚未复制到候选成员的事务。动手前先用 `pig pt list CLUSTER` 核对集群、成员角色和候选成员的复制延迟。

## PIG 参数 {#pig-options}

`--dbsu USER`（`-U USER`）选择数据库操作系统用户，默认取 `$PIG_DBSU`，再回退到 `postgres`。其他短参数按子命令解析。例如，`list -w 5` 将刷新间隔设为 5 秒，`reinit`、`pause`、`resume` 的 `-w` 则表示等待操作完成。

## 选择配置文件 {#config-file-resolution}

PIG 调用 patronictl 时固定传入 `-c /etc/patroni/patroni.yml`。请在该文件的 `scope` 中填写集群名。`restart`、`reload`、`reinit`、`switchover` 和 `failover` 都由 PIG 从这里取集群名并补进参数。切换命令里的 `-c` 用来指定候选成员。

## 命令分发与输出 {#command-dispatch-and-output}

`pig pt` 和 `pig pt list --help` 都显示 PIG 帮助。未注册的命令名也可能只打印帮助并以 0 退出。例如 `pig pt show-config pg-meta` 显示的是这一组命令的用法。查看配置请用 `pig pt config show`。若要执行原生查询，可用数据库操作系统用户直接运行 `patronictl -c /etc/patroni/patroni.yml query -c 'select 1'`。

### 查看成员 {#pt-list}

文本模式下，PIG 调用 `patronictl list` 时会附加 `-e -t`。`-W`（`--watch`）或正数间隔 `-w SECONDS`（`--interval`）用于请求持续刷新，PIG 会将短参数传给本机客户端。要获取 PIG 的 JSON 或 YAML 结果，请取一次快照。PIG 会向 patronictl 请求 `-f json`，把成员放在 `data.members` 里，字段名用小写。

已安装 `jq` 时，可从结果提取成员名。如果集群里有 `pg-meta-1` 和 `pg-meta-2` 两个成员，下面这行会打印 `pg-meta-1, pg-meta-2`。

```bash
pig pt list pg-meta -o json | jq -r '[.data.members[].member] | join(", ")'
```

### 重启 PostgreSQL {#pt-restart}

`pig pt restart MEMBER` 会直接重启指定成员。`--pending`（`-p`）会直接重启有待重启变更的成员。未指定成员、也未加 `--pending` 时，即使通过 `--role`（`-r`，可选 `leader`、`replica`、`any`）筛选了角色，仍需 PIG 确认。可先用 `--plan` 预览。需要确认的操作可加 `--yes`（`-y`）跳过交互。使用 JSON 或 YAML 输出时必须显式给出该选项。

```bash
pig pt restart pg-meta-2 --plan  # 预览重启该成员
```

### 重建从库 {#pt-reinit}

用 `pig pt reinit pg-meta-2 --plan` 可预览重建该从库。实际重建前必须经 PIG 确认。

### 切换主库 {#pt-switchover}

计划内切换可用 `--leader`（`-l`）指定现任主库，`--candidate`（`-c`）选定接任成员，`--scheduled`（`-s`）设定切换时间。省略候选成员时，由 Patroni 选择符合条件的从库。

```bash
pig pt switchover -c pg-meta-2 --plan  # 预览计划内切换
```

执行计划内切换或手动故障切换前，PIG 会读取成员列表并检查集群是否暂停。若已暂停，先用 `pig pt resume` 恢复，再重试。检查通过后由 PIG 请求确认。加 `--yes` 可跳过提示，使用 JSON 或 YAML 输出执行切换时必须加此选项。

### 提升故障切换候选成员 {#pt-failover}

手动故障切换必须指定候选成员，可写成唯一的位置参数，或写成 `--candidate MEMBER`。用 `pig pt failover pg-meta-2 --plan` 可预览提升操作。这里的 `pg-meta-2` 是将要提升的成员名。

## 修改动态配置 {#pt-config}

`pig pt config show` 读取 DCS 中的当前配置。`pig pt config edit` 打开原生编辑器，需要文本模式。改 Patroni 参数用 `config set`，改 PostgreSQL 参数用 `config pg`。每次调用可传入一组同类的 `KEY=VALUE`。

```bash
pig pt config set ttl=60 --plan              # 预览修改 Patroni 参数
pig pt config pg max_connections=200 --plan  # 预览修改 PostgreSQL 参数
```

去掉 `--plan` 会立即应用修改。PIG 调用 `edit-config --force`，每个 Patroni 参数前加 `-s`，每个 PostgreSQL 参数前加 `-p`。计划会显示输入的值。若参数需要重启，先用 `pig pt list` 检查成员，再执行 `pig pt restart --pending`。

## 本机服务 {#service-management}

`pig pt svc`（`service`）管理本机的 `patroni` systemd 单元。可用操作有 `start`（`up`）、`stop`（`dn`）、`restart`（`rs`）、`reload`（`rl`）和 `status`（`st`）。`pig pt start` 和 `pig pt stop` 是快捷方式。`pig pt svc restart` 重启 Patroni 守护进程。停止守护进程也可能连带停止本机 PostgreSQL，具体取决于配置。

根级 `pt start`（`up`）和 `pt stop`（`dn`）是隐藏的快捷命令。可通过帮助查看的完整写法是 `pig pt service start` 和 `pig pt service stop`。

### 状态 {#pt-status}

`pig pt svc st` 单独显示服务单元状态。`pig pt st -o json` 返回 PIG 的集群摘要，包括主库、成员数和本机服务状态。集群名取自配置文件的 `scope` 字段。

### 日志 {#pt-log}

PIG 读取 `patroni.log`，目录依次取 `--log-dir`、`/etc/patroni/patroni.yml` 中的 `log.dir`、`/pg/log/patroni`。快照默认显示最近 50 行。`show`（`cat`、`c`、`s`）支持 JSON Lines。`tail`（`t`、`f`、`follow`）与 `grep`（`g`、`search`）输出文本。`grep` 默认搜索整个文件，可用 `-n` 限制为末尾若干行。

```bash
pig pt log show -n 1 -o json  # 输出一条记录，字段为 component 和 message
pig pt log -f                 # 持续跟踪本机日志
pig pt log grep ERROR         # 打印匹配行
```

## 运行要求与权限 {#requirements-and-privileges}

调用者的 `PATH` 中须有 `patronictl`。集群命令和日志读取以数据库操作系统用户身份执行。当前用户若已是该用户，就直接运行。root 通过 `su` 切换，其他用户需有相应的 `sudo` 权限。改变 systemd 单元状态需要 root 或 sudo 权限，查看状态可用普通用户。

普通账号通过 `sudo -inu USER --` 切换用户，会启动登录 shell。原生命令含空格、引号或 shell 特殊字符时，请先登录数据库操作系统用户，再运行命令，以保留参数边界。

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/33bf2befce88a042a4b0e34e56e9e71163c07c78/content/docs/pig/pt.md)

按本版命令和运行结果校订。
