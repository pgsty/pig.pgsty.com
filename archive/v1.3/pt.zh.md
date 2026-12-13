---
title: "pig patroni"
description: "查看集群成员、修改 Patroni 参数并管理本机 Patroni 服务。"
weight: 170
icon: fas fa-infinity
categories: [参考]
tags: [patroni]
---

在 Patroni 管理的节点上，用 `pig patroni`（别名 `pig pt`）操作集群及本机服务。PIG 自行解析各个操作，组装参数再调用原生工具。命令表之外的功能请直接运行 `patronictl`。管理独立 PostgreSQL 实例请用 [pig pg](/zh/pg/)。

## 常用操作 {#quick-start}

```bash
pig pt list  # 查看成员、角色和延迟
pig pt config show  # 读取集群动态配置
pig pt status  # 检查本机服务、进程和集群成员
```

## PIG 参数 {#pig-options}

PIG 调用 patronictl 时固定传入 `-c /etc/patroni/patroni.yml`。`-U 用户`（`--dbsu`）指定数据库操作系统用户，默认先取 `$PIG_DBSU`，再取 `postgres`。如需其他配置文件，请直接调用 patronictl。PIG 切换命令的 `-c` 用来选择候选成员。

## 配置文件查找顺序 {#config-file-resolution}

本版封装器会传入固定配置路径，但不会在成员名前补上集群名。若原生命令需要 `集群 成员`，请直接向 patronictl 给出两个名字。尤其是 `pt restart` 或 `pt reinit` 后的单个成员名，可能落在原生解析器的集群参数位置。

## 命令概览 {#command-overview}

| 命令 | 别名 | 用途 |
|:---|:---|:---|
| `list` | `ls` | 查看集群成员 |
| `restart` / `reload` | `reboot`, `rt` / `rl`, `hup` | 重启 PostgreSQL 或重载配置 |
| `reinit` | `ri` | 从主库重建备库 |
| `switchover` / `failover` | `sw` / `fo` | 计划切换或紧急提升 |
| `pause` / `resume` | `p` / `r` | 暂停或恢复自动故障切换 |
| `config` | `cfg`, `c` | 查看、编辑或设置集群参数 |
| `status` / `service` | `st`, `stat` / `svc`, `s` | 检查集群和本机，或管理本机服务 |
| `start` / `stop` | `up` / `dn` | 启动或停止本机 Patroni 进程 |
| `log` | `lg` | 读取 systemd 日志 |
{.full-width}

## 命令分发与输出 {#command-dispatch-and-output}

用 `pig pt list --help` 查看 PIG 的列表选项。`query`、`show-config` 属于原生命令，未注册为本版 PIG 子命令。显示帮助并返回 0 并不能证明已执行集群操作。

### 查看成员 {#pt-list}

```bash
pig pt list  # 查看带时间戳的详细成员列表
pig pt list -W -w 5  # 每五秒刷新
```

封装器发送 `list -e -t`。如要按名查询其他集群，请用 `patronictl -c /etc/patroni/patroni.yml list pg-meta`。

`pig pt list -o json` 取得单次快照，成员列表位于 `data.members`。持续跟踪或指定正数刷新间隔时，请使用文本输出。

### 重启与重载 PostgreSQL {#pt-restart}

```bash
patronictl -c /etc/patroni/patroni.yml restart pg-meta pg-meta-2  # 精确选择一个集群成员
```

```bash
pig pt restart --pending  # 请求重启有待生效参数的成员
pig pt reload  # 通过 patronictl 请求重载数据库配置
```

重启支持用 `--role` 按角色筛选。`-f` 传入原生 `--force` 并跳过交互提示。重启可能中断客户端连接。`pig pt svc restart` 操作的是 Patroni 进程。

### 重建备库 {#pt-reinit}

`pig pt reinit 成员` 选择要重建的备库，`-w` 等待完成，`-f` 跳过提示。重建会覆盖该备库的数据，先核对主库与复制延迟。

```bash
patronictl -c /etc/patroni/patroni.yml reinit pg-meta pg-meta-2 --wait  # 确认后重建指定备库
```

### 切换主库或故障转移 {#pt-switchover}

计划维护用 `switchover`，可指定 `--leader`、`--candidate` 和 `--scheduled`。主库失效时，`failover --candidate 成员` 请求提升候选备库，尚未复制到备库的事务可能丢失。两者都可用 `-f` 请求原生强制执行。

### 指定候选备库 {#pt-failover}

```bash
pig pt switchover --candidate pg-meta-2 --plan  # 查看计划内切换方案
pig pt failover --candidate pg-meta-2 --plan  # 查看故障转移方案
```

这两种切换使用结构化输出执行时都要求 `--force`；预览计划不会更换主库。

### 暂停和恢复自动故障切换 {#pt-pause}

```bash
pig pt pause -w  # 等待成员确认进入维护模式
pig pt resume -w  # 恢复自动切换并等待确认
```

## 修改动态配置 {#pt-config}

```bash
pig pt config show  # 查看当前配置
pig pt config edit  # 交互式编辑
pig pt config set ttl=60  # 设置 Patroni 参数
pig pt config pg max_connections=200  # 设置 PostgreSQL 参数
```

`config set` 构造 `edit-config --force -s 键=值`，`config pg` 则使用 `--force -p 键=值`，两个操作都会直接生效。修改的 PostgreSQL 参数若需要重启，请先检查成员并安排重启。

## 服务管理 {#service-management}

`pig pt svc` 操作本机 `patroni` systemd 服务，`start`、`stop`、`restart`、`reload`、`status` 分别对应 systemctl 的同名动作。`pig pt start` 和 `pig pt stop` 也是公开命令。停止服务可能连带关闭本节点的 PostgreSQL。

```bash
pig pt svc status  # 查看本机 unit 状态
pig pt svc reload  # 重载本机 Patroni 进程
```

### pt status {#pt-status}

`pig pt status` 汇总服务状态、Patroni 进程和集群成员。只看服务时用 `pig pt svc status`。

### pt log {#pt-log}

```bash
pig pt log -n 20  # 查看最近 20 条 journal 日志，默认 50 条
pig pt log -f  # 持续跟踪 journalctl -u patroni
```

脚本里请写 `log` 或 `lg`。`list` 和 `log` 都注册了别名 `l`，`pig pt l` 实际选择成员列表。读取日志需要本机服务 journal 的读取权限。

## 运行要求与权限 {#requirements-and-privileges}

调用方的 PATH 中须有 patronictl。集群操作由选定的数据库操作系统用户执行：当前账号相同则直接运行，root 用 `su`，其他用户用 `sudo`。本版的本机 systemd 操作包括查询 unit 状态，都使用 root 或 sudo。

---

[PIG v1.3.4](https://github.com/pgsty/pig/tree/23b7969613b6b0f7a65a93caa2c8a4b56835a3b4) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/4d60f90b2bce1a113ce720b19499d36d0922e5a7/content/docs/pig/pt.md)

按本版命令和运行结果校订。
