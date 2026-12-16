---
title: "官网与 CLI 统一按目录条目计数"
linkTitle: "目录条目计数"
date: 2026-10-16
lastmod: 2026-12-16
description: "官网、扩展列表、可用性摘要和目录刷新结果统一统计全部目录记录。"
tags: [catalog, ext, cli]
weight: 96
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-10-16<br>
> **状态：** Released（已发布），随 [pig v1.10.0](/zh/release/pig-1.10.0/) 交付。<br>
> **2026-12-15 修订** 按需加载初始目录。已随 [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1) 发布。<br>
> **当前参考：** [`pig ext` 目录计数](/zh/ext/#catalog-count)<br>
> **范围：** 目录总数与默认列表成员；包安装和 SQL 启用方式仍由各条目定义。

## 决策 {#decision}

统一用目录记录数表示扩展总数，包括已打包的 SQL 工具与保留的生命周期记录。
CLI 根据实际加载或下载的目录计算总数。

## 背景 {#context}

目录同时服务于软件包发现和 PostgreSQL 扩展发现。已打包的 SQL 工具即使没有控制文件，
不支持 `CREATE EXTENSION`，也仍然有用。将它从默认列表和总数中排除，会让 CLI 与
官网、目录文件的统计不一致，即使按名称搜索仍能找到它。

## 考虑过的方案 {#alternatives}

- **只统计被分类为 PostgreSQL 扩展的记录。** 不采用，因为同一目录会在 CLI 与官网产生不同总数。
- **为每种条目类型新增独立的公开计数。** 当前列表契约不需要这些额外字段。
- **在 CLI 中写死对外公布的总数。** 不采用，因为下载的目录可能与内嵌目录不同。

## 契约 {#contract}

- 无筛选的默认列表包含全部目录记录，包括 SQL 工具和已移除记录。
- 文本行数与 JSON/YAML 的 `data.count` 等于实际返回的记录数。
- 搜索统计匹配条目；`--pkg` 继续统计主导包记录。
- 全局可用性文本摘要使用完整目录总数。
- 目录刷新结果的 `data.extension_count` 和消息使用实际下载的记录数。
- 官网总数跟随内嵌目录；更新后的下载目录可以有不同总数。
- 计入总数不会改变条目的 DDL 要求、生命周期状态或平台可用性。

[此前的初始化逻辑](https://github.com/pgsty/pig/blob/139d40c8c45c65b8fddf3d8aa94296c28bfabb4e/cli/ext/catalog.go#L21-L40) 在导入包时解析内嵌 CSV，连本地清单查询也要承担这份开销。扩展命令读完配置后还可能再次加载目录。

将初始内嵌目录推迟到首次读取，并发读取者共享一份完整结果。显式重新加载时，仍依据配置路径和既有回退规则独立选择目录。显式不可用的状态应当保留，避免加载失败后重新启用旧数据。条目、别名和计数口径保持不变。

## 影响 {#impact}

SQL 工具同时出现在默认列表和按名称搜索的结果中。输出字段的名称和类型保持稳定。
调用方应将扩展总数理解为目录覆盖范围；它不表示某个数据库已启用的扩展数，
也不表示某台主机可以安装的扩展数。

## 验证 {#verification}

在新进程中验证尚未解析内嵌数据时即可选用配置指定的目录。覆盖并发首次读取、再次加载和目录不可用三种情况。对照变更前后的扩展列表、安装计划和清单命令输出。

v1.10.0 已提交修订的固定源码与回归测试证据包括：
[目录条目计数与可用性](https://github.com/pgsty/pig/commit/863a271a924a1634630247643d9d96200a98572d)。该修订已随 [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0) 发布。

此前的分类规则保留在
[v1.9.0 目录源码](https://github.com/pgsty/pig/blob/9eb5488847ea34827a74c9f8bb7b2dd3778f5190/cli/ext/catalog.go)
中。验收检查将解析得到的记录数与默认列表、可用性摘要、目录刷新结果逐一比较，
覆盖已打包的 SQL 工具和已移除记录，并确认搜索和包计数仍对应各自返回的行。

## 状态 {#status}

此决策于 2026-10-16 接受，随 [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0) 发布（内嵌 603 条记录）；[v1.10.4](/zh/release/pig-1.10.4/) 内嵌 626 条记录；[v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0) 移除已退役的 `documentdb_distributed` 条目后内嵌 625 条记录。[v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 新增 7 条，合计 632 条。
计数契约见 [当前参考](/zh/ext/#catalog-count)，版本边界见 [发布注记](/zh/release/)。
