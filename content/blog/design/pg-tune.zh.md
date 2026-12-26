---
title: "七成正确的调优器：界定 pig pg tune 的边界"
linkTitle: "七成正确的调优器"
date: 2026-03-21
lastmod: 2026-12-26
description: "pig pg tune 如何根据硬件与工作负载计算 PostgreSQL 初始参数。"
tags: [postgres]
weight: 20
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-03-21<br>
> **状态：** 参数生成于 2026-03-23 实现，随 [pig v1.3.2](/zh/release/pig-1.3.2/) 发布。2026-12-19 的硬件探测修订随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。<br>
> **回退大版本** 已于 2026-12-26 随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。<br>
> **当前参考：** [`pig pg tune`](/zh/pg/#pg-tune)<br>
> **范围：** 根据硬件、PostgreSQL 版本与工作负载类型生成初始配置。

## 决策 {#decision}

`pig pg tune` 计算 PostgreSQL 核心参数，输出结果供用户审阅。命令探测 CPU、内存与磁盘容量，
接受用户指定的覆盖值，并按选定的工作负载类型计算。文本输出展示生成的参数；JSON 和 YAML 输出
包含输入条件与参数。用户审阅结果后，选择需要的参数，通过现有配置系统应用。

原名“七成正确的调优器”表达的是实用的起点，并非测得的准确率。

## 背景 {#context}

新安装的数据库尚无工作负载数据，也需要一套初始配置。小型开发机与大型数据库服务器无法
共用一份固定配置。根据硬件计算参数，可以提供可复现、便于检查和调整的基线。

## 考虑过的方案 {#alternatives}

- **发布一份固定配置。** 内存与并行参数需要随主机规模变化。
- **构建自适应调优器。** 这需要工作负载数据、实验与反馈循环。
- **自动应用参数。** 用户需要先审阅结果，再通过现有配置流程决定如何部署。
- **计算全部 PostgreSQL 参数。** 复制、安全与可用性设置还取决于硬件探测无法确定的业务要求。

## 契约 {#contract}

- 使用探测到的硬件，或用户明确指定的 CPU、内存与磁盘值。
- Linux 从 `MemTotal` 读取总内存，macOS 从 `hw.memsize` 读取。探测结果为正数时直接采用。
  探测失败时向标准错误输出警告，按最终采用的 CPU 核数，每核估算 2 GiB。
- 通过 `statfs` 读取数据目录所在文件系统的总容量。Linux 优先用 `f_frsize` 换算块数，
  取不到有效值时用 `f_bsize`。macOS 使用 `f_bsize`。只有目录不存在时才逐级查找父目录。
  容量大于零但不足 1 GiB 时，发出警告并按 1 GiB 计算。探测失败或容量为零时，发出警告并按 40 GiB 计算。
- 通过 `oltp`、`olap`、`tiny`、`crit` 选择计算公式。
- 相同的实际输入与 PostgreSQL 版本产生相同参数。
- 结构化结果包含实际采用的工作负载类型、硬件与 PostgreSQL 版本。
- 文本参数按固定顺序输出，标题注明 SSD 假设。
- 校验输入范围，并省略所选 PostgreSQL 版本尚未提供或已经移除的参数（例如 `io_workers` 仅对 PostgreSQL 18 输出，PostgreSQL 19+ 因改用动态 `io_min_workers` / `io_max_workers` 而不再输出）。
- 未显式指定版本且未探测到本地安装时，EL 8 回退到 PG 18，其他受支持平台回退到 PG 19。已探测到的安装保留其实际大版本。
- 保持配置文件与运行中的服务器不变。

## 影响 {#impact}

用户可以将输出用于新安装或初步容量规划。先审阅参数，通过现有配置系统应用，再测量真实
工作负载。后续调整应依据查询并发、检查点行为、存储延迟与复制要求。

## 验证与演进 {#verification}

初始实现为
[`60eecfe`](https://github.com/pgsty/pig/commit/60eecfe045449e72d80986a0357fbe24b9e71f00)。
[v1.3.2](/zh/release/pig-1.3.2/) 首次发布参数生成功能。
[当前实现](https://github.com/pgsty/pig/blob/v1.9.0/cli/postgres/tune_result.go) 返回结果供输出层渲染。
[`tune_test.go`](https://github.com/pgsty/pig/blob/v1.9.0/cli/postgres/tune_test.go)
覆盖工作负载公式、资源边界、覆盖值与版本相关参数。
在 [PostgreSQL 19 生命周期更新](/zh/design/postgresql-19-lifecycle/) 中，`io_workers` 的输出条件已从 `>= 18` 收紧为 `== 18`，当时未发现安装时的回退版本为 `18`。

[原来的内存探测逻辑](https://github.com/pgsty/pig/blob/118ae1b109c20f303a40cf3972a2d5db00d1c172/cli/postgres/tune.go#L230-L278)
只读取 Linux 的 procfs，导致 macOS 上无论多少核，都按 1 GiB 内存调优。
[磁盘探测逻辑](https://github.com/pgsty/pig/blob/118ae1b109c20f303a40cf3972a2d5db00d1c172/cli/postgres/filesystem.go#L33-L97)
看到 macOS 的 `df -k` 多出几列 inode 统计，误以为第二列是文件系统类型，取了第三列的已用空间来计算 WAL 大小，
导致建议值随磁盘占用量变化。

2026-12-19 本地验证了 [`2fef077`](https://github.com/pgsty/pig/commit/2fef077f6132f9f2c6dab1c8251b82e76eae7872)
中的硬件探测改动。在 18 核、128 GiB 的 Mac 上，`pig pg tune -o json` 返回的 `data.hardware.mem_mb`
为 `131072`。在 Linux 上，同一命令的内存读数与 `MemTotal` 一致，切换数据目录后也能识别不同挂载点的容量。
让 `/proc/meminfo` 不再提供内存信息后，`pig pg tune -c 18 -o json` 返回 `36864`，并向标准错误输出警告。
在 Linux FUSE 测试卷上，容量按 4 KiB 计数，建议的 I/O 大小为 1 MiB。
`pig pg tune -D /virtual -v 19 -o json` 正确识别出 20 GiB。若用 I/O 大小换算，容量会被放大到
5120 GiB，`max_wal_size` 也会从 4 GiB 增至 400 GiB。

## 当前状态 {#status}

2026-12-26 在没有本地安装的主机上运行 `pig pg tune -o json`，EL 8 返回的 `data.pg_version` 为 18，EL 9 和 Debian 13 返回 19。amd64 和 arm64 上结果一致。

参数生成功能随 [pig v1.3.2](/zh/release/pig-1.3.2/) 发布。
2026-12-19 的内存与磁盘探测修订已通过 macOS 和 Linux 本地测试，随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。
输入与输出示例见 [`pig pg` 参考文档](/zh/pg/#pg-tune)。
