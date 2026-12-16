---
title: "复用 Pigsty 已经拥有的 CMDB"
linkTitle: "既有 CMDB 边界"
date: 2026-07-18
lastmod: 2026-12-16
description: "PIG 如何复用 Pigsty 既有 PostgreSQL CMDB，并撤销重复的版本存储设计。"
tags: [inventory, sty]
weight: 60
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-07-18<br>
> **状态：** 适配器随 [v1.6.0](/zh/release/pig-1.6.0/) 发布，仍为实验功能。事务内的加载核验已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。早期版本存储设计已被取代。<br>
> **2026-12-15 修订** 显式数据库选择与文件写入。已随 [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1) 发布。<br>
> **当前参考：** [`pig inventory cmdb`](/zh/inventory/)<br>
> **范围：** 与 Pigsty 既有 CMDB 交换声明，而不是再设计一个配置数据库。

## 决策 {#decision}

PIG 必须复用 Pigsty 已经提供的 CMDB。它的职责是有边界的适配：校验静态 Inventory，
将声明装载到既有表中，导出既有投影，检查一致性，并安全切换 Ansible 的静态与动态数据源。

PIG 不拥有第二套 schema、迁移历史、快照账本、CAS revision store、三方合并引擎或数据库回滚系统。

## 背景 {#context}

早期设计把 CMDB 支持当成一个全新后端，提出独立 schema、不可变快照、revision token、合并与回滚、
备份 bundle 和数据源切换记录。方案内部逻辑完整，但出发点错误：Pigsty 已经拥有 `pigsty` 与 `pglog`
schema、装载脚本、动态 Inventory 投影和数据源切换行为。

再建一套控制面会复制事实、制造同步问题，并让 PIG 对另一个项目拥有的数据模型负责。

## 考虑过的方案 {#alternatives}

- **把新 revision store 保留为高级模式。** 即使可选，两套权威仍然是两套权威。
- **在新旧 schema 之间双向镜像。** 冲突处理与迁移会成为永久产品责任。
- **只用 Shell 包装既有脚本。** PIG 仍需要有边界的超时、安全连接处理、结构化计划与原子数据源切换。
- **完全删除 CMDB 支持。** 一个小型原生适配器仍能提供有价值的校验与自动化，而不重新定义 schema。

## 契约 {#contract}

- Pigsty 既有 schema 与投影是数据模型权威；
- PIG 通过显式数据库目标、环境配置或 `service=meta` 连接；
- 凭据、DSN、SQL 正文与声明值不得进入计划或诊断；
- `check` 只读；
- `init` 用匹配版本的基线替换 `pigsty` 与 `pglog` schema，并要求确认；操作前先备份现有数据库；
- `load` 需显式确认。PIG v1.12.0 在同一事务内回读声明，核对动态清单的组成员和主机集合，任何一项失败都回滚。
- `dump` 在没有 force 时拒绝意外覆盖；
- `enable` 与 `disable` 只修改能够识别的 Ansible Inventory source 形式，并原子写入；
- 无法识别的可执行 Inventory source 一律拒绝，不擅自重写；
- 整个命令族继续明确标记为实验功能。

显式传入空白数据库选项时，在读取环境变量前拒绝。计划中的后续命令应保留项目目录。使用显式数据库参数时，只提示沿用原目标，不打印连接信息。

CMDB 健康和文件声明一致是两个独立的判断。[`check FILE`](/zh/inventory/#inv-cmdb) 保留既有退出码，在消息和 `equivalent` 中说明差异。`dump` 可以创建或替换文件，因此应标为写操作。替换时与其他清单写入者互斥。如果导出期间目标从无到有，应拒绝覆盖。

## 影响 {#impact}

修订移除了重复的版本存储实现，也减少了维护工作。

保留下来的适配器更小、更容易审计，也与现有 Pigsty 运维方式兼容。
它同时继承既有系统的限制：`init` 需要运维人员自行备份，装载声明属于替换操作，而不是协同版本控制。

## 验证与演进 {#verification}

用独立数据库验证显式空目标不会改变声明。分别测试文件不一致、重复导出无变化和另一个写入者持锁时的强制导出。

纠正后的边界记录在 [`ba6e678`](https://github.com/pgsty/pig/commit/ba6e678)。
废弃实现由 [`e0f73ed`](https://github.com/pgsty/pig/commit/e0f73ed) 删除，
其中包括平行 schema、snapshot、merge、revision 与 rollback 机制。
保留路径的测试覆盖 PostgreSQL 兼容性、连接信息脱敏、事务失败、摘要绑定确认、dump 安全和原子数据源切换。

2026-12-04 在 PostgreSQL 14 和 18 上验证了空清单回滚、声明回读不一致以及动态清单漏掉组或主机的情况。
原有共享主机的组成员关系和变量合并顺序继续由 Pigsty 视图决定。 [PIG 写入校验](https://github.com/pgsty/pig/commit/da9663e19575e4e468fd7d4661b49805fbbd357e) · [Pigsty 视图](https://github.com/pgsty/pigsty/commit/2619f1d0bcce1a0d39572542f1d74c7abf63e89c)

## 当前状态 {#status}

既有 CMDB 适配器已随 [v1.6.0](/zh/release/pig-1.6.0/) 发布，但仍为实验功能。
初始化或替换前先备份 CMDB。操作流程见 [`pig inventory` 文档](/zh/inventory/)。
