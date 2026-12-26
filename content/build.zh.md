---
title: "pig build"
description: "用 Pigsty 仓库背后的同一套构建配方，从源码构建 PostgreSQL 扩展的 RPM 与 DEB 包"
weight: 130
icon: fas fa-hammer
categories: [参考]
tags: [build, ext]
---

`pig build` 把扩展源码打成 RPM 或 DEB 包，用的正是 Pigsty 扩展仓库自己的构建配方。
仓库里还没有你要的包时才需要它：上游刚发了新版本、目录尚未覆盖某个 PostgreSQL 大版本或平台、
需要打补丁构建，或者你本来就在维护扩展包。如果 `pig ext avail NAME` 已经列出了当前平台的包，
直接用 [`pig ext add`](/zh/ext/#ext-add) 安装即可。

每个包的构建分三步：下载源码包、安装构建依赖、按配方构建 RPM 或 DEB。`pig build pkg`
一次跑完三步；`get`、`dep`、`ext` 三个分步命令用于排除问题后单独重跑某一步。
构建主机可以是 EL、Debian 或 Ubuntu；Rust、pgrx 与 Xray 客户端的安装命令也能在 macOS 上用。

## 快速上手 {#quick-start}

请在专用的构建主机或虚拟机上操作，用有 sudo 权限的普通用户执行：PIG 安装软件包时会自己调用
`sudo`，构建产物放在当前用户的家目录下。

```bash
pig build repo                  # 用 node、infra、pgsql 替换现有仓库定义
pig build tool                  # 编译器、打包工具、PostgreSQL 开发包
pig build spec                  # 下载构建配方
pig build pkg citus --pg 18     # 下载源码、装依赖、为 PG 18 构建
ls ~/ext/pkg/                   # 构建好的包；RPM 可能在按架构划分的子目录里
```

> [!WARNING]
> `pig build repo` 实际执行的是 [`pig repo set`](/zh/repo/#repo-set)：写入新定义之前，
> 会把主机上现有的仓库定义挪到备份目录。想保留现有仓库配置的主机不要运行它，
> 改用 `pig repo add pgsql -u` 补上 PostgreSQL 仓库即可。

构建好的包怎么装，见[构建并安装本地包](#build-and-install-a-local-package)。

| 命令 | 用途 | 执行身份 |
|:---|:---|:---|
| `build repo` | 配置构建所需的软件仓库 | sudo |
| `build tool` | 安装编译器、打包工具与 PostgreSQL 开发包 | sudo |
| `build spec` | 下载配方，创建构建目录 | 当前用户 |
| `build rust` | 安装 Rust 工具链 | 当前用户 |
| `build pgrx` | 为 Rust 扩展安装并初始化 pgrx | 当前用户 |
| `build get` | 下载源码包 | 当前用户 |
| `build dep` | 安装某个包的构建依赖 | sudo |
| `build ext` | 用已下载的源码构建软件包 | 当前用户 |
| `build pkg` | 对每个包依次执行 `get`、`dep`、`ext` | 当前用户，`dep` 阶段用 sudo |
| `build proxy` | 为受限网络配置 Xray 代理 | Linux 用 root，macOS 用当前用户 |
{.full-width .wide .expand}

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

构建产生的东西都在 `~/ext/` 里：`src` 放源码包，`pkg` 放构建出的软件包，`log` 里每个构建目标一份日志。
配方放在 `~/rpmbuild`（EL）或 `~/debbuild`（Debian/Ubuntu），其中的 `Makefile` 为每个包定义一个目标；
`RPMS`/`DEBS` 与 `SOURCES` 两个目录都链接回 `~/ext`。

源码包从 Pigsty 仓库下载（`repo.pigsty.io/ext/src/`，加 `-m` 时优先 `repo.pigsty.cc`），
而不是去各个上游项目拉取，所以下载这一步不需要能访问 GitHub 等上游站点。

## build spec {#build-spec}

下载当前平台的配方压缩包，并创建上面的目录结构。

```bash
pig build spec                   # 准备 ~/ext 以及 ~/rpmbuild 或 ~/debbuild
pig build spec -f                # 重新下载配方压缩包
pig build spec -m                # 优先从 pigsty.cc 镜像下载
```

压缩包保存在 `~/ext/` 下，再用 `rsync` 同步进配方目录。再次运行时会复用已下载的压缩包，
想拿到最新配方要加 `-f`。同步会覆盖压缩包里也有的配方文件，保留额外添加的配方文件。

> [!WARNING]
> 使用 `-f` 前，请检查构建树里的 `SOURCES` 和 `RPMS` 或 `DEBS`。如果它们是实际目录，`-f` 会连同内容一起删除，再创建指向 `~/ext` 的符号链接。普通模式会先迁移目录内容。

## build repo {#build-repo}

配置构建扩展所需的软件仓库。它等同于默认模块集合 `all` 的 [`pig repo set`](/zh/repo/#repo-set)：
备份并移除现有定义，添加 `node`、`infra`、`pgsql`，然后刷新软件包缓存。

```bash
pig build repo                   # node + infra + pgsql
pig build repo -m                # 使用中国区镜像
pig build repo --beta            # 同时添加 PostgreSQL 20 测试仓库
```

| 参数 | 说明 |
|:---|:---|
| `-b`, `--beta` | 添加面向 PostgreSQL 20 的测试仓库模块 `beta` |
| `-m`, `--mirror` | 使用内置的 `china` 区域仓库定义 |
{.full-width}

在参数里写模块名会替换默认集合。`--beta` 选用面向 PostgreSQL 20 的 PGDG 测试仓库。安装或构建 20 需要该平台已有相应的软件包。仓库定义覆盖 EL 9/10、Debian 12/13、Ubuntu 22.04/24.04/26.04；
`el8` 上 PGDG 既没有 PostgreSQL 19 也没有 20，那里只能构建 15–18。

## build tool {#build-tool}

安装配方用到的编译器、库与打包工具。

```bash
pig build tool                   # 完整工具集（等同 pig build tool full）
pig build tool mini              # 不含 PostgreSQL 包的工具集
pig build tool --beta            # 在支持的平台上请求 PostgreSQL 20 测试包
```

完整工具集包括 Make、CMake、Ninja、常用开发库、`rpmdevtools` 或 `debhelper`/`devscripts`，
以及当前系统支持的每个 PostgreSQL 大版本的服务端与开发包：EL 上是 `postgresqlN-server` 和
`postgresqlN-devel`，Debian/Ubuntu 上是 `postgresql-all` 和 `postgresql-server-dev-all`。
`mini` 去掉 PostgreSQL 与 PGDG 相关的包。Rust 工具链另用 `pig build rust` 安装。

## build rust {#build-rust}

为当前用户安装 Rust 工具链。用 pgrx 等方式编写的 Rust 扩展需要它。

```bash
pig build rust                   # ~/.cargo/bin/cargo 不存在时用 rustup 安装
pig build rust -y                # 已有 Cargo 也重新安装
pig build rust -m                # 使用 rsproxy.cn 镜像，并写入 Cargo 镜像配置
```

PIG 以非交互方式运行 rustup 安装脚本。Rust 已经装好时，`-m` 仍会写入 Cargo 镜像配置。

## build pgrx {#build-pgrx}

安装 [pgrx](https://github.com/pgcentralfoundation/pgrx)（用 Rust 写 PostgreSQL 扩展的框架），
并针对本机的 PostgreSQL 完成初始化。

```bash
pig build pgrx                   # 安装 pig 固定的默认版本，初始化探测到的大版本
pig build pgrx -v 0.16.1         # 安装配方要求的 pgrx 版本
pig build pgrx --pg 19,18,17     # 只初始化这几个大版本
pig build pgrx --pg init         # 不带参数执行 cargo pgrx init
pig build pgrx -b                # 存在 PostgreSQL 20 Beta 时一并初始化
```

先装好 Rust 和 PostgreSQL 开发包。PIG 用 `cargo install --locked` 安装 `cargo-pgrx`，
再带上各个选定大版本的 `pg_config` 执行 `cargo pgrx init`。不指定 `--pg` 时，
使用本机已安装、且当前系统支持的大版本；在 Linux 上，`--pg` 列出的每个大版本都必须装有 `pg_config`。

## build get {#build-get}

把源码包下载到 `~/ext/src`。已存在的文件会跳过，加 `-f` 才重新下载。

```bash
pig build get citus              # 单个扩展
pig build get citus pgvector     # 多个扩展
pig build get citus -f           # 重新下载
pig build get citus -m           # 优先尝试 pigsty.cc 镜像
```

参数可以是扩展名、包名或源码文件名，无法识别的名字按文件名处理。没有 `all` 这样的批量写法，
要构建哪些包就逐个列出。

有些配方需要的源码对应不到单个扩展名，可以用这些别名下载：`babelfish`、`agensgraph`、`orioledb`、
`cloudberry`、`pgedge`、`pdu`、`pgdog`、`rdkit`、`onesparse`、`libpgfeutils`。
例如 `pgedge` 会同时下载 PostgreSQL 与 Spock 的源码。

### PGTDE 与按大版本构建的内核 {#versioned-kernels}

`pig build pkg pgtde --pg 19` 按 PG 19 的校验清单取源码，准备内核依赖，再执行 `make pgtde-19`。18 版用 `--pg 18`。在提供 PG 19 包的平台上，省略版本时默认构建 19。EL 8 默认构建 18。扩展名 `pg_tde` 也会选中这套内核配方。

两版一起构建用 `pig build pkg pgtde-18 pgtde-19`，只取 19 版源码用 `pig build get pgtde-19`。每个内核目标对应一个大版本。IvorySQL 支持 15–19，默认构建 19（6.0），EL 8 上默认构建 18。pgEdge（15–19）、OrioleDB（16–18）和 Babelfish（17–19）默认构建 18。需要 alpha 版时显式选择 `babelfish-19`。下载源码、安装构建依赖和执行 Make 都使用同一大版本。其他独立 Make 配方使用自身的目标名，省略 `--pg`。

IvorySQL 18 和 19 各有独立的 contrib 配方。`pig build get ivorysql-contrib` 跟随内核的默认版本。在 EL 8 上也可显式使用 `pig build get ivorysql-19-contrib` 获取 PG 19 的源码包  `ivorysql-19-contrib-6.0-sources.tar.gz`。
构建 PG 18 版时，`pig build pkg ivorysql-contrib --pg 18` 选用 `ivorysql-18-contrib-5.7-sources.tar.gz`，解析构建依赖 `ivorysql-18`，再执行 `make ivorysql-18-contrib`。只取源码用 `pig build get ivorysql-18-contrib`。配套的内核源码为 `ivorysql-5.7-aa3bf9e36825.tar.gz`。

### OpenHalo 内核 {#openhalo}

`openhalo` 构建 OpenHalo 内核及其自带的 `aux_mysql` 扩展。`openhalodb`、`openhalodb-19` 和 `aux_mysql` 选中同一配方。
OpenHalo 只支持 PostgreSQL 19。可以省略 `--pg`，也可以写 `--pg 19`。

```bash
pig build pkg openhalo           # 从源码构建
pig install openhalo             # 或者直接安装已发布的包
```

## build dep {#build-dep}

安装配方声明的构建依赖：EL 上读 `.spec` 文件，Debian/Ubuntu 优先读取 `debian/control.in`，没有该文件时读取 `debian/control`。

```bash
pig build dep citus              # 单个扩展
pig build dep citus pgvector     # 多个扩展
pig build dep citus --pg 19,18   # 为这几个 PostgreSQL 大版本安装依赖
```

| 参数 | 说明 |
|:---|:---|
| `--pg` | 逗号分隔的 PostgreSQL 大版本，每个都必须是当前系统支持的版本 |
{.full-width}

不指定 `--pg` 时，EL 按目录中的 `rpm_pg` 顺序，优先选择当前系统可安装的第一个大版本。目录未声明版本时，可从 spec 的 `pgmajorversion` 取值。Debian/Ubuntu 对含 `PGVERSION` 的依赖优先使用本机安装与声明版本的交集；没有交集时使用目录声明的兼容版本。

## build ext {#build-ext}

对目录中的扩展，EL 按所选 PostgreSQL 大版本分别用 spec 运行 `rpmbuild -ba`，Debian/Ubuntu 在 `~/debbuild` 下相应软件包的配方目录中运行 `make`。独立的 Makefile 目标在 `~/rpmbuild` 或 `~/debbuild` 下执行。构建日志写到 `~/ext/log/`。

```bash
pig build ext citus              # 单个扩展
pig build ext citus pgvector     # 多个扩展
pig build ext citus --pg 18      # 只为 PostgreSQL 18 构建
pig build ext citus --nodbg      # 不生成调试包
```

| 参数 | 说明 |
|:---|:---|
| `--pg` | 逗号分隔的目标 PostgreSQL 大版本 |
| `--nodbg` | 不生成调试包 |
{.full-width}

构建目录扩展且未指定 `--pg` 时，PIG 从目录元数据中选择当前系统支持的大版本。
Debian/Ubuntu 若探测到本机安装，还会与已安装的大版本取交集。一个都不剩时构建直接失败，不会「成功但什么也没构建」。
在 Debian/Ubuntu 上，显式指定的 `--pg` 会以 `PG_VERSIONS` 传给配方。

默认会构建调试包：有编译产物可拆分时，RPM 生成 `debuginfo` 与 `debugsource` 包，DEB 生成 `dbgsym` 包。
`--nodbg` 关闭这一行为。配方也可以自己收窄选择，PIG 不会改写 spec 文件或 `debian/rules`。
为什么默认构建调试包，见[设计记录](/zh/design/debug-packages-by-default/)。

## build pkg {#build-pkg}

对每个包跑完整流水线：下载源码、安装依赖、构建。

```bash
pig build pkg citus              # 单个扩展
pig build pkg citus pgvector     # 多个扩展
pig build pkg citus --pg 19,18   # 为两个 PostgreSQL 大版本构建
pig build pkg citus --nodbg      # 不生成调试包
pig build pkg citus -m           # 优先从 pigsty.cc 镜像下载源码
```

| 参数 | 说明 |
|:---|:---|
| `--pg` | 逗号分隔的目标 PostgreSQL 大版本 |
| `--nodbg` | 不生成调试包 |
| `-m`, `--mirror` | 优先从 `pigsty.cc` 镜像下载源码 |
{.full-width}

源码下载失败时，该包的构建终止；依赖安装失败只打印警告并继续构建，因为依赖可能早已装好。
`build pkg` 不会安装通用工具集，也不会下载配方，请先运行 `build tool` 和 `build spec`。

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

EL 按大版本分别构建。Debian/Ubuntu 运行一次配方，处理所选大版本。最终生成哪些包由配方决定，每个目标版本都需要相应的开发文件。

### 为 PostgreSQL 19 构建 {#build-for-postgresql-19}

```bash
pig build repo
pig build tool
pig build pgrx --pg 19           # 仅 Rust/pgrx 扩展需要
pig build pkg EXTENSION --pg 19
```

构建 PostgreSQL 19 请使用 EL 9/10、Debian 12/13 或 Ubuntu 22.04/24.04/26.04。等 PGDG 为你的平台发布 PostgreSQL 20 软件包后，
可给 `build repo` 和 `build tool` 加 `--beta`。pgrx 扩展还需用 `--beta` 初始化 pgrx，
然后给 `build pkg` 传 `--pg 20`。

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

有些构建除了源码包，还要从上游站点拉取 Rust crate、Go module 之类的依赖。构建主机的网络屏蔽或
限速了这些站点时，`pig build proxy` 可以配置一个 [Xray](https://github.com/XTLS/Xray-core) 代理客户端，
也能顺手把它要连的服务端搭起来。不带参数运行时只安装或确认 Xray。别名是 `pig build x`。

```bash
sudo pig build proxy client --from ./client.uri   # 让本机通过已有服务端联网
source /etc/profile.d/proxy.sh && po              # 让当前 shell 走代理
```

协议选型的理由见 [Xray 设计记录](/zh/design/xray-client-server/)。

### 客户端 {#client}

客户端命令会按需安装 Xray、写入配置、启动服务，并分别通过 HTTP 和 SOCKS 验证 HTTPS 访问。
两者共用一个本地端口，默认是 `127.0.0.1:12345`。连接使用 VLESS + REALITY + `xtls-rprx-vision`。

```bash
pig build proxy client 'vless://UUID@proxy.example.com:443?encryption=none&security=reality&type=tcp&flow=xtls-rprx-vision&sni=www.sraoss.co.jp&fp=chrome&pbk=PUBLIC_KEY&sid=SHORT_ID&pqv=VERIFY_KEY'
pig build proxy client --server proxy.example.com:443 --id UUID --sni www.sraoss.co.jp --public-key PUBLIC_KEY --short-id SHORT_ID --pqv VERIFY_KEY
pig build proxy client --from ./client.uri                          # 从文件读取 URI
pig build proxy client --from ./client.uri --listen 127.0.0.1:8888  # 换一个本地端口
pig build proxy client --from ./client.uri --plan                   # 只预览
```

连接信息只能用一种方式给出：`vless://` URI 参数、连接参数，或 `--from FILE`（`--from -` 读标准输入）。
URI 文件里只有一行 `vless://` 链接。`--pqv` 是 ML-DSA-65 验证密钥，服务端启用时才需要。

| 平台 | 前提 | 涉及的文件 |
|:---|:---|:---|
| Linux | root 或 `sudo`、systemd，以及提供 `xray` 包的仓库，例如先执行 `sudo pig repo add infra -u` | `/etc/xray.json`、`/etc/profile.d/proxy.sh` |
| macOS | 普通用户，已装 Homebrew | `~/.config/xray/pig-proxy.json`、`~/.config/xray/proxy.sh`、LaunchAgent `com.pigsty.xray-proxy` |
{.full-width .wide .expand}

验证时会通过两种协议分别请求 `https://www.google.com/generate_204`。验证失败时，PIG 恢复原来的配置和服务状态，
但已经装上的 Xray 包会保留。用相同参数重复执行不会改动任何东西；不写 `--listen` 时沿用现有监听地址。
要替换一份不同的客户端配置，需加 `--replace --yes`。

生成的 shell 文件定义了三个别名：`po` 设置代理环境变量，`px` 清除它们，`pck` 测试能否访问。

```bash
source /etc/profile.d/proxy.sh        # Linux
source ~/.config/xray/proxy.sh        # macOS
po                                    # 当前 shell 开启代理
```

连接一台已经在跑的服务端时，在服务端导出连接信息，通过管道交给客户端：

```bash
ssh root@proxy.example.com 'pig build proxy server --host proxy.example.com --export-only --export -' | sudo pig build proxy client --from -
```

macOS 上去掉 `sudo`。`--export-only` 只读取服务端现有配置，不做任何修改。

### 服务端 {#server}

服务端只支持 Linux，root、systemd 与软件包的要求同客户端。需要提供客户端访问的公网地址（`--host`），
以及 REALITY 伪装目标（`--target host:port`），后者必须支持 TLS 1.3 和 HTTP/2。

```bash
# 直接监听 0.0.0.0:443，并把客户端 URI 写入文件
sudo pig build proxy server --host proxy.example.com --target www.sraoss.co.jp:443 --export ./client.uri
# 监听 127.0.0.1:9443，前面已有发送 PROXY protocol 的入口
sudo pig build proxy server --host proxy.example.com --target www.sraoss.co.jp:443 --proxy-protocol --export ./client.uri
# 只打印现有服务端的连接信息，不做修改
sudo pig build proxy server --host proxy.example.com --export-only --export -
```

首次配置会生成客户端 UUID、REALITY 密钥对、short ID 和 ML-DSA-65 密钥，SNI 默认取目标的主机名。
之后再运行会保留这些凭据和监听地址，已有客户端不受影响；要改监听地址就显式传 `--listen`。
`--port` 设置客户端连接的公网端口，直连监听也用这个端口。

| 参数 | 用途 |
|:---|:---|
| `--export FILE` | 把客户端 URI 写入文件，权限 `0600`；文件已存在且内容不同时，命令失败并保持原文件不变 |
| `--export -` | 把客户端 URI 打印到标准输出 |
| `--export-only` | 只导出现有配置，不改文件也不动服务；必须配合 `--export` |
| `--plan` | 预览配置过程 |
{.full-width}

导出的 URI 含有客户端凭据，但不含服务端私钥。导出只支持文本输出。配置完成后，记得在防火墙或云安全组里放行端口，
并从真实客户端测试。PIG 不会停掉占用端口的其他服务，也不会卸载已有的 V2Ray。

### 旧版 VMess 用法 {#historical-vmess-form}

旧写法 `pig build proxy ID@HOST:PORT [LOCAL]` 仍会在 Linux 上配置 V2Ray VMess 客户端，
不指定 `LOCAL` 时监听 `127.0.0.1:12345`。它需要 root 和提供 `vray` 包的仓库，
会写入 `/etc/v2ray.json` 与 `/etc/profile.d/proxy.sh`。新部署请使用 `client`。

```bash
pig build proxy user@host:8080
pig build proxy user@host:8080 127.0.0.1:1080
```
