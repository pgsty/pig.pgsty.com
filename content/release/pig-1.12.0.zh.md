---
title: "pig v1.12.0"
linkTitle: "v1.12.0"
date: 2026-12-06
lastmod: 2026-12-06
description: "PostgreSQL 19 进入常规支持，在线仓库按发布方验签，具名删源须确认，扩展目录增至 632 条，并提供旧 CMDB 的升级路径。"
tags: [postgres, repo, ext, cli]
weight: -2
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.12.0
---

PIG v1.12.0 将 PostgreSQL 19 纳入常规安装和构建范围，为在线仓库配置发布方签名密钥，内置扩展目录从 625 条增至 632 条。新装主机默认仍选 PostgreSQL 18。

可在[下载页](/zh/download/)获取 Linux 和 macOS 安装包与二进制归档，并用 [SHA-256 校验和](#checksums)核对文件。

## 从 v1.11.0 升级 {#upgrade}

仍在运行 v1.11 的主机请查阅 [v1.11 手册](/v1.11/zh/docs/)。

1. 先从[下载页](/zh/download/#packages)选择与主机匹配的软件包升级 PIG。Linux 主机使用的镜像已同步此版本时，也可执行 `sudo pig update -v 1.12.0`。用 `pig version` 确认升级结果。RPM 和 DEB 把程序安装在 `/usr/bin/pig`。如果仍显示旧版，用 `type -a pig` 查看命令解析顺序，用 `/usr/bin/pig version` 核对包内版本。两个版本读取同一份公共 `repo.yml`。在 EL 上，v1.11.0 读取新目录后，可能把字面量 `${admin_ip}` 写入本地源地址，或漏掉 TimescaleDB 验证仓库元数据所需的密钥。
2. 如果用过目录缓存，先备份 `~/.pig/repo.yml` 和 `~/.pig/extension.csv` 中的自定义内容，再用实际使用缓存的账号执行 `pig repo reload` 和 `pig ext reload`。这两条命令会覆盖对应的文件。若默认扩展缓存与 v1.11.0 原版逐字节相同，PIG 会自动使用内置目录。定制过的缓存仍优先。要更新主机上已经写入的源，重新添加用到的模块，例如 `pig repo add pgsql -u`。APT 上若有多个 PIG 模块声明了同一发行源，将它们一起添加，例如 `pig repo add infra pigsty pgsql -u`。[仓库目录升级](/zh/repo/#repo-reload) · [扩展目录刷新](/zh/ext/#ext-reload)
3. 脚本中的 `pig repo rm <模块>` 和 `pig repo rm all` 要加 `-y`。具名删除直接删文件，没有备份，可先加 `--plan` 查看路径。省略模块名的 `pig repo rm` 仍会自动备份全部源文件，`repo set` 替换前的备份也可无人值守执行。[删除与确认](/zh/repo/#repo-rm)
4. 如果用过 ClickHouse 服务端仓库，内置的 `click` 源模块、签名密钥和 `clickhouse` 包组均已移除。主机上已经配置的源仍会生效。需要清理时，先用 `pig repo rm click --plan` 核对文件，再执行 `pig repo rm click -y`。同名 Deb822 `.sources` 文件需单独处理。PostgreSQL 扩展 `pg_clickhouse` 仍在目录中。
5. 如果 pgBackRest 配置中有多个 stanza，请给脚本中的 `pb restore`、`pb expire`、`pb delete` 和 `pitr` 显式加上 `-s 名称`，执行前在计划中核对目标。
6. 已用 Pigsty CMDB 的部署，加载新 Inventory 前先检查数据库视图。[CMDB 视图迁移](#inventory)可以保留现有声明。使用静态 YAML Inventory 的部署无需迁移数据库。

## PostgreSQL 版本与平台 {#postgresql}

| 目标版本 | 安装与构建行为 |
|:---|:---|
| 15–19 | 常规支持范围由 14–18 移至 15–19。EL 9/10、Debian 12/13、Ubuntu 22.04/24.04/26.04 的 x86_64 和 aarch64 均有 PG 19 软件包。EL 8 和 Debian 11 最高为 PG 18，旧 EL 7 最高为 PG 15。 |
| 18 | 没有活动安装、也未显式指定大版本时，常规包操作和 `pg tune` 默认选 18。主机上已有的 PostgreSQL 安装可能选中 19。PGTDE 的默认规则见[内核构建](#kernels)。 |
| 20 | 显式选择的测试目标，适用于 `beta` 仓库、构建命令的 `--beta`、`pg20` 别名和 `sty conf -v 20`。EL 7/8 和 Debian 11 上的 `beta` 模块为空，单独执行 `repo set beta` 会在移动现有源文件前报错。 |
| 10–14 | 有对应软件包或本地二进制时，仍可操作已有安装、显式指定带版本号的别名。PG 14 已退出默认仓库、构建范围和可用性矩阵。 |
{.full-width}

EL 新增正式仓库 `pgdg19`，测试仓库切换到 `pgdg20-beta`。目录移除了 `pgdg14`、`pgdg14-nonfree` 和旧的 `pgdg19-beta`。模块按主机系统和架构选择仓库，剩余 PG 15–18 的 non-free 源允许在不可用时跳过。`pig pg tune` 只为 PG 18 输出 `io_workers`，PG 19 已删除这个参数。[PostgreSQL 版本策略](/zh/design/postgresql-19-lifecycle/)

## 仓库验签、替换与离线源 {#repositories}

- 78 条在线仓库定义均有签名策略，另有两条本地源定义。PIG 随二进制携带 37 份发布方证书，并引用 Debian 和 Ubuntu 的系统归档密钥环。添加模块时只安装所选仓库的密钥。刷新 `repo.yml` 更新仓库定义，证书续期随 PIG 二进制更新。旧缓存中的 PGDG 定义若名称和上游 URL 均匹配，且没有显式覆盖验签策略，可继承内置签名配置。两条本地源定义仍信任选定的离线包或内网仓库。[仓库签名密钥](/zh/repo/#repo-key)
- APT 通过 `signed-by` 绑定发布方，并识别已有的发行版系统密钥环。自定义目录可使用绝对路径、按指定顺序排列的 40 位十六进制指纹，以及精确匹配密钥的 `!` 后缀。PIG 检查 APT 沙箱用户能否读取密钥环。同一 URI 和 suite 的活动源若签名选项冲突，会在写文件前报错。Debian 12 和 13 的 APT 对精确签名子密钥的实际验签结果可能不同。[两个 APT 版本的验签记录](/zh/design/repository-signing-keys/#verification)
- EL 使用本地 `gpgkey` 文件。TimescaleDB 先验证仓库元数据的签名，再按元数据校验包摘要。GitLab 分别使用元数据和软件包签名密钥。自动确认密钥导入只适用于匹配的内置定义。AppStream 排除 `postgresql*` 和 `libpq*`，部分第三方源启用 `module_hotfixes`，Docker CE 使用包管理器默认优先级。
- EL 8–10 的 DNF 优先级依次为内网源 1、Pigsty PGSQL 10、Pigsty INFRA 20、稳定版 PGDG 40，发行版仓库默认为 99。PIG 管理的 EPEL 源排除 `pgbouncer`。更新目录后，按各节点原有区域重新添加使用中的模块。EL 9、10 使用 PGDG 分别要求 9.7、10.1 或更高的小版本。Debian 11 改用已冻结、仍有签名的 `bullseye-pgdg` 归档源。[仓库定义](/zh/repo/#repository-definitions)
- `repo set` 会备份包括 `backup` 开头的仓库文件。原生包管理器刷新失败时，PIG 恢复旧文件。DNF 按 `skip_if_unavailable` 跳过不可用源时可能仍返回成功，APT 的失败条件取决于本机 `APT::Update::Error-Mode`。`repo status` 现在也列出 `/etc/apt/sources.list` 和 Deb822 `.sources` 文件。[仓库替换](/zh/repo/#repo-set)
- `repo add local -I 192.0.2.10` 和 `repo set local -I 192.0.2.10` 可让 EL、Debian 和 Ubuntu 主机使用管理节点通过 HTTP 提供的 `/pigsty` 仓库，默认地址为 `127.0.0.1`。缓存中写死了 URL 的自定义源仍使用原地址。从磁盘上的离线包部署时，`repo boot` 会写入转义后的绝对 `file:` URL，可正确处理相对目录、空格、`#` 和 `%`。[离线仓库](/zh/repo/#offline-repository)
- `repo rm` 的两种用法都支持 `--plan`。具名的 `all` 展开为 `node`、`pgsql` 和 `infra`。以 JSON/YAML 模式执行具名删除时，缺少确认会返回错误码 `111001`、退出码 7。存在同名 `.sources` 文件时会提示保留的路径。`repo list all` 的 `repos` 包含完整目录及每条记录在本机的可用性，Linux 上的 `modules` 按本机筛选。macOS 默认返回空仓库列表，可用 `all` 浏览完整目录。[仓库查询](/zh/repo/#repo-list)

## 扩展目录与软件包覆盖 {#catalog}

原有 625 个条目的 ID 和名称全部保留。新增 7 项后，目录中共有 632 个可用条目，含随包提供的 SQL 工具。计入 contrib 时，不同包名从 518 个增至 525 个。用于统计软件包覆盖的非 contrib 包族从 457 个增至 462 个。某条目在目录中标为可用，具体平台能否安装仍要看 `pig ext avail <扩展名>`。

| 新增条目 | 用途 |
|:---|:---|
| `pg_plan_advice` | 使用计划建议描述、复现并约束查询执行计划。 |
| `pg_stash_advice` | 按查询 ID 存储并自动应用执行计划建议。 |
| `pgq_node` | 为级联 PgQ 队列注册节点并跟踪消费进度。 |
| `iban` | 国际银行账号类型，支持格式与校验位验证。 |
| `postcode` | 英国及国际邮编类型，支持格式校验和前缀索引查询。 |
| `pg_promise_guard` | 从系统目录检查未生效的约束、无效索引和已禁用的触发器。 |
| `pg_plan_guard` | 捕获 PostgreSQL 查询计划基线并检测计划变化。 |

`pg_plan_advice` 和 `pg_stash_advice` 随 PG 19 contrib 提供。在 PG 18 上请求这两个扩展会报目标不可用，即使仓库中存在共享的 contrib 包。[98 个既有扩展的版本变化](#extension-versions)包括 TimescaleDB 2.32.1、VectorChord 1.5.0、`pg_search` 0.27.1、`pg_duckdb` 1.2.2 和 `pg_tde` 2.3.0。

462 个包族 × 8 个发行版版本 × 2 种架构 × 5 个 PostgreSQL 大版本，共 36,960 个组合。其中 33,539 个有包、3,395 个不适用、26 个缺包。26 个缺口均在 PG 19 上。Debian/Ubuntu 的 10 个缺口属于 `pg_variables`，其余 16 个是 EL 9/10 两种架构上的 `jsquery`、`pg_failover_slots`、`pllua` 和 `plprofiler`。Debian/Ubuntu 的这 10 个平台组合都有 pgpool 软件包，`pgpool_adm`、`pgpool_recovery` 和 `pgpool_regclass` 共用该包。单扩展视图把不适用的组合标为 `n/a`，与缺包区分。本机汇总只列出平台支持的大版本。[软件包可用性](/zh/ext/#ext-avail)

## 包安装与内核构建 {#kernels}

- `pig install` 的预览和执行共用解析出的 PostgreSQL 大版本和包清单。混用原生包名和 PIG 别名，只执行一次 APT/DNF 事务。原生包名交给系统包管理器解析。PIG 能识别、但在目标平台没有包的请求会在安装前失败，错误码 `100502`、退出码 6。空参数、形似命令行选项的包名、会反转 APT 操作的后缀都会报错。合法的 Debian 修订号仍可使用。
- `ext update` 和 `ext rm` 拒绝包名中附带的版本约束。`ext import` 先解析显式包组，发现无效或空展开时会在创建目标目录前终止。普通请求中只有部分名称能下载时，命令会列出已下载的包和失败项，退出码为 1。自定义目录存在重名、不同版本或不同提供方时，`ext info` 的文本输出也取自选中的同一条记录。[扩展命令](/zh/ext/)
- `pgtde` 包组选择 PG 18 或 19 的内核和 contrib 包，按扩展名 `pg_tde` 安装只选择内核。没有指定版本、也没有活动安装时，带有这两个名称之一的请求在有包的平台默认选 19，在 EL 8 选 18。同一条命令里其他未指定版本的包也会使用这个大版本。Debian 11 没有 PGTDE 包。可识别的旧 PG 18 专用目录项会在内存中适配，磁盘缓存与自定义配置保持原样。OpenHalo 固定在 PG 19。用 `aux_mysql` 或 `pg_tde` 扩展名执行删除时，PIG 会保护其所属内核。[内核选择与删除](/zh/ext/#ext-rm)
- 构建指定大版本的内核时，源码下载、构建依赖和 Make 目标统一使用同一版本。pgEdge 和 OrioleDB 默认构建 18，Babelfish 默认构建 17，PGTDE 可分别指定 `pgtde-18` 和 `pgtde-19`。Debian 的 Make 构建会收到对应的 PG 环境变量。`build spec` 用调用者身份建立 RPM 构建目录。[内核构建配方](/zh/build/#versioned-kernels)
- 默认 `cargo-pgrx` 从 0.19.3 升至 0.20.1。`build pgrx` 按平台查找 Cargo 和已安装的 `pg_config`，缺少目标或平台不支持时提前报错。`build tool` 安装本系统支持的大版本所需的服务器和开发包，EL 8–10 同时安装 `openssl-devel`。[构建工具](/zh/build/#build-pgrx)

## Pigsty 配置与 Inventory {#inventory}

PIG 内嵌的 Pigsty 版本从 4.6.0 改为 4.7.0。`sty conf` 用常规仓库配置 PG 19，并会清理旧 `pg19` 模板里的 beta 源。显式选择 PG 20 才添加测试仓库。生成 PG 19 声明时，会移除尚不可用的 TimescaleDB、Citus 可选包、预加载库及数据库扩展。Citus 集群模板遇到 PG 19 或 20 请求时，会给出提示，并保留模板本身兼容的大版本。

模板省略全局大版本时，`sty conf` 按 PG 18 改写包别名，并优先使用模板显式设定的 locale。`-g` 会为 MySQL 的 root、monitor 和 cluster 密码键生成新值，包括模板里已自定义的密码。内核模板能识别组和主机继承的版本约束。`fat` 模板调整实例大版本时，会保留 PG 15–18 的离线包清单和按原名指定的第三方包。`mongo` 模板会提示 PG 19 DocumentDB 软件包的平台限制。OpenHalo 模板默认用 19，Babelfish 模板默认用 18，也可指定 17。[模板选择与调整](/zh/sty/#structural-mutations)

`sty init` 在替换安装目录前拒绝内容为空或带有不支持条目的归档，覆盖安装时保留受保护的配置、PKI 文件，并正确设置新目录的权限。Grafana 仪表盘导出通过已选定的目录句柄写入，文件写完后再原子替换。Inventory 编辑器修改或删除 YAML 块标量时，会保留注释、类型标签和相邻的键。编辑跨行的普通标量也会一并处理续行。[Pigsty 命令](/zh/sty/) · [Inventory 编辑](/zh/inventory/#inv-edit)

`pig inv cmdb dump` 在落盘前核对生成的 YAML 与 CMDB 声明，并把长的普通字符串写在一行。`pig inv cmdb load` 在同一事务中读回写入的声明、组成员和 `_meta.hostvars` 中的主机键，核对失败即回滚。Pigsty 修正后的 `pigsty.inventory` 视图可以处理空组、删除组内最后一台主机，以及没有主机的数据库。用新版 schema 初始化的新库会直接使用修正视图，但已有 v4.6 CMDB 升级 PIG 后仍使用旧视图。先保存现有视图定义，按 Pigsty 的 `files/migration/cmdb-inventory/README.md` 只迁移视图，再执行 `pig inv cmdb check`。对现有库执行 `cmdb init` 会替换 `pigsty` 和 `pglog` 两个 schema。[视图迁移与回滚](/zh/inventory/#inv-cmdb)

## 数据库运维与自动化 {#operations}

- `pg init --force` 覆盖已初始化的数据目录前，会检查实例状态，并以数据库系统用户身份检查所选 `initdb`、服务端设置、外部 WAL 目录和密码文件。预检失败会保留原集群。覆盖时用 `-v` 指定大版本、用 `-D` 指定数据目录，并把密码文件放在该目录之外。数据库系统用户必须能在父目录中删除并重建数据目录。删除或初始化中途失败时，可能需要从备份恢复。`pg clone` 的源库、目标库及维护连接都要求传入数据库名。fork、clone 和恢复操作的计划、确认重试与后续命令会带上对应的路径、数据库系统用户和端口。`pg fork --list` 可不带名称，选择条件冲突时退出码为 2。[PostgreSQL 运维](/zh/pg/)
- `pig pb restore` 会区分找不到备份集、权限不足和其他 pgBackRest 错误，错误详情保留原生命令的退出状态。配置含多个 stanza 时，恢复、过期清理、删除和 PITR 均需显式指定目标。只有一个 stanza 时，计划和确认重试会带上选中的名称。`pb expire --plan` 的结构化输出列出可识别的删除动作，遇到警告或无法识别的删除记录时标记为部分预览。PIG 停止 Patroni 后，若后续停止 PostgreSQL、恢复或启动步骤失败，`pig pitr` 会报告 Patroni 已停止。预检失败时可能只返回错误。相对数据目录和配置路径会在切换用户前解析。[pgBackRest 恢复](/zh/pb/) · [时间点恢复](/zh/pitr/)
- `pig pt set` 按每次调用选择 Patroni 配置和 DCS 目标。计划、日志和后续命令不会回显 DCS URL 中的凭据。原生 `patronictl` 转发仍使用其自身的提示与输出。`pig pg psql` 按字面值处理数据库名，并避免在命令回显中暴露 SQL 或无效连接参数。`pig pe` 可使用裸 IPv6 或方括号 IPv6 地址，非法端口在发起请求前以退出码 2 报错。HTTP 请求失败时报告状态码，错误详情中省去 exporter 返回的正文。[Patroni](/zh/pt/) · [pg_exporter](/zh/pe/)
- `--plan` 预览不会写入持久化配置。未知命令或选项退出 2，`-o xml` 等无效输出格式退出 1。初始化 PIG 配置失败退出 8（结构化错误码 `990701`）。查找部署时，显式指定的 Pigsty 主目录即使不存在也会被选中。新安装的目的地用 `sty init -p 路径` 指定。结构化帮助用 `variadic` 标记可重复的参数，用 `required_unless` 说明 `pg fork --list` 可省略副本名。`pg init`、`pb restore` 和 `pitr` 的原生参数带有 `after_dash` 标记。`do pgsql-user` 和 `do pgsql-db` 的帮助列出两个必填参数及可选的 Ansible 参数。`pig version` 等不接受位置参数的命令省略 `args`。`pig context` 只探测选中的模块，版本与镜像探测报告本次实际选用的端点。[自动化接口](/zh/cmd/#automation)

### 多实例或多仓库主机的恢复与清理 {#recovery-scope}

PIG 读取 pgBackRest 主配置文件中所选 stanza 的第一条 `pg*-path`。如果 `pg2-path` 排在前面，就可能选中另一实例。运行 `pb restore` 时用 `-D` 指定目标，并核对计划。原地 PITR 还要确认受管目录及本机 `patroni` 服务实际管理的实例。[恢复目标](/zh/pb/#pb-restore) · [受管目录](/zh/pitr/#managed-directory-and-side-restore)

`pb expire` 的预览和执行应使用相同的 `-s` 和 `-r`。省略 `-r` 时，计划的 `affects` 字段可能只写 `repo1`，而 pgBackRest 会在多个已配置仓库中执行过期清理。[备份过期清理](/zh/pb/#pb-expire)

## 构建与维护 {#build}

源码要求 Go 1.27.4。GoReleaser 从 2.20.1 升至 2.20.3，pgx 从 5.12.0 升至 5.13.0，JWT 从 5.3.1 升至 5.4.0。PIG 自身的 YAML 处理统一采用 `go.yaml.in/yaml/v4`。各命令共用 PostgreSQL 版本和平台规则、数据库系统用户与路径处理、归档解压和结构化错误处理。写出结果或计划失败时，调用方能收到错误。同一份计划可重复渲染。保存许可证时会保留其他 YAML 文档与补充配置。

测试按调用隔离环境和标志，并在乱序运行中检查包管理与命令边界。CI 和正式发布流程都会执行 `python3 bin/repo-keys.py` 核验随包证书。Make 的 `repo-copy` 和 `repo-upload` 目标共用一份 `ext/data/repo.yml` 目录。当前 `kube` 证书于 2026 年 12 月 29 日到期。上游续期后，需要随新版 PIG 分发更新的证书。[签名密钥维护](/zh/repo/#repo-key)

## 98 项扩展版本变化明细 {#extension-versions}

下表按 `id` 对齐已有条目，比较 `version` 字段。运行 `git show v1.11.0:cli/ext/assets/extension.csv` 和 `git show v1.12.0:cli/ext/assets/extension.csv` 可取得两份原始目录。各平台原生包的修订号和可用性可能不同。依赖、包名、源码和矩阵的逐项修改可查阅源码差异。[对比 v1.11.0 与 1.12.0 源码](https://github.com/pgsty/pig/compare/v1.11.0...v1.12.0)

| 扩展 | v1.11.0 目录版本 | v1.12.0 目录版本 |
|:---|:---|:---|
| `aux_mysql` | `1.5` | `2.0` |
| `biscuit` | `3.1.0` | `3.1.1` |
| `btree_gin` | `1.3` | `1.4` |
| `btree_gist` | `1.8` | `1.9` |
| `ddlx` | `0.31` | `0.32` |
| `decoderbufs` | `3.7.0` | `3.7.1` |
| `documentdb` | `1.0` | `1.2` |
| `documentdb_core` | `1.0` | `1.2` |
| `documentdb_extended_rum` | `1.0` | `1.2` |
| `edtf_postgres` | `1.3.2` | `2.0.0` |
| `fsm_core` | `1.1.0` | `1.2.0` |
| `kafgres` | `0.3.2` | `0.3.3` |
| `logerrors` | `2.1.5` | `2.1.6` |
| `macavity` | `0.2.0` | `0.2.1` |
| `mobilitydb` | `1.3.1` | `1.3.2` |
| `mobilitydb_datagen` | `1.3.1` | `1.3.2` |
| `mongo_fdw` | `5.5.3` | `5.6.0` |
| `mysql_fdw` | `2.9.3` | `2.10.0` |
| `orafce` | `4.17.1` | `4.17.3` |
| `pg_agent_gate` | `0.4.1` | `0.4.4` |
| `pg_background` | `2.0.4` | `2.0.5` |
| `pg_buffercache` | `1.6` | `1.7` |
| `pg_cardano` | `1.2.0` | `1.2.1` |
| `pg_dbms_metadata` | `1.0.0` | `1.1.0` |
| `pg_duckdb` | `1.2.0` | `1.2.2` |
| `pg_eviltransform` | `0.0.7` | `0.0.9` |
| `pg_extension_base` | `3.6` | `3.7` |
| `pg_extension_updater` | `3.6` | `3.7` |
| `pg_fts` | `1.16.0` | `1.18.1` |
| `pg_grammar_guard` | `0.4.9` | `0.4.10` |
| `pg_hint_plan` | `1.8.1` | `1.9.0` |
| `pg_improv` | `0.14.0` | `0.15.0` |
| `pg_integrity_checksums` | `2.2.0` | `2.9.2` |
| `pg_lake` | `3.6` | `3.7` |
| `pg_lake_copy` | `3.6` | `3.7` |
| `pg_lake_engine` | `3.6` | `3.7` |
| `pg_lake_iceberg` | `3.6` | `3.7` |
| `pg_lake_table` | `3.6` | `3.7` |
| `pg_later` | `0.4.0` | `0.5.0` |
| `pg_living_assertions` | `0.5.10` | `0.5.11` |
| `pg_map` | `3.6` | `3.7` |
| `pg_mentat` | `1.20.0` | `1.22.0` |
| `pg_mooncake` | `0.3.0` | `0.3.4` |
| `pg_nanotime` | `0.3.0` | `0.4.0` |
| `pg_orca` | `1.0.0` | `1.1.0` |
| `pg_parquet` | `0.5.1` | `0.6.2` |
| `pg_partman` | `5.5.0` | `5.5.1` |
| `pg_permissions` | `1.4.1` | `1.6` |
| `pg_pinyin` | `0.0.8` | `0.0.9` |
| `pg_regresql` | `2.1.0` | `2.2.1` |
| `pg_render` | `0.1.3` | `0.1.4` |
| `pg_search` | `0.26.6` | `0.27.1` |
| `pg_squeeze` | `1.9.4` | `1.9.6` |
| `pg_stat_ch` | `0.4.0` | `0.4.2` |
| `pg_stat_monitor` | `2.4.0` | `2.4.1` |
| `pg_stat_statements` | `1.12` | `1.13` |
| `pg_statecharts` | `0.1.0` | `0.2.0` |
| `pg_statecharts_dev` | `0.1.0` | `0.2.0` |
| `pg_strict` | `1.0.5` | `1.1.0` |
| `pg_tde` | `2.2.2` | `2.3.0` |
| `pg_textsearch` | `1.5.1` | `1.6.0` |
| `pg_tokenizer` | `1.1.0` | `1.3.0` |
| `pg_tre` | `4.6.2` | `4.6.6` |
| `pg_turbovec` | `2.15.0` | `2.16.4` |
| `pg_uuidv7` | `1.7.0` | `1.8.0` |
| `pg_vectorsearch` | `0.1.0` | `0.2.0` |
| `pg_when` | `0.1.10` | `0.1.11` |
| `pgactive` | `2.1.9` | `2.1.10` |
| `pgaudit` | `18.0` | `19.0` |
| `pgclone` | `4.4.2` | `4.10.0` |
| `pglite_fusion` | `0.0.7` | `0.0.8` |
| `pgmq` | `1.13.1` | `1.13.2` |
| `pgrdf` | `0.6.40` | `0.6.41` |
| `pgrouting` | `4.0.2` | `4.0.3` |
| `pgs3` | `0.1.1` | `0.1.2` |
| `pgx_ulid` | `0.2.3` | `0.3.0` |
| `pldbgapi` | `1.10` | `1.11` |
| `plpgsql_check` | `2.10` | `2.11` |
| `plr` | `8.4.8.10` | `8.4.8.12` |
| `plx` | `2.0.1` | `3.1.0` |
| `postgres_fdw` | `1.2` | `1.3` |
| `pre_prepare` | `0.9` | `0.10` |
| `provsql` | `1.13.1` | `1.14.0` |
| `rdkit` | `202609.2` | `202609.3` |
| `repmgr` | `5.5.1` | `5.5.2` |
| `semver` | `0.42.0` | `0.43.0` |
| `snowflake` | `2.6.0` | `2.6.1` |
| `spock` | `5.0.13` | `5.0.15` |
| `sslutils` | `1.4.1` | `1.4.2` |
| `supautils` | `4.0.0` | `4.0.1` |
| `timescaledb` | `2.31.0` | `2.32.1` |
| `timescaledb_toolkit` | `1.27.0` | `1.29.0` |
| `tzf` | `0.3.1` | `0.4.0` |
| `uint128` | `1.2.0` | `1.4.0` |
| `ulak` | `0.2.0` | `0.3.0` |
| `unit` | `7.10` | `7.11` |
| `vchord` | `1.3.0` | `1.5.0` |
| `vchord_bm25` | `1.1.0` | `1.3.0` |

## SHA-256 校验和 {#checksums}

```checksums
41378d3c83c537362ce7967301e6c3e5b70f805a5f1aa7791a08520cf2b9a5f0  pig-1.12.0-1.aarch64.rpm
bf39278880b38d2dd662b83b1eef2d0091f763e4cbdadf1a881c0f2c1303e505  pig-1.12.0-1.x86_64.rpm
ce209070d2ec482b2a05c4db3d927f34d0b34ccad2e29066bc9bf1b6a25dcdb3  pig-v1.12.0.darwin-amd64.tar.gz
c48c2b81dac73875a85f7ed1ff35ad59a687df0f98a5b067da8dc9361d8590f3  pig-v1.12.0.darwin-arm64.tar.gz
d835d426b8fcc050ad3309488433018f04c1c91fa604b4492ab7d4568de3b2f8  pig-v1.12.0.linux-amd64.tar.gz
636d8f3743896f16e483131d5563c46e610aeebe710a4e9e1867704bab1fe463  pig-v1.12.0.linux-arm64.tar.gz
ed0c2e45bc1781dae49616752c95b1da1e93799688069e6e9a4f93eee464e685  pig_1.12.0-1_amd64.deb
a89b8cadc63c341a83e3f701b5152ce9a9a90a7554e576d50070d36a26812840  pig_1.12.0-1_arm64.deb
```

{{< release-card >}}
