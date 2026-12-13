---
title: "pig build"
description: "用 Pigsty 仓库背后的同一套构建配方，从源码构建 PostgreSQL 扩展的 RPM 与 DEB 包"
weight: 130
icon: fas fa-hammer
categories: [参考]
tags: [build, ext]
---

要把 PostgreSQL 扩展编成 RPM 或 DEB，可在构建机上用 `pig build`（别名 `b`）。配方、源码包和 PostgreSQL 开发文件需要与目标相匹配。仓库中已有成品时，直接用 [pig ext add](/zh/ext/#ext-add) 安装。

## 快速上手 {#quick-start}

在 EL、Debian 或 Ubuntu 构建机上，先确认软件源可用。需要替换现有仓库配置时才运行 `pig build repo`。请用构建目录的属主账号准备配方、下载源码并构建。

```bash
pig build tool                   # 安装编译器、打包工具和 PostgreSQL 头文件
pig build spec                   # 准备配方与工作目录
```

```bash
pig build pkg citus --pg 18      # 下载源码、安装依赖，为 PG 18 构建
```

在 `~/ext/pkg/` 中查看成品，RPM 可能位于按架构命名的子目录。也可以分步执行，只重试出错的环节。

## 构建环境 {#build-infrastructure}

### 目录结构 {#directory-layout}

```filetree {title="PIG 构建目录"}
- ~/ext/
  - pkg/   {open=false}
  - src/   {open=false}
  - log/   {open=false}
  - tmp/   {open=false}
- ~/rpmbuild/
  - RPMS -> ~/ext/pkg
  - SOURCES -> ~/ext/src
  - SPECS/   {open=false}
  - BUILD/   {open=false}
  - BUILDROOT/   {open=false}
  - SRPMS/   {open=false}
- ~/debbuild/
  - DEBS -> ~/ext/pkg
  - SOURCES -> ~/ext/src
  - SPECS/   {open=false}
  - BUILD/   {open=false}
```

`~/ext/src` 保存源码包，`~/ext/pkg` 保存构建产物，`~/ext/log` 保存日志。平台构建树中的 `SOURCES` 与产物目录都链接到 `~/ext`。

## build spec {#build-spec}

`pig build spec` 下载当前平台的配方压缩包，建立目录并用 `rsync` 同步配方。再次执行会复用已下载的压缩包。修改过的同名配方可能被覆盖。

```bash
pig build spec -f                # 重新下载配方
pig build spec -m                # 优先从国内镜像下载
```

## build repo {#build-repo}

`pig build repo` 会备份已有仓库配置，写入系统、PGDG 和 Pigsty 仓库，再刷新索引。构建所需的源已经启用时可以跳过。[仓库替换与恢复](/zh/repo/#repo-set)

```bash
pig build repo -m                # 使用本版的镜像地址
pig build repo --beta            # 同时启用 PG 19 beta 仓库
```

## build tool {#build-tool}

`pig build tool` 安装编译器、公共依赖库和系统打包工具。EL 使用 RPM 开发工具和 PGDG 头文件，Debian 和 Ubuntu 使用 Debhelper、`devscripts` 及 PostgreSQL 开发包。

```bash
pig build tool full              # 安装默认的完整工具集
pig build tool mini              # 跳过 PostgreSQL 和 PGDG 软件包
pig build tool --beta            # 加装 PG 19 beta 开发文件
```

默认工具集使用 PG 14–18 稳定版。`--beta` 显式加入 PG 19 beta 的开发依赖，mini 模式仍然略过 PostgreSQL 软件包。

## build rust {#build-rust}

构建 Rust 扩展前，以构建用户运行 `pig build rust`。命令使用 rustup，已有 `~/.cargo/bin/cargo` 时默认跳过安装。需要重装可加 `-y`。

```bash
pig build rust -m                # 为 rustup 和 Cargo 选择 rsproxy.cn 镜像
```

## build pgrx {#build-pgrx}

`pig build pgrx` 默认安装 cargo-pgrx 0.19.2，并对接本机的 PostgreSQL 安装。先装 Rust 和提供 `pg_config` 的开发包。`-v` 选 pgrx 版本，`--pg` 选 PostgreSQL 主版本。

```bash
pig build pgrx -v 0.19.2 --pg 18,17 # 为所选的两个 PostgreSQL 安装初始化 pgrx
pig build pgrx --pg init         # 运行不带 PG 参数的 cargo pgrx init
```

## build get {#build-get}

用扩展名、包别名或源码文件名下载到 `~/ext/src`。批量下载时列出各个名称，已有文件需要重下时加 `-f`。

```bash
pig build get citus pgvector     # 下载两个包的源码
pig build get citus -f           # 重新下载缓存中的源码
pig build get citus -m           # 优先从国内镜像下载
```

源码别名可以展开为多个归档。例如 `pig build get pgedge` 同时获取该配方使用的 PostgreSQL 与 Spock 源码。

### OpenHalo 内核 {#openhalo}

内置目录中的 `aux_mysql` 随 OpenHalo 内核一起打包。构建命令把 `openhalo` 解析为 `openhalodb` 配方，RPM 依赖默认取 PG14。源码包为 `openhalodb-1.0.tar.gz`。

```bash
pig build pkg openhalo           # 获取源码、安装依赖并调用 openhalodb 配方
pig ext add openhalodb -v 14     # 或从已配置的仓库安装 PG14 成品包
```

## build dep {#build-dep}

按一个或多个配方安装构建依赖。请先准备配方和软件源。EL 以 RPM spec 中的构建要求为准，Debian 和 Ubuntu 从 Debian control 文件中解析软件包。

```bash
pig build dep citus              # 安装 Citus 的依赖
pig build dep citus --pg 17      # 选择 PG 17 的开发依赖
```

## build ext {#build-ext}

源码和依赖准备好后即可编译。把配方中的构建目标作为参数传入。

```bash
pig build ext citus              # 编译指定的配方
pig build ext citus --pg 18      # 只为 PG 18 构建
pig build ext citus --nodbg      # 跳过自动生成的调试包
```

省略 `--pg` 时，构建器按扩展元数据选择目标，Debian 上已安装的 PG 主版本也会影响选择。安装前请从日志和成品文件名核对目标主版本。

有编译产物的配方通常会生成 RPM debuginfo/debugsource 或 DEB dbgsym 包，纯 SQL 配方可能没有可拆分的符号。`--nodbg` 可关闭自动调试包。旧的 `--symbol`（`-s`）已弃用，并从帮助中隐藏。

## build pkg {#build-pkg}

`pig build pkg` 对每个包依次下载源码、安装依赖、执行编译。通用工具集和配方需要预先准备。

```bash
pig build pkg citus pgvector --pg 18 # 为 PG 18 依次处理两个包
pig build pkg citus -m           # 优先使用源码镜像
```

源码下载失败会中止该包。依赖可能已在本机，因此安装依赖失败会给出警告后继续。编译失败会报告给调用方。

构建 `cloudberry` 套件时，会先生成并安装本地服务端包，再构建 `cloudberry-backup` 和 `cloudberry-pxf`。请在专用构建机上执行。

## 常见流程 {#common-workflows}

### 构建并安装本地包 {#build-and-install-a-local-package}

```bash
pig build pkg pg_partman --pg 18
find ~/ext/pkg -type f -name '*partman*'
```

挑出与目标 PostgreSQL 大版本和 CPU 架构匹配的文件，按路径安装。`pig ext add` 只从仓库安装，
不会用到你刚构建的包。

```bash
sudo dnf install /absolute/path/to/package.rpm   # EL
sudo apt install /absolute/path/to/package.deb   # Debian / Ubuntu
```

### 构建 Rust 扩展 {#build-a-rust-extension}

```bash
pig build rust
pig build pgrx --pg 18
pig build pkg pgmq --pg 18
```

配方锁定了 pgrx 版本时，用 `pig build pgrx -v VERSION --pg 18` 安装对应版本。

### 为多个 PostgreSQL 版本构建 {#build-for-multiple-postgresql-versions}

```bash
pig build pkg citus --pg 15,16,17
```

每个大版本各出一个包。每个大版本都需要对应的开发包（`build tool` 会安装），配方也要支持该版本。

### 为 PostgreSQL 19 构建 {#build-for-postgresql-19}

PG 19 beta 需显式选择。在可取得 PGDG beta 包的构建机上，先启用 beta 仓库并安装开发文件，再在配方中选 PG 19。

```bash
pig build repo --beta            # 替换仓库时加入 beta 模块
pig build tool --beta            # 安装 beta 头文件
pig build pgrx --pg 19           # 仅兼容的 Rust 配方需要
pig build ext citus --pg 19      # 需准备支持 PG 19 的配方和源码
```

## 故障排查 {#troubleshooting}

| 问题 | 处理办法 |
|:---|:---|
| 缺少构建工具 | 运行 `pig build tool`；配方要求的额外编译器需另行安装 |
| 缺少扩展依赖 | 运行 `pig build dep NAME --pg MAJOR`，看缺了哪些包或仓库 |
| 找不到 PostgreSQL 头文件 | 运行 `pig ext add pg18-devel`，再用 `--pg 18` 构建 |
| pgrx 版本不对 | 按配方要求运行 `pig build pgrx -v VERSION --pg MAJOR` |
| 源码包过旧 | 先确认目录里的源码版本与配方一致，再运行 `pig build get NAME -f` |
| 配方过旧 | 运行 `pig build spec -f` |
{.full-width}

构建日志在 `~/ext/log/`。PostGIS、pg_duckdb 和 Rust 扩展比一般扩展明显更吃 CPU、内存和时间。

## build proxy {#build-proxy}

构建时需要访问外部 Rust crate 或 Go 模块，可接入已有的 VMess 代理。传入远端用户 ID、主机和端口，也可另选本机监听地址。在 Linux 构建机上配置代理需要 root 或 sudo 权限。

```bash
pig build proxy                  # 仅安装或检查代理程序
pig build proxy ID@proxy.example.org:8080 127.0.0.1:1080 # 将 ID 和主机替换为实际连接参数
. /etc/profile.d/proxy.sh
po
```

默认监听 `127.0.0.1:12345`。位置参数形式会写入 `/etc/v2ray.json` 和 `/etc/profile.d/proxy.sh`，并重启 V2Ray 服务。在当前 shell 中，用 `po` 启用代理变量，用 `px` 清除。

---

[PIG v1.8.1](https://github.com/pgsty/pig/tree/1c6f52401accc8ad6d7e8ab51248895632d7629b) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/75050c0c7e94499191856b359fa17caccf5e3a58/content/build.zh.md)
