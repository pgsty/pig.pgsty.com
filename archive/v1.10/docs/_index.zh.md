---
title: "PIG v1.10 文档"
linkTitle: "文档"
description: "安装 PIG，选择支持的平台，并查找 PostgreSQL 14 至 18 对应的命令。"
search_keywords: [pig, PostgreSQL, 扩展, 包管理器, 命令行]
search_boost: 1.5
weight: 1
type: docs
icon: fa-solid fa-book
# 根下拉已经把「文档」列为当前文档集，树里不必再出现一次。
toc_root: true
---

PIG 按扩展名查找 PostgreSQL 的 RPM 或 DEB 软件包。这一版内置目录有 626 条记录。先按发行版和 CPU 架构安装 PIG，再选择目标主机上的 PostgreSQL 主版本。 本版配套的 Pigsty 版本是 4.5.0。

## 试一试 {#install-postgresql-and-extensions}

在[支持的 Linux 主机](/zh/intro/#linux-compatibility)上[安装 PIG v1.10.4](/zh/install/)，用普通用户查询内置目录。

```bash
pig ext list pg_duckdb
```

结果中可以看到 OLAP 类别的 `pg_duckdb` 1.2.0。要安装 PostgreSQL 和扩展，请以 root 身份或使用 `sudo` 配置仓库。

```bash
sudo pig repo add pgsql -u
sudo pig install -v 18 pg18 vector
```

第一条命令添加 PGDG 和 Pigsty 仓库并刷新索引。仓库提供对应软件包时，第二条命令会安装 PostgreSQL 18 和 pgvector。接着在要使用它的数据库中启用 `vector`。

## 从这里开始 {#start-here}

- [简介](/zh/intro/)列出支持的平台，并说明 PIG 如何选择软件包。
- [快速上手](/zh/start/)带你完成首次安装。
- [安装](/zh/install/)列出这一版的下载方式。
- [命令总览](/zh/cmd/)列出命令入口和全局选项。
{.cards}

## 命令参考 {#command-reference}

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
{.wide .expand}

## 查找更多信息 {#find-more-information}

运行 `pig help ext` 可查看内嵌帮助。[发行记录](https://github.com/pgsty/pig/releases/tag/v1.10.4)提供当时发布的软件包。[设计归档](https://pig.pgsty.com/zh/design/)说明各版决策的背景。

按 {{< kbd "Ctrl" "K" >}}（macOS 为 {{< kbd "⌘" "K" >}}）搜索本版手册。

PIG 是 [Pigsty](https://pigsty.cc/) 的包管理器。Pigsty 是一个带高可用、监控和备份的 PostgreSQL 发行版。PIG 以 [Apache 2.0](https://github.com/pgsty/pig/blob/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f/LICENSE) 开源，遇到问题可提交 [GitHub Issue](https://github.com/pgsty/pig/issues)。

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/docs/_index.zh.md)
