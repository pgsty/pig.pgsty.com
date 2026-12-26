---
title: "PostgreSQL 19 生命周期窗口与默认大版本解耦"
linkTitle: "PostgreSQL 19 生命周期"
date: 2026-11-21
lastmod: 2026-12-26
description: "PostgreSQL 19 如何先进入活跃支持窗口、再成为默认大版本，以及如何显式选择历史版本。"
tags: [ext, repo, build, sty]
weight: 98
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-11-21<br>
> **状态：** 已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。 Mimus 包别名与同大版本实例控制已随 [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0) 发布。<br>
> **保留 PG 19 模板中的 TimescaleDB：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布。<br>
> **平台默认值、内核选择与旧目录处理** 已于 2026-12-26 随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。<br>
> **当前参考：** [`pig ext`](/zh/ext/)、[`pig repo`](/zh/repo/)、[`pig build`](/zh/build/)、[`pig sty`](/zh/sty/)、[`pig pg tune`](/zh/pg/#pg-tune)<br>
> **范围：** PostgreSQL 活跃大版本窗口、默认主版本选择、历史退役版本的显式操作、软件源模块、构建工具集、Pigsty 配置模板改写，以及按版本裁剪的调优参数。

## 决策 {#decision}

将 PostgreSQL 19 从 Beta 转为活跃支持窗口（`19, 18, 17, 16, 15`），并将已停止维护（EOL）的
PostgreSQL 14 移出活跃生命周期默认值、可用性矩阵展示、内置软件源模块、默认构建依赖与 Pigsty
配置模板候选。

推荐默认大版本与最新活跃大版本独立选择。19 进入活跃窗口时，[最初的实现](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f)仍以 18 为默认值。
当前默认值随 [Pigsty 的变更](https://github.com/pgsty/pigsty/commit/fa669f2d6f2023b57bf404e8776375ed0d57ddfb)调整为 19。EL 8 没有 PGDG 19 软件包，Babelfish 19 尚处于 alpha 阶段，因此两者均默认选择 18。

保留已退役大版本（`10–14`）的显式软件包安装、扩展管理、本地实例探测与核心包误删保护。退役大版本的动态分类别名需要定制或历史目录仍保留对应声明。内嵌 EL 软件源目录已移除 `pgdg14`。

## 背景 {#context}

在 [`v1.11.0`](https://github.com/pgsty/pig/releases/tag/v1.11.0)（提交
[`365bf12`](https://github.com/pgsty/pig/commit/365bf1282fdb)）中，PIG 将 `18, 17, 16, 15, 14`
定义为活跃稳定版本，将 `19` 定义为 Beta 目标，且多处子系统将隐式默认版本直接绑定在
`PostgresLatestMajorVersion()` 上：

- `pig install`、`pig ext add/rm/update/import` 与不带版本号的 `pgsql-<category>` 别名之所以默认落到
  `18`，仅仅因为当时 `19` 尚未进入活跃版本切片。
- `pig sty conf -v 19` 会自动向仓库模块列表注入 `beta` 并给出 Beta 提示。
- `cli/repo/assets/repo.yml` 仍将 PG 19 指向 `testing` 仓库，同时包含已 EOL 的 `pgdg14` 与
  `pgdg14-nonfree`；而上游 PGDG 仅在 RHEL 9 与 10 上发布了正式的 `yum/19` 仓库（PostgreSQL 19
  不再支持 RHEL 8 与 Debian 11）。
- `pig pg tune` 对所有 `pgVersion >= 18` 输出 `io_workers`，但 PostgreSQL 19 已移除静态的
  `io_workers`，改用动态的 `io_min_workers` 与 `io_max_workers`。

如果只把 `19` 放进活跃列表而不解耦默认版本、不裁剪 `el8` 构建包与 `io_workers`，就会让省略版本的安装
静默切换到 PostgreSQL 19，导致 EL 8 上的 `pig build tool` 请求不存在的 RPM 包，并为 PostgreSQL 19
输出已废弃的参数。

## 考虑过的方案 {#alternatives}

- **立即将默认主版本切换为 PostgreSQL 19。** 否决，因为在 PostgreSQL 19 发布初期，大量第三方扩展配方与
  Pigsty 生产配置模板仍以 PostgreSQL 18 作为默认基线。
- **在活跃窗口与 `pgdg` 模块中继续保留 PostgreSQL 14。** 否决，因为 PostgreSQL 14 在上游已正式 EOL；
  继续保留在新主机的默认仓库与构建依赖中会带来无谓的元数据同步和开发包安装开销。
- **彻底移除别名生成与 `-v` 解析中的 `10–14` 支持。** 否决，因为仍在运维存量 PostgreSQL 14（或更早版本）
  主机的用户在主机已配置兼容软件源或本地已有实例时，仍需要 `pig ext`、`pig pg`、`pg14*` 别名和核心包卸载保护。
- **直接删除 `beta` 仓库模块与 `--beta` 命令行标志，或在 PG 20 Beta1 前将其留空。** 否决，因为上游 PGDG 已在
  EL 9/10 发布 `yum/testing/20` 仓库并在 Debian 12/13 与 Ubuntu 22/24/26 的 `pgdg-testing` 开放 `20` 组件；
  直接将 opt-in Beta 目标推进至 PostgreSQL 20，既可立即支持 PG 20 测试构建、仓库与配置，又能在不支持的 `el8` 与 `d11`
  上安全保持为空模块。

## 契约 {#contract}

PGDG 软件包在 EL 9 系列的最低次版本为 9.7，在 EL 10 系列为 10.1，对应 OpenSSL 3.5。在活跃的 PostgreSQL 大版本范围内，PIG 按名称选择 contrib 模块所属的服务端包或 contrib 包之前，会核对目录中声明的适用大版本。[最初的缓存规则](https://github.com/pgsty/pig/commit/cf56d6ca971835b78b2bbcc45bb311270ccbbc74)覆盖 v1.11.0。现在 PIG 按 SHA-256 比对 v1.11.0 至 v1.14.1 的官方快照，读取默认缓存和并发校验镜像响应时都会跳过完全匹配的旧快照。文件时间或记录数无法可靠区分旧快照和用户定制。显式路径与定制缓存仍优先。所有响应都未通过校验时保留原文件。

- **版本分层与平台边界（`internal/pgver`，于 `4f163cf3c276d2c3f65ebd253c4b36931c0f00f1` 自 `cli/ext` 收拢）：**
  - `ActiveMajors` 为 `[19, 18, 17, 16, 15]`。
  - `DefaultMajor` 为 `19`。`BetaMajor` 为 `20`（PG 20 testing/devel）。
  - `LegacyMajors` 为 `[14, 13, 12, 11, 10]`。
  - 通过 `SupportsOS(osCode, ver)` 统一封装 OS × PostgreSQL 兼容边界（`el8` 与 `d11` 上限为 PG 18，
    `el7` 上限为 PG 15），在 `cli/ext`、`cli/build` 与 `cli/sty` 间共享。
- **隐式默认值与显式目标：**
  - 新装主机上的通用软件包、PGTDE、不带版本号的 `pgsql-<category>` 别名及 `pig pg tune` 通常回退到 19，EL 8 回退到 18。调优时保留探测到的实例大版本。
  - 在 EL 8 上，或请求包含 Babelfish 及其内置扩展时，自动选择的包版本最高为 18。同一批未固定版本的包共用一个大版本。显式指定 `-v` 或 `-p` 后，仍按所选版本检查可用性。若上限会改变探测到的大版本，`ext rm` 和 `ext update` 要求显式指定目标。
  - 本地 `DetectPostgres()` 实例发现仍按最高已安装版本兜底（例如多版本并存且均不在 `PATH` 中时优先识别已安装的
    PostgreSQL 19），同时继续扫描 `10–14` 安装路径。
  - 带版本号的静态别名（`pg10*`–`pg20*`）、动态分类别名（`pg10-<cate>`–`pg20-<cate>`）与受保护包卸载检查覆盖全部已知大版本（`10–20`），其中 Beta 目标 `pg20-<cate>` 借用 PG 19 的 PGDG 来源矩阵。
- **扩展目录与可用性矩阵（`cli/ext`）：**
  - 内嵌 `extension.csv` 先于 `2026-11-24` 刷新至 627 条快照（纳入 PostgreSQL 19 contrib 模块 `pg_plan_advice` 与 `pg_stash_advice`），随后在 `8237d8974a9aff97092fe670b00d0ca92ab30a2b` 进一步更新至 **632 个条目**（`525` 个独立软件包、`462` 个非 contrib 矩阵包族），并刷新 PostgreSQL 15–19 原生可用性矩阵（`33,475` 可用、`0` 缺失、`3,485` 不适用单元）。
  - `pig ext avail` 的文本与结构化输出严格限定在活跃的 `15–19` 窗口（8 个发行版版本 × 2 种架构 × 5 个活跃大版本 = `80` 个单元）。单扩展矩阵将 `PkgNA`（`N`）渲染为弱化的 `n/a`（区别于留空的 `M` 缺包单元），全局 `pig ext avail` 展示操作系统支持的活跃大版本，也展示当前架构上有包的独立内核版本。在 EL 8 上，IvorySQL 6.0 会增加 PG 19 列。
  - 活跃版本（`15–19`）严格按目标平台与架构的原生矩阵单元判定。
    已退役版本（`10–14`）继续支持显式包名安装、静态别名（`pg14*`）与受保护包卸载检查，动态分类别名在目录保留 `rpm_pg`/`deb_pg` 声明时按非 fork 条目回退解析（刷新后的 PG 15–19 目录不再声明 PG 14）。
- **软件仓库（`cli/repo`）：**
  - 新增面向 EL 9 与 EL 10（`x86_64`、`aarch64`）的 `pgdg19`（含 `default`、`china`、`europe` 镜像）；
    模块成员按当前 OS/架构过滤，使 EL 9/10 的 `pgdg` 包含 `pgdg-common` 与 `pgdg19`–`pgdg15`，EL 8 的
    `pgdg` 省略 `pgdg19`，EL 7 的 `pgdg` 仅包含 `pgdg-common` 与 `pgdg15`。
  - 移除 `pgdg14`、`pgdg14-nonfree` 与 `pgdg19-beta`；统一为 `pgdg15-nonfree` 至
    `pgdg18-nonfree` 配置 `skip_if_unavailable=1`。
  - 将 `beta` 模块推进至 PostgreSQL 20 测试源：`pgdg20-beta`（`yum/testing/20`，EL 9/10、`x86_64`/`aarch64`，启用 `module_hotfixes=1`）
    与 `pgdg-beta`（`${distro_codename}-pgdg-testing main 20`，Debian 12/13 与 Ubuntu 22/24/26、`x86_64`/`aarch64`）。
    在不支持 PG 20 测试源的 `el8`、`el7` 与 `d11` 上，`beta` 保持为空兼容模块（`[]`），添加时不生成空的仓库配置文件、不记录虚假文件路径、`pig repo info beta`
    返回干净的空结果，且不影响替换失败后的回滚；若整套替换（`pig repo set`）仅指定了空模块，则在备份移除既有仓库前直接拒绝。
- **构建与 Pigsty 配置（`cli/build`、`cli/sty`、`cmd`）：**
  - `pig build tool` 在 EL 9/10 上安装 `15–19` 的 server/devel 包，在 EL 8 上安装 `15–18`（并为 EL 8/9/10
    统一提供 `openssl-devel`），未来 Beta 包同样受 `pgver.SupportsOS` 约束。
  - `pig build pgrx` 默认版本升级至 `cargo-pgrx 0.20.1`，按 `CARGO_HOME`、`~/.cargo/bin/cargo` 与 `PATH`
    查找 Cargo，校验 OS 兼容的 `--pg` 版本，并在 Linux 缺少对应 `pg_config` 或未探测到任何受支持 PG 时快速失败。
  - `pig build dep`、`pig build ext` 与 `pig build pkg` 按 OS 兼容边界校验 `--pg`，在 EL 上按 OS 自动选择兼容的
    `rpm_pg` 默认版本（例如在 `el8` 上选 PG 18），当扩展无任何受支持的目标版本时直接失败而非空跑通过，在 Debian/Ubuntu
    显式传入 `--pg` 时向 `make` 传递 `PG_VERSIONS` / `PG_SUPPORTED_VERSIONS`（单版本附加 `PG_MAJOR` / `PG_CONFIG`），
    并将 `libpgfeutils` 源码映射更新至 PG 15–19（`15.20`–`19.0`）。
  - OpenHalo 下载源码、读取构建依赖和运行 Make 都使用 PG19 配方。
    安装别名 `openhalo` 和 `openhalodb` 指向 `openhalodb-19`。已退役的 `openhalo19`、`openhalo-19` 会被拒绝。
    `aux_mysql` 由内核包提供，卸载保护会拦截 `ext rm aux_mysql`。
    [OpenHalo 19.0.0 上游发布](https://github.com/pgsty/openhalo/releases/tag/v19.0.0) ·
    [构建参考](/zh/build/#openhalo) · [卸载约定](/zh/ext/#ext-rm)
  - 2026-12-11 确定了 Mimus 19 的包组约定。`mimus` 选中内核和 contrib，`mimus-extra` 选中独立打包的全部 17 个 Mimus 扩展，包括实例暂时用不到的扩展。PIG 安装、离线导入和 Pigsty 模板共用这两个别名，RPM 和 DEB 的全量安装都能得到相同的组件。[Mimus 包别名](/zh/ext/#mimus)
  - 同一主机装有两个同大版本的内核时，`PG_VERSION` 只标识大版本。操作实例前，先将 `postmaster.opts` 记录的服务端路径与已发现的安装匹配，再调用对应的服务端工具。路径无法匹配时由操作员选择。[实例控制](/zh/pg/#service-control-commands)
  - `pig build repo --beta`、`pig build tool --beta` 与 `pig build pgrx --beta` 在受支持平台（EL 9/10、Debian 12/13、Ubuntu 22/24/26）
    指向 PostgreSQL 20 测试/Beta 目标，并在 `el8` 与 `d11` 上安全跳过。
  - `pig sty conf` 未显式指定大版本时沿用本地模板的声明。`--pg 19` 无需测试仓库。允许 `--pg 20` 的模板会添加 `beta` 并发出提示。控制机和目标机的操作系统可能不同，因此在 EL 8 上选择不受支持的版本时会发出警告。`app/discourse` 要求 18，`app/insforge` 和 `app/keycloak` 最高支持 18。`demo/wool` 仅在 `pg-meta` 固定大版本时，直接修改该组内的版本。
  - [早期的 Citus 调整](https://github.com/pgsty/pig/commit/091fd715294251721640a411213a69324051c679) 保留了对 TimescaleDB 的临时处理。Pigsty 的 [RPM](https://github.com/pgsty/pigsty/blob/02fb386dbc8a918d16ceb3948a23cb08de93edac/roles/node_id/vars/el9.x86_64.yml) 和 [DEB](https://github.com/pgsty/pigsty/blob/02fb386dbc8a918d16ceb3948a23cb08de93edac/roles/node_id/vars/d12.x86_64.yml) 包映射现已包含两者的 PG 19 包。选择 19 时，[PIG 会保留](https://github.com/pgsty/pig/commit/faa8d09393025028043b86f5a2d917791647548a)模板中的软件包声明、预加载库和数据库扩展。`pgsql-time` 和 `pgsql-olap` 等通用别名保持原样，`pg18-time` 等带版本号的别名按常规规则改写。模板默认版本保持不变，`vibe` 对 Apache AGE 的依赖等[模板约束](/zh/sty/#structural-mutations) 仍然生效。
  - [早期映射](https://github.com/pgsty/pig/commit/daee3b2d44fd52f43e4e531ef8c8123324123c15)为 IvorySQL 19 只选择内核包。当前 [RPM](https://github.com/pgsty/rpm/blob/0441a381d9f139c607150d25ec3d3d15807efa66/rpmbuild/SPECS/ivorysql-contrib.spec) 与 [DEB](https://github.com/pgsty/deb/blob/99f3b7105a76ab1caa7bdcf202c8ebcd9889b664/debbuild/ivorysql-contrib/versions.mk) 配方分别为 18、19 提供独立的 contrib 包。包名、源码包前缀和 Make 目标统一使用 `ivorysql-<大版本>-contrib`，确保三者选中同一大版本。[构建](/zh/build/#versioned-kernels)默认选择 19，EL 8 默认选 18。EL 8 的 IvorySQL 19 只提供内核，因此 `ivorysql -v 19` 在该平台只选内核包。Babelfish 下载源码、准备依赖、构建时均默认选择 18。[pgEdge 和 Babelfish](https://github.com/pgsty/pig/commit/a20f0e42ba956c6f9584cd5e257cfeb2e160eaca) 可显式选择 19。

- **参数调优（`cli/postgres`）：**
  - `pig pg tune` 仅在 `pgVersion == 18` 时输出 `io_workers`，PostgreSQL 19+ 不再输出该参数。

## 影响 {#impact}

EL 9/10、Debian 12/13 与 Ubuntu 22.04/24.04/26.04 环境无需任何 Beta 标志即可直接使用 PostgreSQL 19
的软件源、扩展包、构建工具链与 Pigsty 配置生成。已有 Pigsty 项目可固定其他大版本。使用默认版本为 19 的 Pigsty 模板部署 EL 8 时，请显式选择 `--pg 18`。控制机操作系统不决定清单的目标版本。
存量 PostgreSQL 14 主机在保留自身软件源时仍可通过显式命令与别名运维，而新初始化主机不再拉取已 EOL
的 PostgreSQL 14 仓库定义。

两地镜像需同步发布供 `pig repo reload` 和 `pig ext reload` 使用的配套目录。刷新成功会覆盖本地修改。对于仍指向旧 Percona 系统包或仅含 PG 18 的 2.2.x 源码包的 Pigsty 历史目录，PIG 从内嵌条目读取 `pg_tde` 的包名、可用性矩阵和源码清单。磁盘上的缓存保留原始内容。

## 验证与演进 {#verification}

截至 2026-11-24 的生命周期与目录变更位于 PIG 提交
[`b36d683`](https://github.com/pgsty/pig/commit/b36d683585c3)、
[`461339c`](https://github.com/pgsty/pig/commit/461339ceb7a6)、
[`a7061b1`](https://github.com/pgsty/pig/commit/a7061b14ef0e)、
[`52847f4`](https://github.com/pgsty/pig/commit/52847f47155b)、
[`ba77eac`](https://github.com/pgsty/pig/commit/ba77eacc1f3e)、
[`9d16584`](https://github.com/pgsty/pig/commit/9d16584eda9f) 与
[`9bf3093`](https://github.com/pgsty/pig/commit/9bf3093f8e10)，已在本地完成以下验证：

- `git diff --check`、`go vet ./...`、`go mod verify`、`make gr-check`、`actionlint` 与 `govulncheck ./...`
- `go test -shuffle=on -count=1 ./...`（全部 26 个包通过）
- `go test -race -shuffle=on -count=1 ./cli/ext ./cli/repo ./cli/build ./cli/sty ./cli/postgres`
  以及 CI 同款 `./cmd` 竞态回归（两组 CI shuffle 种子各跑 3 轮）
- `staticcheck ./...`、`golangci-lint run --enable-only gocognit,gocyclo --tests=false` 与 `deadcode ./...`
- `make docs-check`（完整 Hugo 构建、`bin/check_markdown.py`、`bin/check_design.py` 与 `bin/check_internal_links.py`）

2026-11-25，PIG 提交 `e85d512d97dc244f846a18266bc4cd62c07233f0`
通过了 `go test ./cli/build ./cli/ext -run 'OpenHalo|RemovalSafety'`。
在 EL 9 和 Debian 12 容器内用 `pig build spec` 展开本地配方包，以 `make -n` 验证了 PG19 目标可用，同时确认旧版目标会被拒绝。

分别运行 `pig sty conf rich -s -O rich-default.yml` 和 `pig sty conf rich --pg 19 -s -O rich-19.yml`，核对两份清单的大版本分别为 18 和 19，且都声明了 TimescaleDB 的安装包、预加载库和数据库扩展。用 `ha/citus` 同样核对 Citus。使用 `demo/kernel` 时省略 `--pg`，检查 PG 19 集群的 Citus 声明。

对 Pigsty 提交 `d71d9de` 的全部 54 个模板指定 `-v 19`，46 份生成的 Inventory 通过了 Ansible 校验，8 个不支持 PG 19 的内核模板以退出码 2 结束。PIG 的实现与测试见本地修订 `7e83badf515b`。 [验收用的 Pigsty 模板](https://github.com/pgsty/pigsty/tree/d71d9de86bf63aa4aa2886baeb542af66dbdfba6/conf)

后续当 PostgreSQL 20 正式发布时，将 `pgver.ActiveMajors` 推进至 `[20, 19, 18, 17, 16]`，并将
`pgver.BetaMajor` 与 `beta` 仓库顺移至 PostgreSQL 21 testing。

2026-12-03 用 PIG 本地修订 `c566ce921107` 的快照包，在 Debian 12 和 Rocky Linux 9（均为 arm64）上从源码构建了 PGTDE 18 和 19。先用 `pig build spec -f` 获取配方，再分别以 18、19 为 `N` 执行 `pig build get pgtde-N` 和 `pig build pkg pgtde --pg N`。DEB 配方与修订 `0d776c31` 一致，RPM 配方与 `268341b7` 一致。两个平台都逐项核对了源码的 SHA-256，PG 18 的 12 项和 PG 19 的 14 项全部匹配。[构建参考](/zh/build/#versioned-kernels)

在 arm64 上，将每次构建出的包放入本地仓库。在同样两个发行版的 x86_64 环境中，直接从 Pigsty 公开仓库安装成品包。八组验收中，`pig install -v N pgtde` 的预览和实际安装都选中了内核和 contrib，`CREATE EXTENSION pg_tde` 均成功。Percona Server 18.7.1 的扩展版本为 2.2，19.0.1 为 2.3。写入一行数据、执行检查点并重启后，八个实例都读回了原值，`pg_tde_is_encrypted` 对表和主键索引均返回真。

在断网的 Debian 12 arm64 容器里，用本地修订 `91aafbff3888` 逐一读取 PIG v0.7.0、v1.0.0、v1.4.0、v1.6.0、v1.11.0 原版目录。每份目录下，`pig ext add pg_tde --plan` 都能选中指定的 18 或 19 内核，`pig install pgtde --plan` 会加上对应的 contrib，`pig ext rm pg_tde --plan` 会报告受保护的内核。`pig build get pgtde-18` 与 `pig build get pgtde-19` 分别选中了各自的缓存清单与源码文件。

2026-12-11 核对了两个 PGSTY 公共镜像的 PGSQL 索引。在支持的 14 种操作系统与架构组合上，两个镜像均列出了内核、contrib 和全部 17 个 Mimus 扩展。Debian 13 arm64 已从公共仓库实际安装全部 19 个运行包。[PIG 实现](https://github.com/pgsty/pig/commit/ce71a981f6e7e20be65543e6d15fa4dbb3ade166) · [RPM 配方](https://github.com/pgsty/rpm/blob/a0ffc0054b7edf87783b699dba71f5b443c59041/rpmbuild/SPECS/mimus/README.md) · [DEB 配方](https://github.com/pgsty/deb/tree/21bb02e3c654bc0022038226894c2ef93dd6cfef/debbuild/mimus/components)

2026-12-26 核对软件包元数据，14 个系统与架构组合提供 `ivorysql-19-contrib`，全部 16 个组合都提供 `ivorysql-18-contrib`。EL 8 的 PG 19 只提供内核。Debian 13 和 EL 9（arm64）测试使用缓存源码，记录了两个大版本的依赖安装命令和 Make 目标。

## 当前状态 {#status}

2026-12-26 在 EL 8、EL 9、Debian 13 的 amd64 和 arm64 环境中载入 v1.14.1 缓存，再从双镜像刷新。内嵌目录与刷新后的目录均可解析 `kyber`。上述默认值与缓存检查随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。

PIG v1.12.0 内嵌目录有 632 条记录，活跃大版本为 PG 15–19。v1.11.0 的目录有 625 条。 [v1.12.0 源码](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [v1.11.0 正式版](https://github.com/pgsty/pig/releases/tag/v1.11.0)

2026-12-03 分别下载两个端点的 CSV，去掉表头后计数，并对原始文件计算 SHA-256。中国镜像返回 632 条，与内嵌快照 `1b81ee63a58a002c432fe51bf1224ab7b546b3d2` 相同（`a49820db750156c1c8e7ad7882e2025e8d6f23219c111e03f5a6c620d212bd2d`）。其矩阵含 33,475 个可用、20 个缺失、3,465 个不适用单元。全球镜像返回 628 条（`8637a92514925dc20c7996265acfc2c8f73ab39fd587900d3abec81c65132996`）。[中国镜像目录](https://repo.pigsty.cc/ext/data/extension.csv) · [全球镜像目录](https://repo.pigsty.io/ext/data/extension.csv)
