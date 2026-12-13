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

PIG 是 PostgreSQL 扩展的包管理器。指定扩展名，PIG 就会按照 Linux 发行版、CPU 架构和 PostgreSQL 主版本查找软件包。

## 为什么需要 PIG {#why-pig}

扩展让 PostgreSQL 能当向量数据库、时序库、GIS 引擎来用。但把扩展装上服务器，往往比想象中麻烦：

- 来源分散。PGDG 打包了常用的一部分，其余散落在各家厂商的仓库、GitHub 源码里，有的干脆没人打包。
- 包名随平台变化。PostgreSQL 18 的 pgvector，在 Rocky Linux 上叫 `pgvector_18`，在 Ubuntu 上叫
  `postgresql-18-pgvector`；一个包里还可能装着好几个扩展。
- 可用性因组合而异。某个扩展可能有 PG 17 的包却没有 PG 18 的，有 x86_64 的却没有 ARM 的，
  往往要等安装失败才知道。
- 装上不等于能用。有些扩展必须写进 `shared_preload_libraries` 并重启，`CREATE EXTENSION`
  才能成功。

[内置目录](/zh/ext/)的 626 条记录列出了包名、PostgreSQL 版本和运行要求。软件包来自 PGDG 和 Pigsty 仓库。

## 软件包如何安装 {#how-package-installation-works}

```bash
sudo pig install vector -v 18
```

1. PIG 在目录中查到 `vector`，在 EL 上解析为 `pgvector_18`，在 Debian 和 Ubuntu 上解析为
   `postgresql-18-pgvector`。
1. 把包名交给 `dnf` 或 `apt-get`，由它们处理依赖并安装文件。
1. 在需要该扩展的每个数据库里启用它：

   ```sql
   CREATE EXTENSION vector;
   ```

安装不熟悉的扩展之前，先跑一下 `pig ext info NAME`：它会告诉你这个扩展是否需要预加载、依赖哪些
其他扩展、由哪个软件包提供。升级或卸载前，请参阅[扩展参考](/zh/ext/)。

PIG 不是运行时依赖。它装的是普通的 RPM 和 DEB 包，卸掉 PIG，PostgreSQL 和扩展照常运行；
你也可以不用 PIG，直接用 `apt` 或 `dnf` 访问 [Pigsty 软件仓库](https://pigsty.cc/docs/repo/pgsql/)。

## 还能做什么 {#what-you-can-do}

| 任务 | 命令 |
|:---|:---|
| 配置软件仓库 | [`pig repo`](/zh/repo/) |
| 查找并安装 PostgreSQL 扩展 | [`pig ext`](/zh/ext/) |
| 准备构建环境、构建扩展包 | [`pig build`](/zh/build/) |
| 初始化、启动和连接本地实例 | [`pig pg`](/zh/pg/) |
| 运维 Patroni 集群 | [`pig pt`](/zh/pt/) |
| 创建备份并还原备份文件 | [`pig pb`](/zh/pb/) |
| 协调 PostgreSQL 实例的时间点恢复 | [`pig pitr`](/zh/pitr/) |
| 查看 pg_exporter | [`pig pe`](/zh/pe/) |
| 安装和配置 Pigsty | [`pig sty`](/zh/sty/) |
| 查看和编辑 Pigsty 配置清单 | [`pig inventory`](/zh/inventory/) |
| 执行 Pigsty 管理剧本 | [`pig do`](/zh/do/) |
| 收集主机与数据库状态 | [`pig context`](/zh/cmd/) |

## Linux 兼容性 {#linux-compatibility}

当时公布的软件包矩阵覆盖 PostgreSQL 14 至 18，支持 x86_64 与 aarch64。具体扩展的可用版本和平台可能更少。

| OS 代码 | 发行版 | 版本 |
|:---|:---|:---|
| `el8` | RHEL / Rocky Linux / AlmaLinux | 8 |
| `el9` | RHEL / Rocky Linux / AlmaLinux | 9 |
| `el10` | RHEL / Rocky Linux / AlmaLinux | 10 |
| `d12` | Debian | 12 |
| `d13` | Debian | 13 |
| `u22` | Ubuntu | 22.04 LTS |
| `u24` | Ubuntu | 24.04 LTS |
| `u26` | Ubuntu | 26.04 LTS |
{.full-width}

安装软件包时，如果没有指定 `-v`，也没有探测到已安装的 PostgreSQL，这一版默认选择 PostgreSQL 18。用 `-v 18` 可以显式指定主版本。

这一版须显式选择 PostgreSQL 19 测试版。常规安装示例使用 PostgreSQL 18。

```bash
pig ext avail vector
```

矩阵列出各 PostgreSQL 主版本、各平台收录的软件包版本。要查 RPM 和 DEB 的包名，用 `pig ext info vector`。

这一版也提供 macOS 二进制，可用于查询目录。见[安装](/zh/install/)。

## 选择工作流 {#choose-a-workflow}

- 给现有 PostgreSQL 主机安装扩展，请看[快速上手](/zh/start/)。
- 用 `pig ext import` 下载软件包，再用 `pig repo create` 建立[离线仓库](/zh/repo/)。
- 要自己构建扩展，请用 [`pig build`](/zh/build/) 准备构建主机。
- 用 [`pig sty`](/zh/sty/) 安装和配置 Pigsty。

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/intro.zh.md)
