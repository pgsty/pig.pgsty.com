---
title: "PIG v1.15 文档"
linkTitle: "文档"
description: "在主流 Linux 发行版上按名字安装 PostgreSQL 扩展，再用同一个命令行工具运行、备份和恢复 PostgreSQL"
search_keywords: [pig, PostgreSQL, 扩展, 包管理器, 命令行]
search_boost: 1.5
weight: 1
type: docs
icon: fa-solid fa-book
# 根下拉已经把「文档」列为当前文档集，树里不必再出现一次。
toc_root: true
---

PIG 是 PostgreSQL 扩展的包管理器。说出扩展的名字，比如 `vector`、`postgis`、`pg_duckdb`，PIG 就会
按你的 Linux 发行版、CPU 架构和 PostgreSQL 版本找到对应的软件包，通过 `apt` 或 `dnf` 装好。同一个命令行工具还负责在主机上运行 PostgreSQL：
启停实例、用 pgBackRest 备份恢复、运维 Patroni 集群、部署 Pigsty。

本手册对应 PIG v{{< param source_version >}}，配套 Pigsty v{{< param pigsty_version >}}。PIG 支持 PostgreSQL 15–19，内嵌[扩展目录](/zh/ext/#catalog-count)共 {{< param pgext_count >}} 条记录。新装主机上的通用 PostgreSQL 包默认选 PG 19，EL 8 和 Babelfish 默认选 PG 18。已有安装时的规则见[版本选择](/zh/ext/#select-a-postgresql-installation)。

[下载页](/zh/download/)提供稳定版 PIG v{{< param version >}}。用 `pig version` 核对本机版本。安装了 v1.14 的用户请查阅 [v1.14.1 手册](/v1.14/zh/docs/)。本次变更见[发布注记](/zh/release/pig-{{< param version >}}/)。

## 试一试 {#install-postgresql-and-extensions}

在有 root 或 `sudo` 权限的 Linux 主机上执行：

```bash
curl -fsSL https://repo.pigsty.cc/pig | bash   # 安装 pig
sudo pig repo add pgsql -u                     # PGDG + Pigsty 仓库
sudo pig install -v 18 pg18 vector             # PostgreSQL 18 + pgvector
```

中国大陆以外请从 `https://repo.pigsty.io/pig` 安装。接着按[快速上手](/zh/start/)启动实例，
跑一条向量查询。

## 从这里开始 {#start-here}

- [简介](/zh/intro/) — PIG 为什么存在，如何把扩展名变成软件包，支持哪些平台。
- [快速上手](/zh/start/) — 安装 PostgreSQL 与 pgvector，启动测试实例，跑通第一条查询。
- [安装](/zh/install/) — 安装、升级或卸载 pig：安装脚本、软件仓库或发布压缩包。
- [命令总览](/zh/cmd/) — 全局选项、数据库用户、预览与确认，以及脚本和 Agent 如何读取结果。
{.cards}

## 命令参考 {#command-reference}

| 任务 | 命令 |
|:---|:---|
| 添加 PGDG 与 Pigsty 仓库，或制作离线仓库 | [`pig repo`](/zh/repo/) |
| 查找、安装、升级、卸载扩展包 | [`pig ext`](/zh/ext/)、[`pig install`](/zh/cmd/#pig-install) |
| 从源码构建扩展包 | [`pig build`](/zh/build/) |
| 初始化、运行、连接、维护或复制本地实例 | [`pig pg`](/zh/pg/) |
| 用 patronictl 运维 Patroni 集群 | [`pig pt`](/zh/pt/) |
| 执行和管理 pgBackRest 备份 | [`pig pb`](/zh/pb/) |
| 把实例恢复到指定时间点 | [`pig pitr`](/zh/pitr/) |
| 读取 pg_exporter 指标 | [`pig pe`](/zh/pe/) |
| 安装 Pigsty，管理其 Grafana 仪表盘 | [`pig sty`](/zh/sty/) |
| 查看、编辑、校验 Pigsty 配置清单 | [`pig inventory`](/zh/inventory/) |
| 按清单选择模块对象、检查现状并预览或应用变更 | [`pig pgsql`, `node`, `infra`, `etcd`, `redis`](/zh/ops/) |
| 执行 Pigsty 管理剧本 | [`pig do`](/zh/do/) |
| 一次采集本机全貌，用于排障或交给 Agent | [`pig context`](/zh/cmd/#pig-context) |
{.wide .expand}

编写自动化脚本时，先用 `pig -o json <命令> --help` 查看该命令的选项、风险和所需权限。
日志快照的 JSONL、Inventory 原始 YAML 以及 patronictl 的原生输出见[脚本与 Agent](/zh/cmd/#automation)。

## 历史版本手册 {#historical-manuals}

每个小版本收录最后一个正式发布的补丁版。阅读命令参考时，也可以用版本菜单切换到另一版。

{{% pig-manual-versions %}}

## 查找更多信息 {#find-more-information}

按 {{< kbd "Ctrl" "K" >}}（macOS 为 {{< kbd "⌘" "K" >}}）搜索全站。

- [设计归档](/zh/design/)：PIG 为什么这样设计，以及被否决的方案。
- [发布注记](/zh/release/)：每个版本改了什么，附下载文件。
- [内嵌目录快照](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/ext/assets/extension.csv) 列出本版 PIG 自带的 {{< param pgext_count >}} 条记录。[Pigsty 扩展目录](https://pigsty.cc/ext/list/) 提供各平台的软件包信息。
- [GitHub Issues](https://github.com/pgsty/pig/issues)：报告问题或提出功能建议。

PIG 由 [Vonng](https://vonng.com/) 开发，以 [Apache 2.0](https://github.com/pgsty/pig/blob/main/LICENSE)
许可证开源。它是 [Pigsty](https://pigsty.cc/) 的包管理器；Pigsty 是一个带高可用、监控与备份的
PostgreSQL 发行版。
