---
title: "简介"
linkTitle: "简介"
description: "PIG 为什么存在、如何把扩展名变成正确的软件包、还能做什么，以及支持哪些平台"
search_keywords: [概览, 架构, 职责边界, 软件包]
search_boost: 1.25
weight: 20
icon: fas fa-lightbulb
categories: [概念]
tags: [catalog, ext]
---

PIG 是 PostgreSQL 扩展的包管理器，也是在 Linux 上运维 PostgreSQL 的命令行工具箱。你只需说出
扩展的名字，PIG 会按你的发行版、CPU 架构和 PostgreSQL 版本找到对应的软件包，再交给 `apt` 或
`dnf` 安装。

## 为什么需要 PIG {#why-pig}

扩展让 PostgreSQL 能当向量数据库、时序库、GIS 引擎来用。但把扩展装上服务器，往往比想象中麻烦：

- 来源分散。PGDG 打包了常用的一部分，其余散落在各家厂商的仓库、GitHub 源码里，有的干脆没人打包。
- 包名随平台变化。PostgreSQL 18 的 pgvector，在 Rocky Linux 上叫 `pgvector_18`，在 Ubuntu 上叫
  `postgresql-18-pgvector`；一个包里还可能装着好几个扩展。
- 可用性因组合而异。某个扩展可能有 PG 17 的包却没有 PG 18 的，有 x86_64 的却没有 ARM 的，
  往往要等安装失败才知道。
- 装上不等于能用。有些扩展必须写进 `shared_preload_libraries` 并重启，`CREATE EXTENSION`
  才能成功。

当前目录收录了 [{{< param pgext_count >}} 条记录](/zh/ext/#catalog-count)。每个扩展在各平台上的包名、
为哪些 PostgreSQL 版本构建、运行时需要什么，都记在里面。
软件包本身来自 PGDG 和 Pigsty 仓库，后者为同一批平台补齐了 PGDG 没有的扩展。

## 软件包如何安装 {#how-package-installation-works}

```bash
sudo pig install vector -v 18
```

1. PIG 在目录中查到 `vector`，在 EL 上解析为 `pgvector_18`，在 Debian 和 Ubuntu 上解析为
   `postgresql-18-pgvector`。
1. 把包名交给 `dnf` 或 `apt`，由它们处理依赖并安装文件。
1. 在需要该扩展的每个数据库里启用它：

   ```sql
   CREATE EXTENSION vector;
   ```

安装不熟悉的扩展之前，先跑一下 `pig ext info NAME`：它会告诉你这个扩展是否需要预加载、依赖哪些
其他扩展、由哪个软件包提供。升级和卸载在包与数据库两层分别要做什么，见
[软件包层与数据库层](/zh/ext/#package-layer-vs-database-layer)。

PIG 不是运行时依赖。它装的是普通的 RPM 和 DEB 包，卸掉 PIG，PostgreSQL 和扩展照常运行；
你也可以不用 PIG，直接用 `apt` 或 `dnf` 访问 [Pigsty 软件仓库](https://pigsty.cc/docs/repo/pgsql/)。

## 还能做什么 {#what-you-can-do}

PostgreSQL 装好之后，日常运维也可以交给同一个工具。这些命令封装了 `pg_ctl`、`psql`、
pgBackRest、patronictl 等标准工具，并且熟悉 Pigsty 的约定：数据在 `/pg/data`，操作系统用户是
`postgres`，配置文件在惯常的位置。于是你只需敲 `pig pg restart`，不必先切到 `postgres` 用户、
再找对应版本的 `pg_ctl`。把命令写进脚本前，可以先查看它支持的[输出格式、预览和确认选项](/zh/cmd/#automation)。

| 任务 | 命令 | 参考 |
|:---|:---|:---|
| 查找扩展，确认在哪些平台可用 | `pig ext list`、`pig ext avail` | [扩展](/zh/ext/) |
| 添加 PGDG 与 Pigsty 仓库 | `pig repo add pgsql -u` | [软件仓库](/zh/repo/) |
| 安装 PostgreSQL 18 与 pgvector | `pig install -v 18 pg18 vector` | [快速上手](/zh/start/) |
| 从源码构建扩展包 | `pig build pkg NAME` | [构建](/zh/build/) |
| 启停、连接或复制本地实例 | `pig pg` | [PostgreSQL](/zh/pg/) |
| 运维 Patroni 集群 | `pig pt` | [Patroni](/zh/pt/) |
| 备份，或恢复到指定时间点 | `pig pb`、`pig pitr` | [pgBackRest](/zh/pb/)、[PITR](/zh/pitr/) |
| 安装和管理 Pigsty | `pig sty`、`pig inventory`、`pig do` | [Pigsty](/zh/sty/) |
{.full-width}

## Linux 兼容性 {#linux-compatibility}

PIG v{{< param source_version >}} 支持 PostgreSQL 15 至 19。下表中的发行版均支持 x86_64 和 aarch64。PostgreSQL 14 至 18 的兼容性见 [v1.11 手册](/v1.11/zh/intro/#linux-compatibility)。软件包操作通常选用当前活动的 PostgreSQL 安装，找不到时回退到 PG 19。EL 8 和 Babelfish 自动选择的大版本最高为 PG 18。特定内核的默认值见[版本选择](/zh/ext/#select-a-postgresql-installation)。

| OS 代码 | 发行版 | 版本 |
|:---|:---|:---|
| `el8` | RHEL、Rocky Linux、AlmaLinux | 8（PGDG 最高到 PG 18，IvorySQL 6.0 基于 PG 19） |
| `el9` | RHEL、Rocky Linux、AlmaLinux | 9.9（当前部署基线） |
| `el10` | RHEL、Rocky Linux、AlmaLinux | 10.3（当前部署基线） |
| `d12` | Debian | 12 |
| `d13` | Debian | 13 |
| `u22` | Ubuntu | 22.04 LTS |
| `u24` | Ubuntu | 24.04 LTS |
| `u26` | Ubuntu | 26.04 LTS |
{.full-width}

并非每个扩展都覆盖所有组合。依赖某个扩展做规划之前，先查一下：

```bash
pig ext avail vector
```

PostgreSQL 14 等更早的版本，只要已配置的仓库里有包，仍可以用 `-v 14` 或 `pg14` 别名选择。
EL 7 和 Debian 11 已不在当前构建矩阵内，目录仍保留了适用于它们的部分旧仓库定义。

PIG 也能在 macOS 上运行，用于查询扩展目录、编辑配置清单等不需要安装 Linux 软件包的操作。
下载方式见[安装](/zh/install/)。

## 选择工作流 {#choose-a-workflow}

- 给已有的 PostgreSQL 主机加扩展：`pig repo add pgsql -u`，再 `pig ext add NAME`。
  [上手教程](/zh/start/)完整走了一遍。
- 初始化一台新主机：`pig repo set` 先备份、再把主机的仓库定义替换为一套可用的组合，然后照上面安装。
- 在无法联网的环境安装：用 `pig ext import` 下载软件包，`pig repo create` 建本地仓库，
  `pig repo cache` 打包。见[离线仓库](/zh/repo/)。
- 自己打包扩展：准备一台构建主机，运行 [`pig build`](/zh/build/)。
- 部署完整的 PostgreSQL 平台：[`pig sty`](/zh/sty/) 安装 Pigsty，在此之上获得高可用、监控和备份。
- 用脚本或 AI Agent 自动化：从[脚本与 Agent](/zh/cmd/#automation) 开始。

[设计归档](/zh/design/)解释 PIG 为什么这样设计，[发布注记](/zh/release/)记录每个版本的变化。
