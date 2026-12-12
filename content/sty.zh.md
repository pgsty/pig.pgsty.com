---
title: "pig sty"
description: "在控制节点上安装 Pigsty：下载、准备 Ansible、生成配置并执行部署"
weight: 150
icon: fas fa-server
categories: [参考]
tags: [sty]
---

Pigsty 从一台控制节点发起部署：控制节点上的 Ansible 按配置清单（Inventory，即 `pigsty.yml`）
去配置各台目标主机。`pig sty` 负责控制节点这一侧的准备工作：下载 Pigsty，让 Ansible 能跑起来
（在线安装或使用离线软件包），从模板生成 `pigsty.yml`，然后启动部署剧本。它还负责在本地文件和
Grafana 之间同步 Pigsty 自带的监控仪表盘。

生成的配置用 [`pig inventory`](/zh/inventory/) 查看和修改；部署完成后的日常管理剧本用
[`pig do`](/zh/do/) 执行。

## 安装 Pigsty {#quick-start}

先用 `pig sty --help` 确认当前版本提供 `setup`，再用 `pig sty setup` 准备控制端。完整计划用 `--plan` 查看。

```bash
pig sty setup
pig inv edit      # 可选
pig sty deploy    # 确认就绪后部署
```

按需[编辑清单](/zh/inventory/#inv-edit)。核对主机、密码和剧本后再执行 [`pig sty deploy`](#sty-deploy)，命令会立即开始部署。

如果当前版本没有 `setup`，或需要逐步控制、使用其他清单或指定离线包，可以使用下面的分步流程。已经完成 setup 的项目无需重复执行前三步。

1. 把 Pigsty 下载到 `~/pigsty`。

   ```bash
   pig sty init
   ```

1. 让控制节点具备运行 Ansible 的条件。boot 会安装 Ansible 及其 Python 依赖、配置软件仓库，
   如果有离线软件包也会一并准备好。

   ```bash
   pig sty boot
   ```

1. 从内置模板生成带随机密码的 `pigsty.yml`。如果自定义模板里有需要保留的密码，请省略 `-g`。

   ```bash
   pig sty conf -g
   ```

1. 检查目标主机和各项配置，再做一次校验。

   ```bash
   pig inventory edit
   pig inventory validate
   ```

1. 执行部署。

   ```bash
   pig sty deploy
   ```
{.steps}

部署本身的细节（硬件、网络、模板怎么选）见 [Pigsty 安装指南](https://pigsty.cc/docs/setup/install/)。

| 命令 | 用途 |
|:---|:---|
| [`sty setup`](#sty-setup) | 安装项目、准备控制节点并校验标准清单 |
| [`sty init`](#sty-init) | 下载并解压 Pigsty |
| [`sty boot`](#sty-boot) | 在控制节点上准备 Ansible、软件仓库与离线软件包 |
| [`sty conf`](#sty-conf) | 从模板生成并校验 `pigsty.yml` |
| [`sty deploy`](#sty-deploy) | 执行部署剧本 |
| [`sty list`](#sty-list) / [`sty get`](#sty-get) | 查看或下载 Pigsty 发行版 |
| [`sty grafana`](#sty-grafana) | 导入、导出和清理 Grafana 仪表盘，别名 `gf` |
{.full-width}

## sty setup {#sty-setup}

`pig sty setup [CONF [IP...]]` 准备一个标准项目，完成后停下来供你检查。省略模板时使用 `meta`，
新建清单默认生成随机密码。模板名遵循[相同的查找顺序](#template-and-output-paths)。

```bash
pig sty setup rich --pg 17                       # 使用 rich 模板和 PG 17
pig sty setup meta 10.0.0.10 -m                  # 指定本机地址，使用中国镜像
pig sty setup trio 10.0.0.10 10.0.0.11 10.0.0.12
pig sty setup ha/trio 10.0.0.10,10.0.0.11,10.0.0.12 --plan
pig sty setup -p /srv/pigsty -n -y -o json      # 非交互执行
pig inv edit -H /srv/pigsty                      # 可选
pig sty deploy -H /srv/pigsty                    # 确认就绪后部署
```

模板后可跟最多十个 IPv4 地址，按顺序替换模板占位符。只指定地址时也要写模板名。
省略地址时自动探测。多个候选地址无法确定时，终端会提示选择，非交互模式须显式指定。
`-s` 和显式地址互斥。构建模板不接受显式地址。

| 参数 | 用法 |
|:---|:---|
| `-p, --path` | 项目目录，也可用全局 `-H`。两者必须一致。未指定时沿用 [Home 设置](/zh/inventory/#source-selection)，最终默认 `~/pigsty` |
| `-v, --version` | Pigsty 版本或版本前缀。新装默认按 [init](#sty-init) 选版，已有项目默认复用 |
| `-d, --dir` | 源码下载目录，默认 `/tmp` |
| `-f, --force` | 重新铺设已有项目的源码，保留清单、ansible.cfg 和 PKI。Git 项目请用 Git 维护 |
| `-m, --mirror` | 使用中国下载镜像与 china 区域，省略时自动判断 |
| `-k, --keep` | 引导时保留现有仓库定义。默认在需要替换时先备份。离线包按 [boot 的规则](#source-selection-and-modes) 自动发现 |
| `-V, --pg` | PostgreSQL 大版本，默认遵循模板约束 |
| `--domain`、`-x, --proxy` | 替换 `i.pigsty`，或将代理环境写入新配置 |
| `-g, --generate` | 为[已知密码项](#structural-mutations)生成随机值。需要保留自定义模板中的密码时用 `--generate=false` |
| `--port`、`-s, --skip` | 指定 SSH 预检端口（1–65535），或保留占位 IP 并跳过管理地址预检。`-s` 与 IP 互斥，生成后仍需编辑 |
| `--progress` | 默认 `auto`，交互终端显示动态面板。`plain` 只看摘要，`tui` 在可用终端请求动态面板 |
| `--plan`、`-y, --yes` | 只读预览或确认执行，二选一。执行可能调整系统仓库、安装依赖和准备本机 SSH |
| `-n, --non-interactive`、`--accept-eula` | 禁止询问。自动化执行须加 `-y`，安装 Pro 还须单独接受许可 |
{.full-width}

### 已有项目与离线安装 {#setup-reuse}

- 目录不存在时，setup 在同一文件系统的临时目录中解包，忽略归档里的示例清单。新清单以 `0600` 权限写入，通过验收后才发布。
- 已通过安装脚本、Git 或离线包解出的项目会复用本地源码。缺少 `pigsty.yml` 时可生成新清单。若有遗留 PKI，先恢复与之匹配的清单。
  已有项目指定的 `-v` 必须与本地版本匹配。需要升级时，Git 工作区用 Git 维护，其他项目可以先预览 `--force --plan`。
- 默认选取最新发行版。无法取得发行列表且未指定版本时，社区版会尝试 `/www/pigsty/` 中版本最高的源码归档。
  也可以用 `-d` 和完整的 `-v` 复用已下载的源码包。执行时可能探测网络。指定离线仓库包路径请用 [sty boot](#sty-boot)。
- 项目已有 `pigsty.yml` 时，即使是示例文件也会保留。重跑时省略模板、IP 和配置选项。若需重新生成，用 [sty conf](#sty-conf)
  的 `-O` 指定一个未占用的路径，再用 [inv diff](/zh/inventory/#inv-diff) 比较。模板含有自定义密码时，显式选择 `--generate` 或 `--generate=false`。
- setup 拒绝全局 `-i`。环境变量、PIG 配置或 `ansible.cfg` 指向其他清单、动态脚本或 CMDB 时，先用 `pig inv status -H <Home>` 核对，再分别使用独立命令。

### 判断是否就绪 {#setup-result}

终端面板按项目、控制端、清单、验收分四行。当前行显示正在执行的操作，下载时显示实际传输量。
每步完成后保留结果和耗时，便于区分新安装与复用。查看 `!` 标记的注意事项或 `✗` 标记的失败步骤，再读下方的摘要。
输入 `n` 取消时仅提示一次，退出码为 7。只看摘要可用以下命令。

```bash
pig sty setup --progress=plain
```

管道、CI 和非交互模式默认使用简洁文本。面板写入标准错误，遇到 `TERM=dumb` 或标准错误没有连接终端时自动关闭。
`NO_COLOR` 关闭颜色。结构化输出始终关闭面板。

`--plan` 不下载、不提权、不写项目，需解包后核实的条件标为 `deferred`。执行时仅引导阶段可提权。
在非终端、`-n`、`PIG_NON_INTERACTIVE` 或结构化输出模式下，请用 `-y` 确认，否则退出码为 7。

`-o json` 或 `-o yaml` 返回单个结果，`data.kind` 为 `pig.sty.setup/v1`。自动化应同时检查 `success` 和 `data.local_ready`。
通过完整静态校验及 [inv check 的 Ansible 检查](/zh/inventory/#inv-check) 后，仍含示例密码或占位地址的清单，以及用 `-s` 生成的草稿，
会返回成功且 `local_ready=false`。

终端和 `next_actions` 的顺序一致。就绪时先列出可选的 `pig inv edit`，再提示 `pig sty deploy`。
草稿只提示 `pig inv edit`，需先修正清单。显式指定或使用非默认项目目录时，后续命令带上 `-H`。

失败时查看 `data.stages`、`data.changed`、`data.repository_rollback` 和 `data.warnings`。
项目未发布时，已经安装的软件包、locale 和本机 SSH 变更仍可能保留。选择模板不会切换 [deploy](#sty-deploy) 的剧本，例如精简安装应单独执行 `slim.yml`。

## sty init {#sty-init}

下载 Pigsty 发行版并解压到 `~/pigsty`。省略版本时优先选取联网发现的最新稳定版，无法取得清单时回退到 PIG 内嵌的 Pigsty 版本。

```bash
pig sty init                 # 最新版本，解压到 ~/pigsty
pig sty init -v {{< param pigsty_version >}}        # 指定版本
pig sty init 4               # 4.x 系列的最新版本
pig sty init -p /opt/pigsty  # 换一个目录
pig sty init -m              # 优先从 pigsty.cc 镜像下载
pig sty init -f              # 覆盖已有目录
```

| 参数 | 说明 |
|:---|:---|
| `-v`, `--version` | Pigsty 版本，也可以作为位置参数传入 |
| `-p`, `--path` | 安装目录（默认 `~/pigsty`） |
| `-f`, `--force` | 覆盖已存在的安装目录 |
| `-m`, `--mirror` | 优先使用 `pigsty.cc` 镜像 |
| `-d`, `--dir` | 压缩包下载目录（默认 `/tmp`） |
| `--accept-eula` | 不经交互直接接受 Pigsty Pro EULA（仅 Pro 版本） |
{.full-width}

加 `-f` 时，PIG 先复制已有安装，再在副本上解压，完成后才替换目标目录。已有的 `pigsty.yml`、本地 PKI 和用户新增文件会保留。只有顶层目录的归档会在替换前报错。新增目录在解包完成后恢复归档中的权限。

## sty boot {#sty-boot}

一台新的控制节点通常还跑不了 Pigsty 剧本：没装 Ansible，软件仓库可能连不上，离线软件包也还是个压缩包。
boot 一步把这些处理好。

```bash
pig sty boot                         # 在线模式，自动判断区域
pig sty boot -m                      # 使用中国区镜像（等同 -r china）
pig sty boot -p /path/to/pkg.tgz     # 使用离线软件包
pig sty boot -p https://host/pkg.tgz # 先下载离线软件包再使用
pig sty boot -k                      # 保留现有仓库配置
```

| 参数 | 说明 |
|:---|:---|
| `-r`, `--region` | 仓库区域，如 `default`、`china`、`europe` |
| `-m`, `--mirror` | 等同 `--region china`，不能与 `--region` 同时使用 |
| `-p`, `--path` | 离线软件包，本地文件或 HTTP(S) 地址 |
| `-k`, `--keep` | 保留现有仓库配置，不做替换 |
{.full-width}

不必用 `sudo` 执行 boot。某一步需要 root 时，PIG 会通过 `sudo` 重新执行自身一次；设置
`PIG_NO_SUDO=1` 可以关掉这一行为。

### boot 做了什么 {#bootstrap-stages}

1. 在 Debian 12/13 上检查并尝试修复 `en_US.UTF-8` locale，缺了它 Ansible 无法启动。
1. 检查 Ansible 能否运行，以及其 Python 环境是否具备 `yaml`、`jmespath` 和 `cryptography`（或 `OpenSSL`）。
1. 如果指定或发现了离线软件包，准备好离线仓库。Ansible 不可用时，从离线仓库或在线仓库安装它。
1. 检查当前用户能否免密 SSH 登录 `127.0.0.1`。需要修复时，PIG 依次尝试已有的 `id_ecdsa`、`id_ed25519`、`id_rsa`。
   如果需要新建密钥，且 `~/.ssh/id_ecdsa` 和 `~/.ssh/id_ecdsa.pub` 都不存在，就在这两个位置生成 ECDSA P-384 密钥对。
1. 如果 `~/pigsty` 目录不存在，初始化该目录。

Ansible 装不上或无法运行时命令失败。SSH、locale 或 `~/pigsty` 出问题时会给出警告，留给你手工处理。

### 在线与离线 {#source-selection-and-modes}

用 `-p` 指定离线软件包，或者 boot 找到了 `/var/tmp/pkg.tgz`（以及旧路径 `/tmp/pkg.tgz`）时，进入离线模式。
自动发现的软件包必须属于 root 或执行 `sudo` 的用户，且组和其他用户不可写，否则会被忽略并给出警告。
软件包解压到 `/www` 下；`/www` 不存在时，boot 会把它建成指向 `/data/nginx` 的链接。如果
`/www/pigsty` 已经是一个完整的本地仓库，boot 直接复用它，不动软件包。即使 Ansible 已经可用，boot
也会准备离线仓库，所以在已就绪的控制节点上也可以用它来部署离线软件包。

在线引导时，boot 和 setup 使用所选区域的 `node` 与 `pigsty` 模块，复用 [PIG 仓库公钥](/zh/repo/#repo-key)。
APT 使用发行版密钥环和 `signed-by`，EL 使用 `gpgkey` 和包签名校验。切换到中国镜像仍使用原发布方公钥。
旧版或自定义目录若关闭校验、缺少必要公钥，命令会在备份和写入源定义之前停止。请更新 `repo.yml` 或改用内置目录。
`--keep` 保留已有源，对本次新增的上游源仍做同样检查。

离线安装控制端软件包时仅使用本地 `pigsty-local` 仓库。它的索引没有上游签名，仍使用原有的本地信任策略。
请确认离线包来源可靠。

结果中会注明实际采用的模式：

| 模式 | 含义 |
|------|------|
| `ready` | Ansible 本来就可用，也没有需要准备的离线软件包 |
| `offline` | 使用了离线软件包或已有的本地仓库 |
| `online` | 配置在线仓库并安装了 Ansible |
| `existing` | 在 `--keep` 下在线刷新失败，改用现有仓库配置 |
{.full-width}

### 仓库替换与回滚 {#repository-replacement-and-recovery}

boot 默认先备份控制节点上的仓库配置，再写入新配置。仓库配置或软件包安装失败时，会恢复备份并报告恢复结果。
如果现有仓库由其他工具管理、不能改动，使用 `-k`。

### 结构化输出 {#boot-structured-output}

`-o json` 或 `-o yaml` 返回 `pig.sty.boot/v2` 结果，包含模式、Ansible 状态、软件包来源、仓库回滚、
SSH 与 `~/pigsty` 状态以及警告，详见[脚本与 Agent](/zh/cmd/#automation)。离线安装的完整流程见
[Pigsty 离线安装](https://pigsty.cc/docs/setup/offline/#bootstrap)。

## sty conf {#sty-conf}

Pigsty 在 `~/pigsty/conf` 下提供了一批配置模板：单机、高可用集群、PostgreSQL 分支内核、应用等等。
`sty conf` 选一个模板生成 `pigsty.yml`，并填入与你的环境相关的部分：主机 IP、区域、PostgreSQL
版本和密码。结果校验通过后才会写入。

```bash
pig sty conf -g                        # 默认模板（meta），随机密码
pig sty conf rich -g                   # 换一个模板
pig sty conf ha/trio -g --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig sty conf rich -v 17                # 用 PostgreSQL 17 替换模板默认版本
pig sty conf -m                        # 使用中国区镜像
pig sty conf -s                        # 保留占位 IP，跳过 SSH/sudo 检查
pig sty conf full -g -O ha.yml         # 写到另一个文件
```

| 参数 | 说明 |
|:---|:---|
| `-c`, `--conf` | 模板名，与位置参数等价，二选一 |
| `-g`, `--generate` | 为[指定的键和占位符](#structural-mutations)生成 24 位随机密码，已有的自定义键值也会被替换 |
| `--ip` | 最多十个逗号分隔的 IPv4 地址，依次替换模板中的占位 IP |
| `-v`, `--version` | PostgreSQL 大版本：`15` 至 `19`，或 Beta 版 `20` |
| `-r`, `--region` | 仓库区域，如 `default`、`china`、`europe` |
| `-m`, `--mirror` | 等同 `--region china`，不能与 `--region` 同时使用 |
| `--domain` | 替换占位域名 `i.pigsty` |
| `-x`, `--proxy` | 把当前的代理环境变量写入配置 |
| `-s`, `--skip` | 保留占位 IP 并跳过 SSH/sudo 检查，不能与 `--ip` 同时使用 |
| `-n`, `--non-interactive` | 控制节点有多个 IP 时直接报错，不再询问 |
| `-p`, `--port` | 预检使用的 SSH 端口 |
| `-O`, `--output-file` | 输出文件（默认 `pigsty.yml`） |
{.full-width}

注意大小写：大写 `-O` 指定配置文件，小写 `-o` 是全局参数，选择命令输出格式（文本、JSON 或 YAML）。

### 选择模板 {#template-and-output-paths}

不指定模板时使用 `meta`。从 v1.11.0 起，只写模板名时按下列顺序查找，先找到的生效。
v1.10.x 及更早版本需为子目录中的模板写出相对路径，例如 `ha/full`。

```text
conf/ → conf/ha/ → conf/fork/ → conf/app/ → conf/demo/ → conf/build/
```

因此 `full` 会找到 `conf/ha/full.yml`，`halo` 会找到 `conf/fork/halo.yml`。要精确指定文件，写出相对
`conf/` 的路径，如 `ha/full`。`conf/` 前缀和 `.yml` 后缀可以省略；不接受绝对路径和 `..`。

输出路径如果不是绝对路径，就相对 Pigsty 目录。文件里有密码，所以权限设为 `0600`。任何一步失败，
原有的输出文件都保持不变。

### conf 改了什么 {#structural-mutations}

| 输入 | 对模板的改动 |
|------|------------|
| `--ip A,B,...` | 依次替换占位 IP `10.10.10.10`、`10.10.10.11` …… `10.10.10.19` |
| 不带 `--ip` | 用控制节点的 IPv4 地址替换 `10.10.10.10`；有多个地址时询问，在 `-n` 或结构化输出下报错 |
| `-g` | 为 `grafana_admin_password`、`pg_admin_password`、`pg_monitor_password`、`pg_replication_password`、`patroni_password`、`haproxy_admin_password`、`minio_secret_key`、`etcd_root_password`、`mysql_root_password`、`mysql_monitor_password`、`mysql_cluster_password`，以及文档中列出的 `DBUser.*`、`S3User.*`、`Vibe.Coding` 占位密码生成随机值 |
| `-v N` | 设置 PostgreSQL 大版本，保留模板显式指定的 locale。模板省略全局大版本时，按默认 PG 18 改写相应的包别名。使用 PG 20 时，conf 会在含 `pgsql` 的全局仓库模块列表中加入 `beta`。 |
| `-r` / `-m` | 写入 `all.vars.region`；`china` 还会启用模板里预置的 Docker 与 pip 镜像 |
| `--domain NAME` | 只替换完整的 `i.pigsty`，不碰仅包含这个字符串的其他域名 |
| `-x` | 把 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY`、`NO_PROXY` 写入 `all.vars.proxy_env` |
| CPU 少于 4 核 | 把 `node_tune` 与 `pg_conf` 切换为 `tiny` 配置 |
{.full-width}

不带 `-r` 或 `-m` 时，conf 根据网络状况判断区域并写入，覆盖模板里原有的值。`conf/build/` 下的构建机模板保留占位 IP，跳过控制节点的 SSH/sudo 检查。

生成 PG 19 配置时，conf 保留 Citus 的包、预加载库和数据库扩展，并从该大版本的声明中移除可选的 TimescaleDB。旧版 `pg19.yml` 中的 `beta` 仓库也会移除。

`ha/citus` 和 `build/oss` 接受 15–19。`fat`、`rich`、`vibe`、`docker`、`supabase`、`app/supa`、`fork/pgsql`、`demo/demo` 和 `demo/saas` 接受 15–18。`app/jumpserver` 接受 16–19。`pg19` 固定使用 19。`demo/kernel` 使用各集群自己的版本，请省略 `-v`。不支持的组合在预检前以退出码 2 结束。OpenHalo 默认使用 19。当前 Pigsty 配置目录如包含 `fork/mimus`，该模板固定使用 19，安装 `mimus` 和 `mimus-extra` 两个包组。Babelfish 默认使用 18，也可选 17。

默认大版本为 19 的 IvorySQL 和 PGTDE 模板也接受 18。Pigsty v4.6.0 随附的 PGTDE 旧模板使用 18。内核版本固定在 Inventory 时，子组和主机可继承 `pg_mode`，并以自己的 `pg_version` 指定大版本。`fat` 模板支持 15–18，切换实例版本会保留离线包清单中的四个大版本。例如，`fat -v 17` 会把实例包别名 `pg18-gis` 改为 `pg17-gis`，并保留 `vendor-pg18-addon` 这样的自定义包名。

Mongo 在 v4.6.0 配套仓库上使用 16–18。当前模板可选 19，部署节点须有对应的 DocumentDB 包（EL 9/10、Debian 12/13 或 Ubuntu 22.04/24.04/26.04）。EL 8 选 18 或更早版本。控制节点可以给不同操作系统的目标节点生成配置。

生成的密码只写入 `pigsty.yml`，命令输出里只列出改了哪些密码项，不显示密码本身。

### 预检与校验 {#preflight-and-validation}

写入之前，conf 会检查操作系统、包管理器、控制节点资源、到管理 IP 的 SSH、sudo 和 Ansible，
这些问题都以警告形式报告。参数、模板和校验错误才会中止命令。生成结果必须通过
[配置清单校验](/zh/inventory/#inv-validate)；装有 Ansible 时，还要能被 `ansible-inventory` 解析。

### 结构化输出 {#conf-structured-output}

`-o json` 或 `-o yaml` 返回 `pig.sty.configure/v1` 结果，包含实际选中的模板（例如输入 `full`
得到 `ha/full`）、输出路径、区域、IP、PostgreSQL 版本、生成了哪些密码项以及警告。

## sty deploy {#sty-deploy}

对当前配置清单执行 Pigsty 的 `deploy.yml` 剧本。较老的 Pigsty 版本只有 `install.yml` 时，执行它。

```bash
pig sty deploy                    # 在终端实时显示进度
pig sty deploy --progress=plain   # 逐行打印部署进度
pig sty deploy --progress=raw     # 使用 Ansible 原生输出和交互提示
```

> [!WARNING]
> 上面三条命令选一条执行。每次调用都会立即开始部署，可能修改清单中的所有主机。没有确认提示，也没有 `--yes` 开关。
> 执行前先跑 `pig inventory status` 和 `pig inventory validate`。按 Ctrl+C 可中断部署。
> 所有输出模式下，PIG 都会把 `SIGINT` 和 `SIGTERM` 转发给 `ansible-playbook` 并等待它退出。已完成的改动不会回滚。

deploy 使用 `pig inventory status` 显示的那份配置清单（见[来源选择](/zh/inventory/#source-selection)），
并显式传给 Ansible。它必须是普通文件；文件不存在会直接报错，不会退而使用别的配置清单。

### 查看部署进度 {#deploy-progress}

面板分为环境准备、平台配置、依赖服务和 PostgreSQL 四栏，共 24 步。
`▶` 表示正在执行，`✓` 表示已完成，`–` 表示跳过，`·` 表示尚未观察到，`!` 表示出现过异常，
`?` 表示结果尚不确定。部分错误可能已被恢复或忽略，以末尾的 Ansible 汇总为准。

`Plan` 显示在 Ansible 已加载的静态任务中走到的最远位置。跳过一个 Play 时，进度条可能一次前进多格。
动态加载任务、执行处理器或分批重复执行时，实际观察到的 `Task` 计数会增加，计划位置可以保持不动。
同一项任务在四台主机上执行只占一格。各项任务耗时差异很大，遇到长时间等待时，
可以查看当前任务耗时、仍在执行的主机数和距上次事件的时间。

只有 Ansible 成功退出、事件完整、汇总确认有主机参与执行且没有失败或不可达的主机时，进度才会达到 100%。
取不到计划、事件丢失或并行策略打乱任务顺序时，面板改为显示已观察到的任务数。

面板、事件窗口和失败提示直接显示清单中的 IP 地址或 `localhost`。
如果主机用的是 `pg-test-1` 这样的别名，PIG 优先显示该主机直接配置在 `ansible_host` 中的 IP。
没有明确的 IP 时，显示符合 DNS 格式的简短清单主机名。只有取不到可用标识时才显示 `host #N`。
终端空间足够时，面板最多同时列出四台主机。主机更多时，会标出等待最久的那台。

如果剧本执行了主库、从库或 PgBouncer 就绪检查，末尾按服务列出通过检查的主机数和实际检查的主机数。
同一台主机多次检查取最后一次结果。事件丢失时省略这组统计。这些结果反映部署期间的检查情况，
PIG 不会额外建立连接探测服务当前状态。

### 选择输出详略 {#deploy-verbosity}

状态栏下方的滚动窗口最多保留最近 10 行。窄屏会压缩上方的面板，高度不足时自动减少事件行数。
部署前选择一个级别即可。

| 选项 | 显示内容 |
|:---|:---|
| `-qqq` | 成功时静默，失败时提示错误和可用的日志路径。 |
| `-qq` | 只看最终汇总和日志路径。 |
| `-q` | 只看面板，隐藏事件窗口。逐行模式显示 Play、主要步骤和异常。 |
| 默认 | 面板和近期事件，包括 Play、任务、变更、重试和异常。 |
| `-v` | 增加每台主机的任务开始、结果和循环事件。 |
| `-vv` | 面板下滚动显示 Ansible 原文。逐行模式将原文输出到标准错误。 |
| `-vvv` | 直接输出完整的 Ansible 原文，即使指定了面板模式也一样。 |

`-q`（`--quiet`）和 `-v`（`--verbose`）各自最多重复三次，不能混用。
PIG 会把相同数量的 `v` 传给 Ansible。`-q` 不能和 `--progress=raw` 一起使用。

| `--progress` | 行为 |
|:---|:---|
| `auto`（默认） | 终端实时刷新。管道、CI 和非交互环境使用逐行输出。 |
| `tui` | 请求实时刷新。标准错误被重定向或 `TERM=dumb` 时改为逐行输出。 |
| `plain` | 在标准错误中逐行打印进度，不刷新屏幕。 |
| `raw` | 直接使用 Ansible，适合需要交互的剧本或自定义配置。原始输出可能含有敏感信息。 |

JSON 和 YAML 优先于所有显示选项，只返回一个 `pig.sty.deploy/v1` 结果，不含子进程输出和日志路径。

PIG 临时加载进度回调，无需额外安装 Python 包或修改剧本。事件丢失不会触发重新部署。

如果你在 `ansible.cfg` 中设置了 `callback_plugins`，PIG 会用 `ansible-config dump --format json` 查询回调目录。
查询失败时，PIG 保留原配置，只执行一次剧本，停用进度事件。旧版控制节点如果不支持 JSON 查询，
可将回调目录用冒号分隔，写入环境变量 `ANSIBLE_CALLBACK_PLUGINS`，让自定义回调和进度面板同时生效。

### 查找 Ansible 日志 {#deploy-log}

每次启动 Ansible 时，PIG 默认将标准输出和标准错误合并保存到控制节点的 `~/.pig/logs/deploy/`，
安静模式、原生模式和结构化输出也会记录。目录权限为 `0700`，每次生成一个带时间戳的独立文件，权限为 `0600`。
文本模式下可在末尾查看 `Ansible log` 路径。部署失败时，先查看这份日志再决定是否重跑。
日志无法创建或写入不完整时，PIG 在文本模式下发出警告，保留剧本本身的执行结果。

> [!WARNING]
> 日志和原生输出都可能包含敏感信息。使用 `--no-log` 可关闭本次部署的原文记录。
> 该选项与 PIG 的 `--log-path` 和 Ansible 自身的日志配置相互独立。日志需自行清理，分享前请先检查内容。

## sty list {#sty-list}

查看可用的 Pigsty 发行版。

```bash
pig sty list                     # 最近的版本
pig sty list all                 # 全部版本
pig sty list 4                   # 从 4.x 最新稳定版开始列出
```

版本前缀按完整的版本段匹配：`1.1` 不会匹配 `1.10`。

## sty get {#sty-get}

只下载 Pigsty 发行版压缩包、不解压，例如拷到离线主机上使用。

```bash
pig sty get        # 最新版本，下载到 /tmp
pig sty get {{< param pigsty_version >}}  # 指定版本
pig sty get -m     # 优先使用 pigsty.cc 镜像
```

每次下载都单独查询版本列表。国际仓库和中国仓库都返回有效列表时，优先使用国际仓库的列表。
`-m` 将压缩包地址切换到中国镜像，并保留选中列表中已有的校验和。

## sty grafana {#sty-grafana}

Pigsty 的监控仪表盘是 `~/pigsty/files/grafana` 下的 JSON 文件。`sty grafana`（别名 `gf`）通过 HTTP API
在这个目录和运行中的 Grafana 之间同步：新装好或改了文件之后导入，在界面上改了仪表盘之后导出。

```bash
pig sty grafana info             # 检查健康状态和凭据
pig sty grafana init             # 导入全部仪表盘，再设置 Pigsty 首页
pig sty grafana load pgsql       # 导入一个目录（或一个 JSON 文件）
pig sty grafana dump             # 把远端仪表盘全部导出到本地文件
pig sty grafana list             # 列出远端仪表盘
pig sty grafana clean --dry-run  # 预览 clean 会删除哪些仪表盘
pig sty grafana lang zh-Hans     # 设置组织与当前用户的界面语言
pig sty grafana style dark       # dark、light 或 auto
```

### 子命令 {#select-the-operation-scope}

可选的 `PATH` 可以是整个仪表盘目录、其中一个子目录，或者一个 JSON 文件，默认是 `<PIGSTY_HOME>/files/grafana`。

| 命令 | 作用 |
|:---|:---|
| `info` | 检查 Grafana 健康状态；有凭据时，还会报告组织、仪表盘数量与偏好设置 |
| `list` | 列出当前组织的所有仪表盘 |
| `load [PATH]` | 按本地文件创建或更新仪表盘，远端其他仪表盘保持不变 |
| `boot` | 把组织改名为 Pigsty，收藏 `pigsty` 仪表盘并设为首页 |
| `init [PATH]` | 对整个目录执行 `load`，再执行 `boot`；有任何导入失败就跳过 boot |
| `dump [PATH]` | 把远端仪表盘导出到本地文件；`-d DIR` 把全部仪表盘导出到别的目录。不会删除本地文件 |
| `clean [PATH]` | 删除本地文件中声明的那些远端仪表盘 |
| `lang LANG` / `style MODE` | 为组织和当前用户设置界面语言或主题 |
{.full-width}

> [!WARNING]
> `clean` 按所选文件中的 UID 删除远端仪表盘，随后删除选区内已清空的文件夹。`--all` 与路径互斥，范围扩大到整个组织，包括手工创建的仪表盘。先用 `--dry-run` 预览。确认范围后再次执行，交互确认或在脚本中传 `--yes`。

### 连接与凭据 {#grafana-credentials}

每一项取第一个有值的来源：

| 设置 | 参数 | 环境变量 | 配置清单（`all.vars`） | 默认值 |
|:---|:---|:---|:---|:---|
| 地址 | `--endpoint` | `GRAFANA_ENDPOINT` | `grafana_endpoint` | `http://i.pigsty/ui` |
| 用户 | `--username` | `GRAFANA_USERNAME` | `grafana_admin_username` | `admin` |
| 密码 | `--password-file` 或 `--password` | `GRAFANA_PASSWORD` | `grafana_admin_password` | 无 |
{.full-width .wide .expand}

在 Pigsty 控制节点上通常什么参数都不用加，密码直接取自 `pigsty.yml`。需要显式传密码时优先用
`--password-file`，该文件必须只有属主可读。`--password` 传入的值会出现在进程列表中，其他用户可见，
还会留在 shell 历史里。

客户端会校验 TLS 证书，不跟随重定向，并限制请求时长和响应大小。

### 仪表盘格式 {#legacy-dashboards-and-schema-v2-resources}

`load` 同时接受经典仪表盘 JSON 和 Grafana schema v2 资源（`apiVersion: dashboard.grafana.app/v2`）。
两种格式下，文件名去掉 `.json` 都必须等于仪表盘 UID（经典格式取 `uid`，v2 取 `metadata.name`）；
仪表盘最多放在一层子目录里，目录名即 Grafana 目录的 UID。

`dump` 默认写出经典 JSON；本地已有同名的 v2 格式文件时，导出 v2 资源。不支持其他
`dashboard.grafana.app` 版本。

## 设计记录 {#design-records}

- [原生 sty boot](/zh/design/native-sty-boot/)
- [原生 sty conf](/zh/design/native-sty-conf/)
- [部署进度](/zh/design/deploy-progress/)
- [原生 Grafana 管理](/zh/design/native-grafana-management/)
- [复用 Pigsty 已经拥有的 CMDB](/zh/design/existing-cmdb-boundary/)
