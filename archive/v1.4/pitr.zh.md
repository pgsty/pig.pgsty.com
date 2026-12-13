---
title: "pig pitr"
description: "用 pgBackRest 备份把 PostgreSQL 实例回退到指定时间点，服务的停止与启动一并处理"
weight: 185
icon: fas fa-clock-rotate-left
categories: [参考]
tags: [pitr, pgbackrest]
---

`pig pitr` 将本机 PostgreSQL 实例停机，从 pgBackRest 备份还原，并把 WAL 回放到指定目标。PIG 可代为停止本机 Patroni、重启 PostgreSQL。若已自行管理服务，只需还原文件，请用 [pig pb restore](/zh/pb/#pb-restore)。

## 恢复之前 {#before-recovery}

先用 `pig pb info -s pg-meta` 核实备份可用，归档 WAL 覆盖目标。核对 stanza、数据目录、表空间、数据库操作系统用户和应用切换安排。集群内其他成员可能在本机离线时选出新主库。启停服务需要 root 或 sudo 权限，数据库操作系统用户须能访问仓库与数据目录。

> [!WARNING]
> 恢复会覆盖目标实例。请显式指定 `-D`，并确认它与要恢复的 stanza 一致。省略时，流程按 `/pg/data` 检查和启停实例，底层还原则可能从 stanza 或 `$PGDATA` 另取路径。改用其他目录也不会自动跳过本机 Patroni 服务。需要在线上实例旁查看旧数据时，用原语还原到独立存储。

## 快速上手 {#quick-start}

恢复到已有目录时，请按实际需要配置 pgBackRest 的原地还原，例如在 `[global:restore]` 中设置 `delta=y`。将时间和 stanza 换成实际值。下面先让实例保持停止，再把启动输出写到单独的日志。

```bash
pig pb info -s pg-meta  # 核对备份集和归档 WAL
pig pitr -s pg-meta -D /pg/data -t "2025-01-15 09:30:00+08" --plan  # 查看停库、还原和启动计划
pig pitr -s pg-meta -D /pg/data -t "2025-01-15 09:30:00+08" --no-restart  # 恢复文件并保持停库
pig pg start -D /pg/data --log /pg/data/recovery-start.log  # 启动回放并记录启动输出
```

## 参数 {#parameters}

### 恢复目标 {#recovery-target}

| 目标 | 结果 |
|:---|:---|
| `-d, --default` | 归档 WAL 的末尾 |
| `-I, --immediate` | 所选备份最早的一致状态 |
| `-t, --time TIME` | 恢复到指定时间 |
| `-n, --name NAME` | 用 pg_create_restore_point() 创建的命名恢复点 |
| `-l, --lsn LSN` | WAL 位置，例如 `0/7C82CB8` |
| `-x, --xid XID` | 事务 ID |
{.full-width}

只能选一个目标，指定多个会报错。文本模式下不指定目标会显示帮助。单独的 `--set` 不能作为恢复目标。

### 备份集与目标参数 {#backup-and-target-options}

`-b, --set 标签` 选择起始备份。`-X, --exclusive` 用于按时间、LSN 或事务恢复，在目标之前停止。命名、时间或一致点恢复默认在目标处暂停；`-P, --promote` 要求到达目标后自动提升。手工提升前先核对行数据。

### 流程控制 {#flow-control}

执行时先列出步骤，再倒数五秒；倒数期间按 Ctrl+C 取消，无输入则继续。`-y, --yes` 跳过倒数。`-S, --skip-patroni` 跳过本机 Patroni 停服步骤，`-N, --no-restart` 在文件还原后保持 PostgreSQL 停止。

用 `--plan` 或 `--dry-run` 预览。无人值守时，只给 `-o json` 仍会在五秒倒数结束后执行恢复。查看计划必须显式加预览选项。

### 配置 {#configuration}

用 `--config/-c 文件`（默认 `/etc/pgbackrest/pgbackrest.conf`）、`--stanza/-s 名称` 选定备份配置，必要时用 `--repo/-r 编号` 选仓库。`--dbsu/-U 用户` 指定数据库操作系统用户，默认依次取 `$PIG_DBSU`、`postgres`。启停操作的目标数据目录必须已存在并包含 `PG_VERSION`。

## 时间格式 {#time-format}

脚本宜使用带 UTC 偏移的完整时间，例如 `2025-01-15 09:30:00+08`。只给日期时补上零点及当前本地偏移，只给时间时补上今天的日期及当前偏移。不带时区的完整时间直接交给 pgBackRest 处理。预览成功并不代表目标时刻的 WAL 一定齐全。

## 执行流程 {#execution-flow}

1. 检查目标目录中的已初始化实例及本机服务。
2. 除非显式跳过，停止正在运行的本机 Patroni，等待 PostgreSQL 随之停止。
3. 若 PostgreSQL 仍在运行，重试快速停库。本版可自动升级为立即停库，最后发送 SIGKILL。
4. 以数据库操作系统用户运行 `pgbackrest restore`。失败时目录里可能只还原了一部分文件。
5. 除非指定了 `--no-restart`，启动 PostgreSQL 并输出后续步骤。Patroni 保持停止，核对数据、回放状态和角色后再决定何时重新加入集群。

启用日志收集器时，恢复后的数据库可能已能连接，PIG 进程却还在等继承的输出管道关闭。需要命令及时返回时，按上例使用 `--no-restart`，再运行 `pig pg start -D 目录 --log 文件`。重试恢复前先查数据库状态。

## 恢复后操作 {#post-recovery-actions}

连接到已经核实的套接字和端口，执行 `SELECT pg_is_in_recovery()` 并检查目标处的业务数据。例如备份中只有 `base`，之后写入 `keep`、创建恢复点 `cutover`，再写入 `discard`。用 `--name cutover --promote` 恢复后，应查到 `base` 和 `keep`，查不到 `discard`。验证新时间线后再处理本机 Patroni，并做一次新的全量备份。

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [同期中文命令参考](https://github.com/pgsty/pigsty.cc/blob/63e2bd95844854d8e60ba5e065c8cba6458ecfe2/content/docs/pig/pitr.md)

按本版命令和运行结果校订。
