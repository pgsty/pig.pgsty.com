---
title: "pig ext"
description: "查找 PostgreSQL 扩展，并按操作系统、架构和 PostgreSQL 大版本安装正确的软件包"
weight: 120
icon: fas fa-puzzle-piece
categories: [参考]
tags: [ext, catalog]
---

PostgreSQL 扩展分散在好几个地方：PGDG 仓库、Pigsty 仓库，以及 TimescaleDB、Citus 这类厂商自己的仓库。
同一个扩展在不同平台上的包名也不一样：PostgreSQL 18 的 pgvector，在 EL 上叫 `pgvector_18`，
在 Debian / Ubuntu 上叫 `postgresql-18-pgvector`；换个架构或大版本，可能根本没有包。

`pig ext` 维护一份 {{< param pgext_count >}} 个条目的扩展目录，记录每个扩展在每种操作系统、架构和 PostgreSQL
大版本上由哪个包提供。你只需要说出扩展名，PIG 会解析出包名交给 `dnf` 或 `apt`，依赖解析和安装仍由包管理器完成。

使用前先用 [`pig repo`](/zh/repo/) 配好软件仓库。要和扩展一起安装普通系统软件包，用 [`pig install`](/zh/cmd/#pig-install)。

## 快速上手 {#quick-start}

查找扩展、确认它的要求，然后为 PostgreSQL 18 安装：

```bash
pig repo add pgsql -u            # 每台主机做一次：添加 PGDG 与 Pigsty 仓库
pig ext list vector              # 在目录中搜索
pig ext info vector              # 包名、是否需要预加载、如何 CREATE EXTENSION
pig ext add vector -v 18         # 安装 PostgreSQL 18 对应的包
```

然后在需要它的每个数据库里启用：

```sql
CREATE EXTENSION vector;
```

修改软件包的命令在非 root 用户下会通过 `sudo` 调用包管理器。不加 `-y` 时，包管理器会先列出事务内容并请你确认。
预览安装或卸载请用 `ext add --plan` 或 `ext rm --plan`。`add`、`rm`、`update` 遇到以 `-` 开头的扩展名会在改包前拒绝整批请求，即使该名称放在 `--` 之后。

## 软件包与数据库 {#package-layer-vs-database-layer}

`pig ext` 管的是软件包，只负责把扩展文件放到主机上。在 PostgreSQL 里启用扩展是另一步，PIG 不会替你做。

| 任务 | 主机上（`pig ext`） | 每个数据库里（你来做） |
|:---|:---|:---|
| 安装 | `ext add NAME` | 需要时加入 `shared_preload_libraries` 并重启，再执行 `CREATE EXTENSION` |
| 升级 | `ext update NAME` | 按扩展的发布说明执行 `ALTER EXTENSION ... UPDATE` |
| 卸载 | `ext rm NAME` | 先 `DROP EXTENSION` 或迁移依赖对象 |
| 查看 | `ext status`、`ext scan` 读取主机上的文件 | `\dx` 或 `pg_extension` 查看数据库已启用的扩展 |
{.wide .expand}

`pig ext info NAME` 会告诉你需要哪些数据库步骤。属性串里的 `l` 表示必须预加载，`d` 表示需要执行
`CREATE EXTENSION`，`b` 表示带有可执行程序。

### 装包后无法启用扩展 {#troubleshoot-extension-loading}

以 pgvector 为例，SQL 扩展名是 `vector`，软件包别名是 `pgvector`。PG 18 对应的包在 EL 上叫
`pgvector_18`，在 Debian 和 Ubuntu 上叫 `postgresql-18-pgvector`。在执行 `CREATE EXTENSION vector` 报错的数据库中检查：

```sql
SELECT version, installed FROM pg_available_extension_versions WHERE name = 'vector';
```

- **查不到记录。** 用 `SHOW server_version` 确认服务端大版本，再对照 `pig ext info vector` 和 `pig ext add` 选择的版本，把匹配的软件包装到运行该实例的主机。
- **缺少依赖。** 在同一个数据库先启用依赖。例如，先执行 `CREATE EXTENSION postgis`，再执行 `CREATE EXTENSION postgis_topology`。
- **修改预加载配置后无法启动。** 查看服务端日志，找出加载失败的库。修正 `shared_preload_libraries` 中新增的条目，或补装对应版本的库，再启动实例。

由 Pigsty 管理的集群需要在所有节点统一声明扩展包与预加载参数，见[集群扩展管理](https://pigsty.cc/docs/pgsql/admin/ext/)。

## 选择 PostgreSQL 安装 {#select-a-postgresql-installation}

软件包操作根据 PostgreSQL 大版本解析包名。可以显式选择目标版本。

| 参数 | 目标 |
|:---|:---|
| `-v, --version 18` | PostgreSQL 18 |
| `-p, --path /usr/pgsql-18/bin/pg_config` | 这个 `pg_config` 所属的那套安装 |
{.full-width}

两者只能选一个。`ext status` 和 `ext scan` 需要已安装的 PostgreSQL，`ext avail` 可跨大版本查询目录矩阵。未指定目标版本时，PIG 依次检查 `PATH` 中的 `pg_config`、`/usr/pgsql` 链接和已安装版本。新装主机上的通用包默认选 PG 19。

- EL 8 自动选取的大版本最高为 PG 18，即使探测到 PG 19 也一样。显式指定 `-v 19` 时仍按 19 解析，EL 8 没有该版本的 PGDG 包。
- `babelfish`、`babelfishpg` 和 `babelfishpg_tsql` 等随内核提供的扩展在新主机上默认选 PG 18。已有 PG 17 时保留 17。当前为 PG 19 时，`pig install babelfish vector` 为两个包都选择 18。在支持的平台上，可用 `-v 19` 或用 `-p` 指向 PG 19 安装来选用 alpha 版。
- 如果这两项上限会改变探测到的大版本，`ext update` 和 `ext rm` 会在调用包管理器前停止。请用 `-v` 或 `-p` 明确指定目标安装。

刚装好 PG 19 时，如果它的 `pg_config` 还没进 `PATH`，用 `pig ext add vector -v 19` 指定目标。要让后续命令默认使用 PG 19，按 [ext link](#ext-link) 的步骤启用它。

请求包含 `pgtde` 或 `pg_tde` 时，同一批未固定版本的包共用一个大版本。显式 `-v` 或 `-p` 优先，其次是活动安装。两者都没有时，EL 9/10、Debian 12/13 和 Ubuntu 22.04/24.04/26.04 默认用 19，也可以选 18。EL 8 只提供 18。当前目录没有 Debian 11 的 PGTDE 包。脚本可用 `-v` 固定目标。

PGDG 的 `pg_config` 在 EL 上位于 `/usr/pgsql-18/bin/pg_config`，在 Debian / Ubuntu 上位于
`/usr/lib/postgresql/18/bin/pg_config`。

## 查找扩展 {#find-extensions}

### ext list {#ext-list}

按名称、包名或描述搜索目录，或者列出某个分类：

```bash
pig ext list                     # 整个目录
pig ext list duck                # 模糊搜索：pg_duckdb、duckdb_fdw……
pig ext list gis -v 16           # GIS 分类，按 PostgreSQL 16 判断可用性
pig ext list --pkg               # 只列目录中标为软件包主条目的记录
```

状态列表示该扩展在本机操作系统、架构和目标 PostgreSQL 下是已安装、可安装还是不可用；不可用的条目也会列出。
在 macOS 上，可用性只反映扩展声明支持的 PostgreSQL 版本，那里没有可安装的软件包。

分类：`time`（时序）、`gis`（地理）、`rag`（向量与 AI）、`fts`（全文检索）、`olap`（分析）、`feat`（功能）、
`lang`（过程语言）、`type`（数据类型）、`util`（工具）、`func`（函数）、`admin`（管理）、`stat`（监控统计）、
`sec`（安全）、`fdw`（外部数据包装器）、`sim`（兼容其他数据库）、`etl`（复制与 ETL）。

#### 目录计数 {#catalog-count}

PIG 按需读取扩展目录。`pig inv desc`、`pig sty template` 等命令启动时无需解析内嵌 CSV。
扩展命令仍会在读取配置后加载选定的目录，本地缓存缺失或无效时回退到内嵌版本。

内嵌扩展目录共 {{< param pgext_count >}} 条记录，包括扩展本身、`pg_relation_sql` 这类打包发布的 SQL 工具，
以及已移除扩展的保留记录。所以并非每个条目都能 `CREATE EXTENSION`，也并非每个条目在所有平台上都有包。

这些记录对应 530 个不同的包名。共有 565 条记录声明支持 PostgreSQL 19。`pig ext avail` 的完整表格列出 467 个非 contrib 包族，实际可用性取决于操作系统、架构和 PostgreSQL 大版本。

官网统计[随该版发布的内嵌目录](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/ext/assets/extension.csv)的全部记录。
CLI 按[同一口径](/zh/design/catalog-entry-count/)统计本机实际加载的目录，条目数可能随 PIG 版本或[目录缓存](#ext-reload)而变化。
可从 [repo.pigsty.cc/ext/data/extension.csv](https://repo.pigsty.cc/ext/data/extension.csv) 下载目录。

`pig ext list -o json` 的 `data.count` 是实际返回的行数。搜索时只计匹配行，`--pkg` 只计标为软件包主条目的记录。
`pig ext reload -o json` 则用 `data.extension_count` 报告下载到的目录记录数。

### ext info {#ext-info}

显示目录中关于某个扩展的全部信息：描述、许可证、RPM 与 DEB 包名、支持的 PostgreSQL 版本、依赖关系，
以及安装和启用它的命令。

```bash
pig ext info postgis
pig ext info vector timescaledb
pig ext info pg_statecharts_dev   # 安装开发包，构建时使用 pg_statecharts 源包
```

查询单个扩展时，`pig ext info postgis -o json` 会在 `data.operations` 中列出安装、配置、建扩展和构建命令。
文本表格显示同一组命令。配置和建扩展这两步按扩展的实际需要出现。若多个软件包使用相同的扩展名，按软件包别名查询可查看该包对应的扩展版本。

### ext avail {#ext-avail}

以「操作系统 × 架构 × PostgreSQL 版本」矩阵展示扩展在哪些地方有包。别名：`matrix`。

```bash
pig ext avail timescaledb        # 一个扩展在所有平台上的情况
pig ext avail postgis pg_duckdb  # 多个扩展
pig ext avail                    # 本机操作系统和架构上的全部扩展
```

矩阵覆盖 EL 8/9/10、Debian 12/13、Ubuntu 22.04/24.04/26.04 的 x86_64 与 aarch64，以及 PostgreSQL 15–19。
单扩展矩阵中，`n/a` 表示不适用的组合，空白表示没有对应的包。EL 8 上，如果目录中有当前架构的 IvorySQL 19 包，总表会显示 PG 19 列。两种 EL 8 架构均有 IvorySQL 6.0 提供的 PG 19 内核，PGDG 在 EL 8 上最高提供 PG 18。

从 v1.11.0 升级时，PG 14 移出内置矩阵，PG 19 进入常规支持范围。PG 20 属于显式选择的测试版本。

`clickhouse` 是原生包名。运行 `pig install clickhouse` 时，系统包管理器在已启用的仓库中查找它。

## 安装与卸载 {#install-and-remove}

### ext add {#ext-add}

安装扩展软件包。别名：`install`、`ins`、`a`。

```bash
pig ext add pg_duckdb -v 18      # 为 PostgreSQL 18 安装一个扩展
pig ext add vector postgis       # 一次装多个
pig ext add postgis --plan       # 只显示解析出的软件包，不安装
pig ext add pg_duckdb -y         # 让包管理器直接执行，不再询问
pig ext add postgis=3.5 -v 18    # 锁定仓库中存在的某个版本
```

| 参数 | 说明 |
|:---|:---|
| `-v, --version` | 目标 PostgreSQL 大版本 |
| `-y, --yes` | 自动确认包管理器的事务 |
| `--plan` | 预览包管理器的安装命令和可能需要重启的 PostgreSQL 服务 |
{.full-width}

`--plan` 会列出未识别的名称。已知和未知名称混用时，`ext add` 可能已经安装了能解析的软件包，最终仍会因未知名称返回失败。
`pig install` 接受同样的名称，并且会把不认识的名称原样当作系统软件包传给包管理器。

计划的 `command` 字段保留显式指定的 `-p` 或 `-v`。如果指定了 `-y`，该字段也会带上它。

安装成功只代表文件已就位，还要完成[软件包与数据库](#package-layer-vs-database-layer)中的数据库步骤。

#### 软件包别名 {#package-aliases}

别名用来安装 PostgreSQL 本身和常用的软件包组合。把 `18` 换成你需要的大版本即可；
`pgsql-…` 加 `-v 18` 与 `pg18-…` 等价。

| 别名 | 安装内容 | 典型用途 |
|:---|:---|:---|
| `pg18` | 服务端、客户端、contrib、PL/Perl、PL/Python、PL/Tcl | 常规 PostgreSQL 安装 |
| `pg18-mini` | 服务端、客户端与 contrib | 最小服务端 |
| `pg18-main` | `pg18` 加 pg_repack、wal2json、pgvector | Pigsty 节点默认组合 |
| `pg18-full` | `pg18` 加开发文件（EL 还包括 JIT 与测试包） | 构建主机 |
| `pg18-server` | 服务端与 contrib | 不需要额外过程语言的服务端 |
| `pg18-client` | `psql`、`pg_dump` 等客户端工具 | 应用服务器、跳板机 |
| `pg18-devel` | 头文件与 `pg_config` | 编译扩展 |
| `pg18-contrib` | contrib 包（仅 EL；Debian / Ubuntu 的 contrib 包含在服务端包里） | |
| `pg18-basic` | pg_repack、wal2json、pgvector | 给已有服务端补齐常用扩展 |
| `pg18-gis`、`pgsql-gis` | 某个目录分类的默认软件包 | 见[分类别名](#category-aliases) |
| `pgsql-common` | Patroni、pgBouncer、pgBackRest、pg_exporter、pgbackrest_exporter、vip-manager | 高可用与备份组件 |
{.full-width}

带数字的 PostgreSQL 别名只固定自身的大版本。例如在新装的 Debian 13 主机上，`pig install pg18 vector` 为服务端选择 PostgreSQL 18，`vector` 仍按默认值选择 PG 19。要让两者都使用 PG 18，请执行 `pig install pg18 vector -v 18`。

新装主机上，`agensgraph`（`agens`）和 `orioledb`（`orioledb-server`）默认选择 PG 18，`polardb`（`polar`）默认选择 PG 17。如果探测到或指定的大版本超过相应内核的上限，PIG 会在调用包管理器前停止。请用 `-v` 或 `-p` 选择支持的版本。

PostgreSQL 分支内核也有各自的别名，例如 `orioledb-server`、`pgedge`、`ivorysql`、`babelfish`、`polardb`、
`percona-core`。`openhalo` 安装 OpenHalo，它只基于 PostgreSQL 19 构建：显式 `-v` 只能是 `19`，
提供 EL 9/10、Debian 12/13、Ubuntu 22.04/24.04/26.04 的包。装好后用 `-p /usr/halo-19/bin/pg_config` 选中这套内核。

`pig install ivorysql -v 19` 通常安装 `ivorysql-19` 和 `ivorysql-19-contrib`，在 EL 8 上只安装 `ivorysql-19`。全新 EL 8 主机上的 `pig install ivorysql` 默认选择 PG 18。所有受支持平台均可用 `-v 18` 安装 PG 18 内核和配套的 contrib。选择 PG 15–17 时只安装内核。

旧写法 `ivorysql18`、`ivorysql5`、`ivorysql-5` 请改用 `ivorysql -v 18`，`ivorysql19` 请改用 `ivorysql -v 19`。`openhalo19`、`openhalo-19` 请改用 `openhalo`。PIG 会在操作软件包前拒绝这些退役别名。`pig install -n` 仍将原生包名原样传给包管理器。

`node` 安装 Pigsty 的默认节点包。准备离线仓库时可用 `pig ext import pgsql-utility infra-package infra-addons extra-modules`。节点下载组为 `node-package1`、`node-package2` 和 `node-package3`，EL 7 只有前两组。

#### Mimus 19 {#mimus}

| 别名 | 安装到 `/usr/mimus-19` 的包 |
|:---|:---|
| `mimus` | `mimus-19`、`mimus-19-contrib` |
| `mimus-extra` | 全部 17 个扩展包（各包名均带 `mimus-19-` 前缀），包括 `pgtde`、`mysql`、`babelfish`、`spock`、`documentdb`、`postgis`、`anon`、`vchord`、`vector`、`wal2json`、`cron`、`lolor`、`snowflake`、`pgaudit`、`pg-stat-monitor`、`set-user`、`credcheck` |

```bash
pig install mimus mimus-extra --plan        # 预览全部 19 个运行包
pig install mimus mimus-extra               # 安装两个包组
pig ext import mimus mimus-extra            # 为离线仓库下载两个包组
```

两个别名均用于 PG 19，支持 EL 9/10、Debian 12/13 和 Ubuntu 22.04/24.04/26.04 的 x86_64 与 aarch64 平台。全量安装时，已启用的 APT 或 YUM 源合起来要能提供与内核版本匹配的全部 17 个扩展包。给 Mimus 单装 pgvector 时用 `mimus-19-vector`。通用别名 `vector` 会选中对应大版本的标准 PostgreSQL 包。各实例按需配置预加载，再在需要的数据库中创建 SQL 扩展。

当命令没有指定版本或路径，且没有活动的 `pg_config` 时，这两个别名和 19 个运行包的确切包名都会让同一命令中未指定版本的包使用 PG 19。

在同一台主机上安装 Mimus 和标准 PostgreSQL 19 时，`pig status` 的文本输出会列出两套安装的路径。用 `pig ext scan -p /usr/mimus-19/bin/pg_config` 查看 Mimus 安装的扩展。

只请求固定使用 PG 19 的 Mimus 或 OpenHalo 包时，`ext add`、`rm`、`update` 和 `import` 均报告 PG 19。显式选择 PG 18 会报错。若活动版本为 18，`mimus vector` 仍会同时选择 Mimus 19 和标准 PG 18 的向量扩展。请按大版本分别预览和执行卸载，混合计划中的固定版本命令无法直接重放。

#### 分类别名 {#category-aliases}

分类别名会按目标 PostgreSQL 大版本、本机操作系统和架构选择该分类的可用包，跳过标记为 `hide` 的包和服务端自带的 contrib 模块。
需要 `pgrouting` 等可选包时，按名安装即可。在 PG 15–19 上按扩展名安装时，若目录为 RPM 或 DEB 声明了适用大版本，PIG 会按当前系统核对。例如，目录中的 Apache AGE 支持 PG 17 和 18，contrib 模块 `pg_plan_advice` 要求 PG 19。

刷新目录后，再运行一次 `--plan` 就能看到最新的分类包清单。

```bash
pig ext add pg17-gis --plan         # PostgreSQL 17 的默认 GIS 扩展包
pig ext add pgrouting -v 17 --plan  # 单独选择 pgRouting
pig ext add pgsql-olap -v 18        # 用 -v 指定 PostgreSQL 大版本
pig install pg18-rag --plan         # pig install 同样接受分类别名
```

不带数字也不带 `-v` 时，`pgsql-<分类>` 按[选择 PostgreSQL 安装](#select-a-postgresql-installation)中的规则确定目标。
先用 `--plan` 看一眼清单：一个分类可能有几十个包。

有两类目标的解析方式不同。已退役的大版本（`pg10`–`pg14`）只有在缓存或自定义目录仍保留其声明时才能展开分类别名（内嵌的 PG 15–19 目录已移除 PG 10–14 声明），且其中一些包可能已经不在仓库里了。
Beta 大版本（`pg20`）只包含 PGDG 的包，因为 Pigsty 不为 PostgreSQL Beta 构建扩展。
这样设计的原因见[设计记录](/zh/design/category-alias-target-version/)。

### ext rm {#ext-rm}

从主机上卸载扩展软件包。别名：`remove`、`r`。

```bash
pig ext rm pg_duckdb -v 18       # 卸载一个扩展包
pig ext rm vector --plan         # 查看会卸载哪些包、影响哪些扩展
pig ext rm plpython3u -v 18      # 过程语言包可以直接按名称卸载
pig ext rm pg18-contrib --plan   # 卸载整个 contrib 包（仅 EL）
```

`pgtde` 内核组安装或导入 `pgtde-N` 和 `pgtde-N-contrib` 两个包，扩展名 `pg_tde` 只选中内核包。卸载整组时，先用 `pig ext rm pgtde -v 19 --plan` 预览，18 版改用 `-v 18`。卸载请求里出现 `pg_tde` 就会被拒绝。

即使某个内置扩展没有目标大版本的构建，PIG 仍会检查它所属的软件包。例如 `pig ext rm ivorysql_ora ivorysql -v 15 --plan` 退出码为 2，计划中没有动作。调换顺序、把 `ivorysql` 换成 `vector` 或添加 `-y` 都不会放行整批卸载。

清理旧的 `openhalodb-14` 安装时，用系统包管理器预览对这个精确包名的卸载，并核对会被一同移除的依赖。当前 OpenHalo 别名指向 PG 19。

用 `pig ext rm mimus -v 19 --plan` 预览 Mimus 内核和 contrib 的卸载。直接指定这两个物理包中的任意一个都会触发卸载保护。`pig ext rm mimus-extra --plan` 选中扩展包。

OpenHalo 的物理包名 `openhalodb-19` 可以用于安装或导入。卸载内核需要使用 `openhalo` 或 `openhalodb`。请求中出现 `openhalodb-19` 或 `aux_mysql` 会拦下整批卸载，`--yes` 也一样。

卸载计划用 `-v N` 锁定选中的 PostgreSQL 大版本，即使最初是按 `pg_config` 路径选择的。
包含 OpenHalo 的请求只要在 PG 19 下得到完全相同的有序软件包列表、缺失/无包项以及安全判定，计划就使用 `-v 19`；
若隐式请求混入解析结果或安全提示依赖其他大版本的软件包，先按大版本分别预览。`ext rm` 不接受 `=VERSION` 版本限定。

> [!WARNING]
> `ext rm` 删除的是文件，不是数据库对象。先在每个用到该扩展的数据库里删除或迁移它；
> 数据库仍引用已被删掉的共享库时，加载就会失败。

有些扩展装在你几乎不会想卸载的包里：`pg_trgm`、`earthdistance` 属于 contrib，`plpgsql` 属于服务端，
`spock`、`aux_mysql` 属于替代内核。「卸载提供 `pg_trgm` 的那个包」等于把 PostgreSQL 一起卸掉。
因此，扩展名或分类别名永远不会卸载服务端、contrib 包或内核包。确实要卸载这些包时，直接写出整组的名字：

| 要卸载的对象 | 写法 |
|:---|:---|
| PostgreSQL 服务端 | `pg18-server`（EL 上同时包括 libs 与 contrib） |
| 整套 PostgreSQL | `pg18`、`pg18-mini`、`pg18-core`、`pg18-full` 或 `pg18-main` |
| contrib 包 | `pg18-contrib`（仅 EL） |
| 替代内核 | `orioledb-server`、`pgedge`、`ivorysql`、`babelfish` 或 `openhalo`，配合 `-v` |
{.full-width}

一次请求里只要有一个名称被拦下，PIG 就在执行任何操作前拒绝整个请求，`--yes` 也不能绕过。
计划会列出要卸载的包，以及这些包提供的全部目录扩展，但不包括包管理器可能连带卸载的依赖包，
所以还要看一眼包管理器的事务内容。完整规则见[设计记录](/zh/design/protected-package-removal/)。

### ext update {#ext-update}

把指定的扩展包升级到已配置仓库中的最新版本。

```bash
pig ext update pg_duckdb         # 升级一个扩展
pig ext update postgis timescaledb -y
pig ext update pg_duckdb -m      # 先从 pigsty.cc 镜像刷新扩展目录
```

请直接传扩展名。`ext update` 拒绝 `=VERSION` 版本限定，省略所有名称时跳过更新。
这个命令只升级软件包，之后请按扩展的发布说明，在每个数据库里执行 `ALTER EXTENSION ... UPDATE`。

| 参数 | 说明 |
|:---|:---|
| `-v, --version` | 目标 PostgreSQL 大版本 |
| `-y, --yes` | 自动确认包管理器的事务 |
| `-m, --mirror` | 先从 `pigsty.cc` 刷新扩展目录；软件包仍从已配置的仓库下载 |
{.full-width}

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

把扩展软件包及其依赖下载到本地目录，用来制作离线仓库。别名：`get`。

```bash
pig ext import postgis timescaledb pg_cron   # 下载到 /www/pigsty
pig ext import pg18 pgsql-common             # 别名同样可用
pig ext import -d /srv/repo postgis          # 下载到其他目录
```

多个名字解析到同一个包时，PIG 只计一次，也只请求一次。
请在与目标主机相同的操作系统版本和架构上执行。下载完成后，按[离线仓库](/zh/repo/#offline-repository)中的步骤建索引、打包。

PIG 先解析整批请求，再创建目标目录并启动下载。遇到非法包名或只展开为分隔符的目录条目时，命令以退出码 2 结束。如果所有名称都无法解析出当前平台的包名，退出码为 6。PIG 会在下载前检查 PGTDE、OpenHalo 和 Mimus。所选平台没有对应的内核包时，整批导入以退出码 6 结束。显式指定内核不支持的大版本时，退出码为 2。

预检通过后，如果只有部分名称无法识别或没有可用包，PIG 会下载其余软件包，列出已下载的包和失败的名称，并以退出码 1 结束。下载中途失败可能在目录里留下不完整的文件。

| 参数 | 说明 |
|:---|:---|
| `-d, --repo` | 目标目录（默认 `/www/pigsty`） |
{.full-width}

### ext link {#ext-link}

把某一套 PostgreSQL 设为本机默认。PIG 让 `/usr/pgsql` 指向它，并写入 `/etc/profile.d/pgsql.sh`，
把它的 `bin` 目录加入 `PATH`。此后 `psql`、`pg_config` 都指向这个版本，PIG 和构建工具也把它当作活跃安装。

```bash
pig ext link 18                  # 指向 PG 18 的安装目录
pig ext link /usr/pgsql-16       # 指定安装目录
pig ext link polar               # PolarDB for PostgreSQL
pig ext link mimus               # /usr/mimus-19
pig ext link none                # 删除链接和 profile 脚本
```

在当前 Shell 中加载 profile：

```bash
. /etc/profile.d/pgsql.sh
```

### ext reload {#ext-reload}

PIG 并发请求 repo.pigsty.io 和 repo.pigsty.cc，用最先通过校验的响应替换 `~/.pig/extension.csv`。只有 CSV 表头的空目录无法通过校验。如果两边都未通过校验，命令失败并保留原文件。

```bash
pig ext reload
```

PIG 按 SHA-256 识别 v1.11.0 至 v1.14.1 的原版官方快照。读取默认缓存和校验镜像响应时都会跳过这些快照。默认缓存命中旧快照时，PIG 直接读取内嵌目录，磁盘上的文件保持原样。

定制过的缓存仍优先生效。刷新成功会覆盖本地修改，请先备份，再用实际运行 PIG 的账号执行 `pig ext reload`。删除缓存文件也可恢复使用内嵌目录。刷新不影响已安装的软件包。

从旧版 PIG 升级时，若缓存中的 `pg_tde` 条目还指向原来的 Percona 系统包或旧版 PG 18 源码包，CLI 会在读取时采用内嵌的 PGTDE 元数据。

## 设计记录 {#design-records}

- [官网与 CLI 统一按目录条目计数](/zh/design/catalog-entry-count/)
- [分类别名按目标 PostgreSQL 大版本解析](/zh/design/category-alias-target-version/)
- [受保护软件包只能通过显式内核别名卸载](/zh/design/protected-package-removal/)
