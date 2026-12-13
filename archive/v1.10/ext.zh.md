---
title: "pig ext"
description: "查找 PostgreSQL 扩展，并按操作系统、架构和 PostgreSQL 大版本安装正确的软件包"
weight: 120
icon: fas fa-puzzle-piece
categories: [参考]
tags: [ext, catalog]
---

用 `pig ext` 查找并安装与 PostgreSQL 主版本匹配的扩展软件包。以 PG 18 的 pgvector 为例，EL 的包名是 `pgvector_18`，Debian 和 Ubuntu 的包名是 `postgresql-18-pgvector`。PIG 负责选包，再交给系统包管理器安装。命令别名有 `e`、`ex`、`pgext` 和 `extension`。

## 快速上手 {#quick-start}

已有可用的系统源时，先添加 PostgreSQL 仓库，查看 pgvector 的要求，再安装软件包。

```bash
pig repo add pgsql -u            # 添加 PGDG 和 Pigsty 仓库并刷新索引
pig ext list vector              # 查找 pgvector
pig ext info vector              # 查看包名和 SQL 扩展名
pig ext add vector -v 18         # 为 PostgreSQL 18 安装软件包
```

修改软件包需要 root 或 sudo 权限。先核对包管理器列出的事务，或用 `-y` 自动确认。PostgreSQL 启动后，连接需要使用 pgvector 的数据库并启用扩展。[仓库配置](/zh/repo/)

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
```

查询返回当前数据库已启用的版本。随本版发行的目录记录的是 pgvector 0.8.7，软件源更新后可能提供其他版本。

## 软件包与数据库 {#package-layer-vs-database-layer}

`pig ext` 管的是软件包，只负责把扩展文件放到主机上。在 PostgreSQL 里启用扩展是另一步，PIG 不会替你做。

| 任务 | 主机上（`pig ext`） | 每个数据库里（你来做） |
|:---|:---|:---|
| 安装 | `ext add NAME` | 需要时加入 `shared_preload_libraries` 并重启，再执行 `CREATE EXTENSION` |
| 升级 | `ext update NAME` | 按扩展的发布说明执行 `ALTER EXTENSION ... UPDATE` |
| 卸载 | `ext rm NAME` | 先 `DROP EXTENSION` 或迁移依赖对象 |
| 查看 | `ext status`、`ext scan` 读取主机上的文件 | `\dx` 或 `pg_extension` 查看数据库已启用的扩展 |
{.wide .expand}

## 选择 PostgreSQL 安装 {#select-a-postgresql-installation}

包名取决于 PostgreSQL 大版本，所以每个子命令都要有一个目标：

| 参数 | 目标 |
|:---|:---|
| `-v, --version 18` | PostgreSQL 18 |
| `-p, --path /usr/pgsql-18/bin/pg_config` | 这个 `pg_config` 所属的那套安装 |
{.full-width}

两者只能选一个。都不给时，PIG 使用 `PATH` 中 `pg_config` 所属的安装（见 [`ext link`](#ext-link)），
找不到就按 PostgreSQL 18 处理。脚本里请显式传 `-v`，免得结果随主机的 `PATH` 变化。

PGDG 的 `pg_config` 在 EL 上位于 `/usr/pgsql-18/bin/pg_config`，在 Debian / Ubuntu 上位于
`/usr/lib/postgresql/18/bin/pg_config`。

## 查找扩展 {#find-extensions}

### ext list {#ext-list}

按扩展名、包名、描述关键词或类别查询。`l`、`ls`、`find` 都是 `list` 的别名。不带关键词时列出目录。

```bash
pig ext list duck                # 查找与 DuckDB 有关的扩展
pig ext ls gis -v 16             # 查看 PG 16 的地理信息扩展
pig ext list --pkg               # 按软件包列出主扩展
```

加 `-v` 查看状态列，可区分本机已装、有包可装和目录标记为不可用的条目。常用类别有 `gis`、`rag`、`fts`、`olap`、`admin` 和 `fdw`。

#### 目录计数 {#catalog-count}

内嵌目录共有 {{< param pgext_count >}} 条记录。随 PostgreSQL 分发的模块和工具也各算一条，多个条目可能共用一个软件包。使用内置目录运行 `pig ext list pg_duckdb`，可看到版本 `1.2.0`。[发行版目录](https://github.com/pgsty/pig/blob/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f/cli/ext/assets/extension.csv)

对于矩阵覆盖的平台，空单元格表示该系统、架构和 PG 主版本组合没有包。没有矩阵的条目可按 RPM/DEB 元数据判断。不加筛选的 `ext list` 也包含已移除但仍保留的记录，`--pkg` 只统计主扩展。macOS 上的状态表示声明支持的 PG 版本。

### ext info {#ext-info}

安装前先查扩展的包名、支持的主版本、预加载要求和 SQL 名称。简写 `i` 也能查看条目。

```bash
pig ext info pg_duckdb           # 查看预加载和创建扩展的要求
pig e i vector                   # 查看 pgvector 的目录条目
```

需要预加载时，把库名追加到现有的 `shared_preload_libraries`，重启 PostgreSQL 后再执行建扩展的 SQL。属性中的 `b`、`d`、`s`、`l` 分别表示有可执行文件、需要建扩展、有共享库和需要预加载。

### ext avail {#ext-avail}

按操作系统、CPU 架构和 PG 主版本查看软件包版本。矩阵覆盖 el8, el9, el10, d12, d13, u22, u24, u26 的 x86_64 和 aarch64，主版本范围为 PG 14–18。不指定扩展时汇总本机平台。别名为 `av`、`m` 和 `matrix`。

```bash
pig ext avail vector             # 查看 pgvector 在各平台的软件包版本
pig ext matrix postgis pg_duckdb # 查看两个扩展的矩阵
```

## 安装与卸载 {#install-and-remove}

### ext add {#ext-add}

参数可以是一个或多个扩展名、PostgreSQL 软件包别名。`add` 也可写作 `a`、`install` 或 `ins`。指定软件包版本时，在名称后加 `=版本`，仓库中需要存在匹配的软件包。

```bash
pig e a vector -v 18             # 简写安装 pgvector
pig ext add postgis vector -v 18 # 一次解析两个扩展
pig ext add vector=0.8.7 -v 18   # 指定要安装的软件包版本
```

APT 收到的是 `postgresql-18-pgvector=0.8.7*`，可匹配发行版修订号后缀。EL 则把版本追加到 RPM 包名模式后。

```bash
pig ext add vector -v 18 --plan  # 安装前查看会交给包管理器的命令
```

#### 软件包别名 {#package-aliases}

`pg18` 安装服务端、客户端、contrib 和过程语言。`pg18-client` 只装客户端工具，`pg18-devel` 安装开发头文件，`pg18-full` 加装开发软件包。`pgsql-common` 包含 Patroni、pgBouncer、pgBackRest 等工具。

```bash
pig ext add pg18-client          # 安装该主版本的客户端
pig ext add pg18-full            # 安装构建主机使用的包组
```

#### 分类别名 {#category-aliases}

分类别名展开为该类中有包可装的主扩展，跳过随数据库分发的 contrib 模块。整类安装前先预览包清单。

```bash
pig ext add pg18-gis --plan      # 预览 PG 18 的地理信息扩展包
```

`pg14-gis` 与 `pgsql-gis -v 14` 都取本机系统和架构的 PG 14 矩阵，带数字的别名以别名中的主版本为准。稳定版矩阵里缺少的包会跳过。PG 19 beta 取最新稳定版矩阵中的 PGDG 条目。

### ext rm {#ext-rm}

`pig ext rm vector -v 18` 从主机卸载软件包。可用全称 `rm` 或 `remove`。先在每个受影响的数据库中移除扩展或迁移依赖对象，再卸载主机上的文件。

```bash
pig ext rm vector -v 18 --plan   # 核对将卸载的软件包
```

> [!WARNING]
> 扩展名可能解析为数据库服务端包。在 Debian 的 PG 17 上，`rm pg_trgm -v 17` 会选中 `postgresql-17`。要保留数据库服务，请保留内置扩展所在的软件包，确认前检查包管理器列出的事务。

### ext update {#ext-update}

从已配置的软件源更新一个或多个指定的软件包。别名为 `u` 和 `upd`。装包完成后，按扩展升级说明在每个数据库中执行 `ALTER EXTENSION ... UPDATE`。

```bash
pig ext update vector -v 18      # 更新该主版本的软件包
pig ext update pg_duckdb -m      # 先从国内镜像刷新目录
```

## 查看主机 {#inspect-the-host}

### ext status {#ext-status}

列出本机目标 PostgreSQL 已安装的扩展。

```bash
pig ext status                   # 当前活跃的安装
pig ext status -v 16             # PostgreSQL 16
pig ext status -c                # 包含 contrib 模块
```

它读取安装目录中的文件，不连接任何数据库。要看某个数据库启用了哪些扩展，在 `psql` 里执行 `\dx`。

### ext scan {#ext-scan}

扫描目标安装的扩展目录，把控制文件和共享库与目录逐一比对。

```bash
pig ext scan -v 18
```

因为也会比对共享库，`scan` 可能列出没有控制文件的模块，例如只需预加载的库。被列出不代表它能 `CREATE EXTENSION`。

## 离线软件包与运行环境 {#catalog-and-environment}

### ext import {#ext-import}

在与离线目标同系统版本、同架构的联网主机上下载软件包及其依赖。别名为 `get`。Debian 和 Ubuntu 用 APT 解析依赖并下载软件包。EL 8 及以上使用 `dnf download --resolve --alldeps`，EL 7 使用 `repotrack`。

```bash
pig ext import vector -v 18      # 下载到 /www/pigsty
pig ext import -d /srv/repo postgis # 指定另一个仓库目录
```

混合请求中，能解析的软件包可以下载成功，其余包失败仍会导致命令报错。下载中断可能留下不完整文件。APT 会跳过虚拟依赖标记。

下载后按[离线仓库流程](/zh/repo/#offline-repository)生成索引并打包。

### ext link {#ext-link}

`pig ext link 18`（别名 `ln`）让 `/usr/pgsql` 指向该安装，并写入 `/etc/profile.d/pgsql.sh`。使用自定义布局时，可将安装目录作为参数。在当前 shell 中载入环境文件，所选版本的命令就会进入 `PATH`。

```bash
pig ext link 18                  # 选择已安装的主版本
. /etc/profile.d/pgsql.sh
pig ext link none                # 需要取消时移除链接及环境文件
```

### ext reload {#ext-reload}

`pig ext reload`（简写 `rl`）下载当前扩展目录并保存到 `~/.pig/extension.csv`。查询时优先使用有效的本地目录文件。将其移走即可回到内嵌的发行版快照。刷新目录只更新元数据。

## 设计记录 {#design-records}

- [官网与 CLI 统一按目录条目计数](https://pig.pgsty.com/zh/design/catalog-entry-count/)
- [分类别名按目标 PostgreSQL 大版本解析](https://pig.pgsty.com/zh/design/category-alias-target-version/)

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/ext.zh.md)
