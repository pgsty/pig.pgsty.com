---
title: "pig v1.12.2"
linkTitle: "v1.12.2"
date: 2026-12-09
description: "支持生成 PG 19 的 Citus 配置、在 EL 8 上选择 IvorySQL 19，更新 Pigsty 软件包组和七个扩展版本。"
tags: [catalog, repo, sty, build]
weight: -4
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.12.2
---

PIG v1.12.2 支持生成 PostgreSQL 19 的 Citus 集群配置，也能在 EL 8 上选择 IvorySQL 19 软件包。内置目录同步了 Pigsty 使用的软件包组，并为 EL 9 和 EL 10 的 x86_64 主机补上 PGDG 19 non-free 仓库。[查看自 v1.12.1 以来的全部改动](https://github.com/pgsty/pig/compare/v1.12.1...v1.12.2)

## Pigsty 配置生成 {#templates}

执行 `pig sty conf ha/citus -v 19` 时，生成的 Inventory 会保留 Citus 软件包、预加载库和数据库扩展声明。生成 PG 19 配置时仍会移除可选的 TimescaleDB 软件包及相关声明。要查询仓库实际提供哪些包，可以运行 `pig ext avail`。

显式传入 `-v` 时，PIG 会先检查模板支持的 PostgreSQL 大版本，再选择 IP 地址、执行 SSH 和 sudo 预检。各模板接受的版本如下：

| 模板 | 可指定的 PostgreSQL 大版本 |
|:---|:---|
| `fat`、`rich`、`vibe`、`docker`、`supabase`、`app/supa`、`fork/pgsql`、`demo/demo`、`demo/saas` | 15–18 |
| `ha/citus`、`build/oss` | 15–19 |
| `app/jumpserver` | 16–19 |
| `pg19` | 19 |
| `demo/kernel` | 省略 `-v`，各集群分别指定大版本。 |

如果本机的 IvorySQL 模板声明了 PG 19，也可以用 `-v 18` 选择 PG 18 软件包组。[Pigsty 配置参考](/zh/sty/)

## 内核安装与构建 {#kernels}

- `pig install ivorysql18` 选择 `ivorysql-18` 和单独的 `ivorysql-18-contrib`。`pig install ivorysql19` 只需安装已包含 contrib 的 `ivorysql-19`。不带版本号的 `ivorysql` 别名按选定的 PostgreSQL 大版本展开。
- 在 EL 8 的 x86_64 和 aarch64 主机上，`pig ext avail` 可以列出 IvorySQL 19。EL 8 的标准 PostgreSQL 软件包仍以 PG 18 为上限。可以先运行 `pig install ivorysql19 --plan` 查看将要安装的软件包。
- `pig build get ivorysql` 默认选择 PG 19 对应的 IvorySQL 6.0 源码。PG 15、16、17、18 的版本化构建目标分别选择 IvorySQL 2.3、3.4、4.6、5.6。构建 PG 19 版本的 Babelfish 和 pgEdge 时，可以分别指定 `babelfish-19`（7.0.0 alpha1）和 `pgedge-19`。[构建参考](/zh/build/)

## 仓库与软件包组 {#packages}

EL 9 和 EL 10 的 x86_64 主机可以通过 `extra` 模块启用 `pgdg19-nonfree`。用 `pig repo info pgdg19-nonfree` 查看仓库定义，执行 `pig repo add extra -u` 启用模块并刷新包管理器缓存。[仓库参考](/zh/repo/)

Pigsty Inventory 中的 `node-package1`、`node-package2`、`node-package3`、`infra-package`、`infra-addons`、`extra-modules` 和 `pgsql-utility` 现在都可直接用作 PIG 软件包别名。通用节点包组加入 `wg`，通用基础设施包组把 Certbot 及其 nginx 插件换成 `lego`。EL 7 沿用独立的包列表。`openbao` 和 `kes` 从 `infra` 移到 `infra-extra`。升级前可运行 `pig install node infra-package --plan` 查看当前主机会安装哪些包。

## 扩展目录 {#catalog}

对比 `v1.12.1` 和 `v1.12.2` 的内置文件 `cli/ext/assets/extension.csv`，两个版本收录的 632 个扩展名称和 ID 完全相同。按 ID 比对，有 30 条记录发生变化，其中 7 条更新了 `version` 字段。下表单列 RPM 和 DEB 包版本存在差异的情形。[v1.12.2 扩展目录](https://github.com/pgsty/pig/blob/v1.12.2/cli/ext/assets/extension.csv)

| 扩展 | v1.12.1 | v1.12.2 | 软件包说明 |
|:---|:---|:---|:---|
| `db2_fdw` | 18.2.0 | 19.0.0 | 新增 PG 19 RPM 支持，需安装 IBM Db2 客户端。 |
| `edtf_postgres` | 2.0.0 | 2.0.1 | RPM 和 DEB 均为 2.0.1。 |
| `pg_search` | 0.27.1 | 0.28.0 | 新增 PG 19 支持，移除 pgvector 依赖，保留 OpenBLAS 依赖。 |
| `pg_turbovec` | 2.17.0 | 2.17.1 | RPM 和 DEB 均为 2.17.1。 |
| `plpgsql_check` | 2.11 | 2.12 | RPM 为 2.12.1，DEB 为 2.11.1。 |
| `redis_fdw` | 2.0 | 2.1 | RPM 和 DEB 包版本均为 3.0.0。 |
| `vector`（pgvector） | 0.8.7 | 1.0.0 | RPM 为 1.0.0，DEB 为 0.8.7。 |

## 从 v1.12.1 升级 {#upgrade}

Linux 主机可执行 `sudo pig update -v 1.12.2`，再用 `pig version` 核对版本。如果使用缓存目录，先备份对 `~/.pig/extension.csv` 和 `~/.pig/repo.yml` 的本地修改。要刷新目录，以使用对应缓存的账户分别运行 `pig ext reload` 和 `pig repo reload`。这两个命令会覆盖各自的缓存文件。[安装说明](/zh/install/) · [扩展目录](/zh/ext/#ext-reload) · [仓库目录](/zh/repo/#repo-reload)

源码构建需要 Go 1.27.5，发布构建使用 GoReleaser 2.20.5。Debian 13 Dockerfile 默认从软件仓库下载 1.12.2 的 DEB 包。要使用其他已发布版本，可在构建镜像时传入 `--build-arg PIG_VERSION=<version>`。

## SHA-256 校验和 {#checksums}

```checksums
0f78caba50bb930a7973132d4005f6901fd04ce7ae291a386859358591ea28f3  pig-1.12.2-1.aarch64.rpm
040e2bcb65b68c16135c114bb4a56ac91b6dead9c10e95729f244266664a5e17  pig-1.12.2-1.x86_64.rpm
86b8cb6263a791f07d3e048924873f1770b9a7c65e23ce8f7acf56fe6c99b9db  pig-v1.12.2.darwin-amd64.tar.gz
1639e7052861a5e8de317627639620ab037b5e7f4b061c381ac6c6e6507410b7  pig-v1.12.2.darwin-arm64.tar.gz
701c452c94339d00f6d2571650b259f8b4f3b0b366556166a2ce779bd036aebe  pig-v1.12.2.linux-amd64.tar.gz
a69109e0c2774be82351b6a8e59b5697b3b636a81d050f3174dc4163d977718d  pig-v1.12.2.linux-arm64.tar.gz
490a08727aa82f6d73075d9bb8c51f248eaa75881d914bb21a6e8e49359926ce  pig_1.12.2-1_amd64.deb
58ce39765223dee5a30729e45246e8e2d8e6959f8f20742e6022e655ad85bc77  pig_1.12.2-1_arm64.deb
```

[下载 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.12.2/checksums.txt)

{{< release-card >}}
