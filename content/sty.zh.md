---
title: "pig sty"
description: "从模板准备 Pigsty 项目，核对部署范围并检查服务"
weight: 150
icon: fas fa-server
categories: [参考]
tags: [sty]
---

在控制节点运行 `pig sty`，从模板生成配置清单（Inventory），再由 Ansible 部署到清单中的主机。
用 [`pig inv`](/zh/inventory/) 核对主机和角色，部署后用 [`pig do`](/zh/do/) 执行单项管理任务。

## 安装 Pigsty {#quick-start}

标准单机安装从 `setup` 开始。它准备好项目后会停下来，等你检查清单。
旧版本可能缺少部分命令和选项，先用 `pig sty --help` 和 `pig sty deploy --help` 确认当前版本的支持情况。

```bash
pig sty setup           # 准备项目、Ansible 和清单
pig inv desc            # 逐台核对实例和角色
pig sty check           # 改过清单后复查本地部署条件
pig sty deploy --plan   # 核对剧本和目标
```

确认范围无误后，执行 `pig sty deploy`。部署成功后会自动检查服务，稍后可用 `pig sty status` 复查。
使用 `slim` 或 `infra` 模板时，预览和执行都带上 setup 提示的 [`--playbook`](#sty-deploy)。

需要指定离线包或生成候选文件时，可以分步准备项目。

```bash
pig sty init -H /srv/pigsty
pig sty boot -H /srv/pigsty
pig sty conf -H /srv/pigsty -g
```

后续命令沿用同一个 `-H`。旧版 `init` 请用 `-p /srv/pigsty` 指定安装目录。使用自定义密码的模板时省略 `-g`。硬件、网络和部署要求见 [Pigsty 安装指南](https://pigsty.cc/docs/setup/install/)。

| 命令 | 用途 |
|:---|:---|
| [`sty template`](#sty-template) | 比较模板、地址数量和安装剧本 |
| [`sty setup`](#sty-setup) | 一次完成项目、控制端和标准清单的准备工作 |
| [`sty init`](#sty-init) | 下载并解压 Pigsty |
| [`sty boot`](#sty-boot) | 准备 Ansible、软件仓库和离线包 |
| [`sty conf`](#sty-conf) | 从模板生成并校验清单 |
| [`sty check`](#sty-check) / `ck` | 检查清单、控制节点和可选的目标主机 |
| [`sty deploy`](#sty-deploy) | 预览或执行安装剧本 |
| [`sty status`](#sty-status) / `st` / [`sty verify`](#sty-verify) | 从控制节点检查清单中声明的服务 |
| [`sty list`](#sty-list) / [`sty get`](#sty-get) | 查看或下载 Pigsty 发行版 |
| [`sty grafana`](#sty-grafana) | 导入、导出和清理 Grafana 仪表盘，别名 `gf` |
{.full-width}

## sty template {#sty-template}

```bash
pig sty template                         # 浏览模板
pig sty template trio -H /srv/pigsty     # 查看三节点模板
pig sty template --pg 17                 # 筛选可选 PG 17 的模板
```

有项目时读取该项目的 `conf/`，查找顺序与 [conf](#template-and-output-paths) 一致。
没有本地模板目录时只列出内置示例，安装后以项目中的文件为准。命令不下载文件，也不执行 Ansible。

`sty template`、`sty conf` 和 `sty setup` 都可用 Tab 补全模板名，候选项遵循所选项目和 `--pg` 筛选。
项目模板的详情会提示填满所有地址位后还剩几台样例主机。检测到自定义密码时，执行 `setup` 需要明确选择 `--generate` 或 `--generate=false`。

`HOSTS` 是去重后的声明主机数。`IP SLOTS` 是 `setup` 能按顺序填入的地址数。
例如 `ha/citus` 可能有 13 台主机，但只接受 1 个连续地址，其余地址需要编辑清单。
`--pg` 只筛选能选用指定大版本的模板，目标系统还要有对应的软件包。
指定名称可查看可选版本、建议的安装剧本和需要单独执行的剧本。涉及应用时，请按模板说明核对应用配置和凭据。
例如 `app/insforge` 需要先准备扩展。遇到这类前置步骤，`setup` 和 `conf` 会提示查看对应文件，并先建议预览部署。

JSON 和 YAML 的 `data.kind` 为 `pig.sty.template/v1`，`source` 区分 `project` 和 `examples`。
`templates` 列出 `name`、`hosts`、`ip_slots`、`playbook` 等字段。如有 `pg_version`，其值为实际生效的 PostgreSQL 大版本。`warnings` 包含模板警告，`follow_up` 列出需要单独运行的剧本。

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

地址用空格或逗号分隔。即使只给一个地址，也要先写模板名。`setup` 从 `10.10.10.10` 起，
按连续声明的主机地址依次绑定，最多十个。同一地址出现在多个组里只算一次，注释和变量引用不占名额。
超出 [`IP SLOTS`](#sty-template) 会报错。只给 `trio` 一个地址时会留下两个样例地址，结果是草稿。
首次安装须解包后才能确认模板的实际容量。模板可用后，安装计划和确认提示会显示实际生效的 PostgreSQL 大版本。

省略地址时自动探测。多个候选地址无法确定时，终端提示选择，非交互模式须显式指定。
`-s` 和构建模板都不接受显式地址。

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
- 已通过安装脚本、Git 或离线包解出的项目会复用本地源码。缺少 `pigsty.yml` 时可生成新清单。发行包在 `files/pki/` 下预留的空目录不影响初始化。若已有证书或私钥，先恢复与之匹配的清单。
  已有项目指定的 `-v` 必须与本地版本匹配。需要升级时，Git 工作区用 Git 维护，其他项目可以先预览 `--force --plan`。
- 默认选取最新发行版。无法取得发行列表且未指定版本时，社区版会尝试 `/www/pigsty/` 中版本最高的源码归档。
  也可以用 `-d` 和完整的 `-v` 复用已下载的源码包。执行时可能探测网络。指定离线仓库包路径请用 [sty boot](#sty-boot)。
- 项目已有 `pigsty.yml` 时，即使是示例文件也会保留。重跑时省略模板、IP 和配置选项。若需重新生成，用 [sty conf](#sty-conf)
  的 `-O` 指定一个未占用的路径，再用 [inv diff](/zh/inventory/#inv-diff) 比较。模板含有自定义密码时，显式选择 `--generate` 或 `--generate=false`。
- setup 拒绝全局 `-i`。环境变量、PIG 配置或 `ansible.cfg` 指向其他清单、动态脚本或 CMDB 时，先用 `pig inv info -H <Home>` 核对，再分别使用独立命令。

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
通过完整静态校验及 [sty check 的 Ansible 检查](#sty-check) 后，仍含示例密码或占位地址的清单，以及用 `-s` 生成的草稿，
会返回成功且 `local_ready=false`。

`data.hosts` 是声明的主机数。`next_actions` 与终端里的后续命令一致，显式选择或使用非默认项目时会带上 `-H`。

- 草稿只提示 `pig inv edit`。查看 [`pig inv desc -o json`](/zh/inventory/#inv-desc) 的 `data.review`，核对是否还留有样例地址或密码。
- 新清单就绪时，先提示可选的编辑操作，再给出部署或预览命令。`slim` 和 `infra` 会带上对应的 `--playbook`。
- 复用清单时无法可靠判断原模板，先用 `pig sty deploy --plan` 核对范围。

失败时查看 `data.stages`、`data.changed`、`data.repository_rollback` 和 `data.warnings`。
项目未发布时，已经安装的软件包、locale 和本机 SSH 变更仍可能保留。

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
| `-p`, `--path` | 安装目录，默认 `~/pigsty`。也可显式指定全局 `-H`，两者同时使用时必须指向同一目录 |
| `-f`, `--force` | 覆盖已存在的安装目录 |
| `-m`, `--mirror` | 优先使用 `pigsty.cc` 镜像 |
| `-d`, `--dir` | 压缩包下载目录（默认 `/tmp`） |
| `--accept-eula` | 不经交互直接接受 Pigsty Pro EULA（仅 Pro 版本） |
{.full-width}

加 `-f` 时，PIG 先复制已有安装，再在副本上解压，完成后才替换目标目录。已有的 `pigsty.yml`、`ansible.cfg`、本地 PKI 和用户新增文件会保留。只有顶层目录的归档会在替换前报错。新增目录在解包完成后恢复归档中的权限。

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
1. 沿用已选项目，包括经 sudo 提权的情况。只有未选项目且调用用户的 `~/pigsty` 不存在时，才尝试初始化默认目录。

`boot -p` 指定离线软件包。项目目录用 `-H`。已有清单时，先用 `pig inv desc` 检查内容，再决定是否需要重新生成。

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

`sty conf` 从 `<Home>/conf` 选择模板，生成并校验 `pigsty.yml`。这里有单机、高可用集群、PostgreSQL 分支内核和应用等模板。
命令按需填入主机 IP、区域、PostgreSQL 版本和密码，校验通过后才写入文件。

```bash
pig sty conf -g                        # 默认模板（meta），随机密码
pig sty conf rich -g                   # 换一个模板
pig sty conf ha/trio -g --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig sty conf rich --pg 19              # 使用 PostgreSQL 19 和 TimescaleDB
pig sty conf -m                        # 使用中国区镜像
pig sty conf -s                        # 保留占位 IP，跳过 SSH/sudo 检查
pig sty conf full -g -O ha.yml         # 写到另一个文件
```

| 参数 | 说明 |
|:---|:---|
| `-c`, `--conf` | 模板名，与位置参数等价，二选一 |
| `-g`, `--generate` | 为[指定的键和占位符](#structural-mutations)生成 24 位随机密码，已有的自定义键值也会被替换 |
| `--ip` | 最多十个逗号分隔的 IPv4 地址，依次替换模板中的占位 IP |
| `--pg` | PostgreSQL 大版本，支持 15–19 和测试版 20，受模板约束。也可用 `-v` 或 `--version`，不能和 `--pg` 同用 |
| `-f`, `--force` | 确认覆盖已有的输出文件 |
| `-r`, `--region` | 仓库区域，如 `default`、`china`、`europe` |
| `-m`, `--mirror` | 等同 `--region china`，不能与 `--region` 同时使用 |
| `--domain` | 替换占位域名 `i.pigsty` |
| `-x`, `--proxy` | 把当前的代理环境变量写入配置 |
| `-s`, `--skip` | 保留占位 IP 并跳过 SSH/sudo 检查，不能与 `--ip` 同时使用 |
| `-n`, `--non-interactive` | 控制节点有多个 IP 时直接报错，不再询问 |
| `-p`, `--port` | 预检使用的 SSH 端口 |
| `-O`, `--output-file` | 输出文件（默认 `pigsty.yml`） |
{.full-width}

大写 `-O` 指定配置文件，小写 `-o` 选择命令输出格式（文本、JSON 或 YAML）。

### 选择模板 {#template-and-output-paths}

不指定模板时使用 `meta`。从 v1.11.0 起，只写模板名时按下列顺序查找，先找到的生效。
v1.10.x 及更早版本需为子目录中的模板写出相对路径，例如 `ha/full`。

```text
conf/ → conf/ha/ → conf/fork/ → conf/app/ → conf/demo/ → conf/build/
```

因此 `full` 会找到 `conf/ha/full.yml`，`halo` 会找到 `conf/fork/halo.yml`。要精确指定文件，写出相对
`conf/` 的路径，如 `ha/full`。`conf/` 前缀和 `.yml` 后缀可以省略；不接受绝对路径和 `..`。

`-O` 的相对路径从项目目录算起。配置文件包含密码，以 `0600` 权限写入。
已有文件（包括随包附带的示例和 `-O` 目标）需要确认。非交互、管道和结构化输出下，只有显式传入 `--force` 才会替换。
如果确认后文件有改动，PIG 会停止写入。要保留当前清单，可以生成一份候选文件再比较。

```bash
pig sty conf trio -H /srv/pigsty -g -O candidate.yml --ip 10.0.0.10,10.0.0.11,10.0.0.12
pig inv df /srv/pigsty/candidate.yml -H /srv/pigsty
pig inv desc -H /srv/pigsty -i /srv/pigsty/candidate.yml
```

`-O` 只指定写入位置。继续使用候选清单时，在后续命令中用 `-i` 显式选中它。

### conf 改了什么 {#structural-mutations}

| 输入 | 对模板的改动 |
|------|------------|
| `--ip A,B,...` | 依次替换占位 IP `10.10.10.10`、`10.10.10.11` …… `10.10.10.19` |
| 不带 `--ip` | 用控制节点的 IPv4 地址替换 `10.10.10.10`；有多个地址时询问，在 `-n` 或结构化输出下报错 |
| `-g` | 为 `grafana_admin_password`、`pg_admin_password`、`pg_monitor_password`、`pg_replication_password`、`patroni_password`、`haproxy_admin_password`、`minio_secret_key`、`etcd_root_password`、`mysql_root_password`、`mysql_monitor_password`、`mysql_cluster_password`，以及文档中列出的 `DBUser.*`、`S3User.*`、`Vibe.Coding` 和 `CHANGE_ME_GRAFANA_VIEW` 占位密码生成随机值 |
| `--pg N` | 设置 PostgreSQL 大版本，保留模板显式指定的 locale。模板省略全局大版本时，改写 PG 18 和 PG 19 的标准包别名。使用 PG 20 时，conf 会在含 `pgsql` 的全局仓库模块列表中加入 `beta`。 |
| `-r` / `-m` | 写入 `all.vars.region`；`china` 还会启用模板里预置的 Docker 与 pip 镜像 |
| `--domain NAME` | 只替换完整的 `i.pigsty`，不碰仅包含这个字符串的其他域名 |
| `-x` | 把 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY`、`NO_PROXY` 写入 `all.vars.proxy_env` |
| CPU 少于 4 核 | 把 `node_tune` 与 `pg_conf` 切换为 `tiny` 配置 |
{.full-width}

不带 `-r` 或 `-m` 时，conf 根据网络状况判断区域并写入，覆盖模板里原有的值。`conf/build/` 下的构建机模板保留占位 IP，跳过控制节点的 SSH/sudo 检查。

在混合版本清单中，`--pg` 会保留集群和主机单独指定的大版本。PIG 只在生效版本与目标版本一致的范围内更新 `pg18-main` 这样的完整别名。适用字段为 `repo_packages`、`repo_extra_packages`、`node_packages`、`node_default_packages`、`pg_packages` 和 `pg_extensions`。`fat` 只更新后两项。自定义包名、主机名、数据库名、路径和注释保持原样。

不指定 `--pg` 时沿用本地模板的默认版本。Pigsty v{{< param pigsty_version >}} 的 `meta`、`rich` 和 `ha/citus` 模板默认使用 PG 19。目标节点为 EL 8 时，请给 `sty conf` 或 `sty setup` 加上 `--pg 18`。PIG 不会根据控制机的操作系统改写目标主机的软件包版本。
指定 `--pg 19` 时，conf 保留模板中声明的 TimescaleDB 和 Citus 软件包、预加载库和数据库扩展。
要选用为 PG 19 构建的包组，请使用 `pg19-time` 和 `pg19-olap`。旧版 `pg19.yml` 中的 `beta` 仓库会被移除。

`fat`、`rich`、`docker`、`supabase`、`app/supa`、`fork/pgsql`、`fork/pgedge`、`ha/citus`、`demo/demo`、`demo/saas` 和 `build/oss` 接受 15–19。
`vibe`、`app/insforge` 和 `app/keycloak` 接受 15–18。`app/discourse` 要与上游容器镜像保持一致，只接受 18。`app/jumpserver` 接受 16–19。`pg19` 固定使用 19。
`infra` 和 `demo/kernel` 请省略 `--pg`，后者使用各集群自己的版本。若 `demo/wool` 只在 `pg-meta` 下固定了大版本，`--pg` 会在该组内修改它。不支持的组合在预检前以退出码 2 结束。
OpenHalo 默认使用 19。当前 Pigsty 配置目录如包含 `fork/mimus`，该模板固定使用 19，安装 `mimus` 和 `mimus-extra` 两个包组。Babelfish 默认使用 18，也可选 17。

默认大版本为 19 的 IvorySQL 和 PGTDE 模板也接受 18。Pigsty v4.6.0 随附的 PGTDE 旧模板使用 18。内核版本固定在 Inventory 时，子组和主机可继承 `pg_mode`，并以自己的 `pg_version` 指定大版本。

`fat --pg 18` 会把实例包别名从 `pg19-gis` 改为 `pg18-gis`，并保留模板的多版本离线包清单。`vendor-pg19-addon` 这类自定义包名保持不变。用旧版 `fat.yml` 离线部署时，请先确认清单包含目标大版本的包。

Mongo 在 v4.6.0 配套仓库上使用 16–18。当前模板可选 19，部署节点须有对应的 DocumentDB 包（EL 9/10、Debian 12/13 或 Ubuntu 22.04/24.04/26.04）。EL 8 选 18 或更早版本。控制节点可以给不同操作系统的目标节点生成配置。

生成的密码只写入选定的配置文件，命令输出里只列出改了哪些密码项，不显示密码本身。

### 预检与校验 {#preflight-and-validation}

`conf` 会检查操作系统、包管理器、控制节点资源和 Ansible。默认还会检查本机和管理地址的 SSH 及 sudo。
`conf -s` 或使用 `build/*` 模板时，两处 SSH 和 sudo 探测都会跳过。`setup -s` 仍会准备控制节点。

写入前，候选文件必须通过[完整清单校验](/zh/inventory/#inv-validate)。如果安装了 Ansible，还要通过 `ansible-inventory` 解析。
例如，静态可识别的 PostgreSQL 集群只有从库时，PIG 会报告主库数量错误，目标文件保持原状。
即使使用 `--force`，并发编辑也可能阻止替换，请先核对当前文件再重试。

### 结构化输出 {#conf-structured-output}

`-o json` 或 `-o yaml` 返回 `pig.sty.configure/v1` 结果，包含实际选中的模板（例如输入 `full`
得到 `ha/full`）、输出路径、区域、IP、PostgreSQL 版本、生成了哪些密码项以及警告。

`host_count` 和 `bound_ips` 分别表示声明的主机数和绑定到主机的地址数。
单独使用 `conf` 时，`ip_replacements` 也可能包含引用或注释中的替换。输入地址多于实际绑定数时会有提示，先核对部署计划。
如果 `draft=true`，先编辑清单。

## sty check {#sty-check}

部署前运行 `pig sty check`（简写 `pig sty ck`）。默认执行 [`inv validate`](/zh/inventory/#inv-validate) 的静态校验，
检查 Pigsty 项目目录和控制节点上的 `ansible-playbook`、`ssh`。只有指定 `-p network` 或 `-p ssh` 才会连接目标主机。

```bash
pig sty check                            # 只做本地检查
pig sty ck -p ansible                    # 追加 ansible-inventory 解析
pig sty ck -p network                    # 追加目标主机网络连通性探测
pig sty ck -p ssh --user admin           # 追加到各主机的 SSH 登录探测
pig sty ck -p ssh --sudo                 # SSH 探测，并在各主机上执行 sudo -n true
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--profile` | `-p` | 追加检查：`ansible`、`network`、`ssh`，可用逗号组合 |
| `--user` | | SSH 用户（默认为执行命令的用户） |
| `--port` | | 探测的 SSH/TCP 端口（默认 `22`） |
| `--sudo` | | 配合 `ssh`，额外执行 `sudo -n true` |
{.full-width}

SSH 探测在每台主机上只执行 `true`（加 `--sudo` 时再执行 `sudo -n true`）。但登录失败仍会记入目标主机的
认证日志，并计入登录锁定次数。`--user` 和 `--port` 只对已选的探测生效。PIG 不会从清单中的 `ansible_user` 或 `ansible_port` 推断它们。

[草稿](/zh/inventory/#inv-desc) 会让 `check` 返回非零状态和 `ready=false`，即使静态校验已通过。
本地工具和所选的 Ansible 解析仍会检查，网络、SSH 和 sudo 探测跳过。部署后检查服务用 [`pig sty status`](#sty-status)。

只剩草稿问题时，可以按提示依次查看节点、编辑清单并重新检查。`next_actions` 中的三条命令会保留选定的项目和文件，路径中有空格也可以复制执行。
复查命令会保留已选的 Ansible 解析，不带网络、SSH 或 sudo 探测。

读取 JSON 或 YAML 时，同时看 `data.ready` 和 `data.profiles`。只有 `local` 时，通过检查仅说明本地条件已满足。
结果类型沿用 `pig.inventory.check/v1`。

## sty deploy {#sty-deploy}

先预览本次操作。项目、清单和剧本都正确时，再去掉 `--plan` 执行。

```bash
pig sty deploy --plan
pig sty deploy --plan --playbook slim.yml
pig sty deploy --plan --playbook infra.yml -H /srv/pigsty -i /srv/pigsty/candidate.yml
```

默认使用 `deploy.yml`，只有该文件缺失且未指定 `--playbook` 时才回退到 `install.yml`。
`--playbook` 只接受 `deploy.yml`、`slim.yml` 和 `infra.yml`。选择模板不会改变下一次命令的默认值。

| 场景 | 执行命令 |
|:---|:---|
| 标准安装 | `pig sty deploy` |
| 精简安装 | `pig sty deploy --playbook slim.yml` |
| 只安装监控基础设施 | `pig sty deploy --playbook infra.yml` |

预览使用与执行相同的项目、[清单来源](/zh/inventory/#source-selection)和参数。它只读本地文件，不执行清单脚本、Ansible 或目标探测，也不创建部署日志。
文本计划先列项目、清单文件、剧本和范围。
`inventory hosts` 对声明的 IPv4 主机去重，也包含与 `all` 同级的组。`direct play targets` 估算简单剧本的直接目标，控制端的 `localhost` 单列。
预览仅列出部分地址，完整成员见 [`pig inv desc -o json`](/zh/inventory/#inv-desc)。
动态清单、无法解析的主机声明、嵌套组或复杂匹配导致目标数无法确定时，显示 `deferred`。实际成员、条件和委派由 Ansible 决定。草稿和静态校验问题会在计划里提示。

> [!WARNING]
> 去掉 `--plan` 立即开始部署，可能修改目标主机和控制节点。命令没有确认提示，也不接受 `--yes`。
> 按 Ctrl+C 可中断。PIG 会把 `SIGINT` 和 `SIGTERM` 转发给 Ansible 并等待退出，已完成的改动不会回滚。

执行时用 `-i` 将选定的清单文件传给 Ansible。来源缺失会报错。
完整的 Ansible 汇总如果显示处理了零台主机，即使 Ansible 返回成功，PIG 也会报告失败。
回调不可用或事件不完整时，PIG 沿用 Ansible 的执行结果，不自动重试。

部署成功且汇总完整时，PIG 会从控制节点执行一次[服务检查](#sty-status)。只探测静态清单中本次有任务成功返回的 IPv4 主机，
包括实际参与部署的样例地址。缺少成功记录的目标标为 `unknown`。`infra.yml` 只检查基础设施，`slim.yml` 只检查 PostgreSQL 相关服务和 etcd。
中断、失败、汇总不完整或清单无法静态校验时不发起检查。原生文本模式和 `--no-status` 也会跳过检查。
如果部署期间清单内容发生变化，PIG 会跳过自动检查。核对清单后可用 `pig sty status` 手动复查。

`deploy` 的退出码反映剧本执行结果。遇到服务告警时，先看具体的主机和原因，用 `pig sty status` 单独复查。
自动化流程可检查 `data.services.status`，或用 `pig sty status` 的退出码决定是否继续。

`supabase` 的 `docker.yml`、`app.yml` 和 `vibe` 的 `juice.yml`、`vibe.yml` 等后续剧本需要单独执行。

### 查看部署进度 {#deploy-progress}

日志路径固定在面板上方，部署过程中可以直接选中复制。顶部显示开始时间、已用时间和计划进度条。
面板分为环境准备、平台配置、依赖服务和 PostgreSQL 四栏，共 24 步。
`▶` 表示正在执行，`✓` 表示已完成，`–` 表示跳过，`·` 表示尚未观察到，`!` 表示出现过异常，
`?` 表示结果尚不确定。部分错误可能已被恢复或忽略，以末尾的 Ansible 汇总为准。

`Plan` 显示在 Ansible 已加载的静态任务中走到的最远位置。跳过一个 Play 时，进度条可能一次前进多格。
动态加载任务、执行处理器或分批重复执行时，实际观察到的 `Task` 计数会增加，计划位置可以保持不动。
同一项任务在四台主机上执行只占一格。各项任务耗时差异很大，遇到长时间等待时，
可以查看当前任务耗时、仍在执行的主机数和距上次事件的时间。

只有 Ansible 成功退出、事件完整、汇总确认有主机参与执行且没有失败或不可达的主机时，进度才会达到 100%。
取不到计划、事件丢失或并行策略打乱任务顺序时，面板改为显示已观察到的任务数。

四栏面板下方的两条分隔线之间显示任务序号、耗时、等待中的主机数和距上次事件的时间。
下方标题按 `Play / 任务名` 排列，保留剧本中 `name` 的原文和大小写。任务标签靠右显示。

```text
──────────────────────────────────────────────────────────────────────────────────────────────
Task 230   elapsed 00:02   pending 1   last event 00:00 ago   Ctrl+C interrupt
──────────────────────────────────────────────────────────────────────────────────────────────
ETCD INIT  /  generate etcd config                                               [etcd_config]
IP           Nodename   Status       Module    Message
10.10.10.10  pg-meta-1  RUNNING      template  etcd.conf -> /etc/etcd/etcd.conf mode=0644 …
```

每台主机占一行，`Message` 使用剩余的整行宽度，超长时用 `…` 截断。节点名可用且空间足够时才显示。
循环任务在原行更新最近返回的包名、目录、源文件和目标路径等信息，后面是循环序号与结果。
Ansible 提供总数时显示 `item 2/3`，否则显示 `item 2`。完成后保留最后一项和处理的项数。
消息还可显示重试次数、命令返回码、HTTP 状态码、文件大小和服务状态。
面板可显示剧本中直接写出的循环项，也能识别仓库下载使用的软件包列表模板。遇到受保护的内容或无法识别的循环值时，只显示可用的状态和计数。
空间不足时先压缩面板，再汇总放不下的主机。并行策略下只汇总 Play。

主机别名优先显示其 `ansible_host` 中直接指定的 IP，节点名取自 `nodename`、节点身份任务或可用的别名。
找不到 IP 时显示 `localhost`、简短的清单主机名或 `host #N`。受保护的任务隐藏名称、标签和模块。

`Build repo` 下载软件包时，实时面板会通过独立的 Ansible 命令在参与下载的 `infra` 主机上运行 `du -sk`，
测量 `repo_home/repo_name`（默认 `/www/pigsty`）。约 2 秒后首次采样，之后每 6 秒采样一次。
例如 `812.5 MiB (+96.0)` 表示当前目录占用 812.5 MiB，比首次采样增加 96.0 MiB。
总量包含已有缓存，不能据此推算下载百分比。目录或主机无法确定、采样失败时只显示常规进度。
采样使用静态清单的私有临时副本。如果清单内容发生变化，或清单目录中有 `host_vars` 或 `group_vars`，PIG 会跳过采样。
用 `-q` 或 `--progress=plain` 可关闭采样。

汇总中的 `Playbook readiness checks` 统计剧本执行期间主库、从库和 PgBouncer 的就绪检查，
每台主机取最后一次结果。事件丢失时省略这组统计。下方的服务表来自部署结束后发起的独立检查。

### 选择输出详略 {#deploy-verbosity}

默认只刷新当前任务。想看前几项循环结果时用 `-v`，需要查看模块原始输出时用 `-vv`。
这两档都在主机表下方利用剩余空间显示最近的记录，最多 10 行。窗口变矮时优先保留当前任务和主机行。

| 选项 | 显示内容 |
|:---|:---|
| `-qqq` | 正常时静默。剧本失败时显示错误和可用的日志路径。有服务检查失败或结果未知时显示一行提示。 |
| `-qq` | 结束后显示剧本汇总、服务检查统计和日志路径。 |
| `-q` | 增加步骤面板、当前任务和主机总数等统计。逐行模式只显示 Play、步骤和异常。 |
| 默认 | 每台主机原地刷新一行，结束后列出各主机的服务状态。逐行模式显示 Play、任务、变更、重试和异常。 |
| `-v` | 增加事件窗口，按顺序保留每台主机的开始、循环项和结果。逐行模式输出这些事件。 |
| `-vv` | 将事件窗口换成 Ansible 原文。逐行模式将原文输出到标准错误。 |
| `-vvv` | 直接输出完整的 Ansible 调试信息，包括模块调用详情。 |
| `-vvvv` | 在完整输出中增加连接调试信息，适合排查 SSH 等连接问题。 |

`-q`（`--quiet`）最多重复三次，`-v`（`--verbose`）最多重复四次，两者不能混用。
PIG 会把相同数量的 `v` 传给 Ansible。`-q` 不能和 `--progress=raw` 一起使用。

文本输出中，`-vvv` 和 `-vvvv` 均强制使用 `raw`，保留 Ansible 的标准输出和标准错误，跳过部署后的服务检查。
需要同时看原文和服务检查结果时用 `-vv`。从 `-vv` 起，终端输出可能含有敏感信息。

| `--progress` | 行为 |
|:---|:---|
| `auto`（默认） | 终端实时刷新。管道、CI 和非交互环境使用逐行输出。 |
| `tui` | 请求实时刷新。标准错误被重定向或 `TERM=dumb` 时改为逐行输出。 |
| `plain` | 在标准错误中逐行打印进度，不刷新屏幕。 |
| `raw` | 直接使用 Ansible，适合需要交互的剧本或自定义配置。原始输出可能含有敏感信息。 |

JSON 和 YAML 优先于所有显示选项，只返回一个 `pig.sty.deploy/v1` 结果，不含子进程输出和日志路径。
剧本成功退出后，`data.services.status` 为 `passed`、`failed`、`unknown` 或 `skipped`。
`data.services.checks` 列出逐项结果，跳过整轮检查时请查看 `data.services.reason`。

PIG 临时加载进度回调，无需额外安装 Python 包或修改剧本。事件丢失不会触发重新部署。

如果你在 `ansible.cfg` 中设置了 `callback_plugins`，PIG 会用 `ansible-config dump --format json` 查询回调目录。
查询失败时，PIG 保留原配置，只执行一次剧本，停用进度事件。旧版控制节点如果不支持 JSON 查询，
可将回调目录用冒号分隔，写入环境变量 `ANSIBLE_CALLBACK_PLUGINS`，让自定义回调和进度面板同时生效。

### 查找 Ansible 日志 {#deploy-log}

每次启动 Ansible 时，PIG 默认将标准输出和标准错误合并保存到控制节点的 `~/.pig/logs/deploy/`，
安静模式、原生模式和结构化输出也会记录。目录权限为 `0700`，每次生成一个带时间戳的独立文件，权限为 `0600`。
实时面板在顶部打印一次 `Ansible log` 路径，逐行模式在末尾打印。`-qqq` 只在剧本失败时显示路径。
部署失败时，先查看这份日志再决定是否重跑。
日志无法创建或写入不完整时，PIG 在文本模式下发出警告，保留剧本本身的执行结果。

> [!WARNING]
> 日志和原生输出都可能包含敏感信息。使用 `--no-log` 可关闭本次部署的原文记录。
> 该选项与 PIG 的 `--log-path` 和 Ansible 自身的日志配置相互独立。日志需自行清理，分享前请先检查内容。

## sty status {#sty-status}

从控制节点复查静态清单中声明的服务。命令可独立运行，会检查整份清单中支持的服务。
使用候选清单部署时，沿用相同的 `-H` 和 `-i`。查看本机环境用 `pig status`。

```bash
pig sty status
pig sty status -H /srv/pigsty -i /srv/pigsty/candidate.yml -o json
```

每台主机占一行。`ok` 表示该项检查通过，Patroni 直接显示当前角色。
`-` 表示该服务未声明或已禁用。`failed` 和 `unknown` 的原因列在表格下方。

| 服务 | 判定依据 |
|:---|:---|
| PostgreSQL、PgBouncer | 能回应 PostgreSQL 协议握手。无需登录，不执行 SQL |
| Patroni | `/patroni` 报告运行中和可识别的角色。允许切主，按集群核对主节点数量 |
| Grafana | `/api/health` 报告数据库状态为 `ok`。遇到 301 或 302 时检查同一地址下的 `/ui/api/health` |
| VictoriaMetrics | `/health` 返回 `OK` |
| etcd | TCP 端口可达，无法据此判断集群仲裁状态 |
| Vault / OpenBao | HTTPS `/v1/sys/health` 报告已初始化且已解封，接受活动节点和备用节点 |
| MinIO / Silo | `/minio/health/cluster` 返回 HTTP 200 和空正文，默认使用 HTTPS |

清单须通过静态校验，至少声明一台主机，且所有主机键都须是明确的 IPv4 地址。
实验环境沿用模板地址时，直接运行 `pig sty status` 即可。样例地址和样例密码仍会影响[部署前的就绪检查](#sty-check)。
服务检查不使用 SSH 或登录凭据。
地址重定向、端口冲突或无法解析的变量记为 `unknown`。TLS 检查使用项目的 `files/pki/ca/ca.crt`，
缺少可用的 CA 证书时该项记为 `unknown`，不发起连接。最多并发 8 项，单项限时 3 秒，总计 30 秒。

JSON 和 YAML 的 `data.kind` 为 `pig.sty.verify/v1`，`data.status` 给出总体结论，
`data.checks` 逐项给出 `passed`、`failed`、`unknown` 或 `disabled`。
有失败项、结果不完整或没有可检查的服务时，[退出码](/zh/cmd/#automation)非零。
服务检查不覆盖应用登录、复制延迟、备份和恢复。部署前检查控制端和 SSH 请用 [`pig sty check`](#sty-check)。

### sty verify {#sty-verify}

`pig sty verify` 是 `pig sty status` 的别名，使用相同的选项、结果格式和退出码。

## sty list {#sty-list}

查看可用的 Pigsty 发行版。

```bash
pig sty list                     # 最近的版本
pig sty list all                 # 全部版本
pig sty list 4                   # 从 4.x 最新稳定版开始列出
```

版本前缀按完整的版本段匹配：`1.1` 不会匹配 `1.10`。

使用 JSON 或 YAML 时，读取 `data.result.source` 和 `data.result.releases`。版本列表与表格顺序相同，每项包含 `version`、`download_url` 和可用时的 `checksum`。
`list` 和 `get` 都为现有调用方保留 `data.captured_output`。使用默认版本时请省略版本参数，显式传入空白版本会以状态码 2 退出。

## sty get {#sty-get}

只下载 Pigsty 发行版压缩包、不解压，例如拷到离线主机上使用。

```bash
pig sty get        # 最新版本，下载到 /tmp
pig sty get {{< param pigsty_version >}}  # 指定版本
pig sty get -m     # 优先使用 pigsty.cc 镜像
```

每次下载都单独查询版本列表。国际仓库和中国仓库都返回有效列表时，优先使用国际仓库的列表。
`-m` 将压缩包地址切换到中国镜像，并保留选中列表中已有的校验和。

成功后，`data.result.releases` 只包含选中的版本。`data.result.path` 指向本地压缩包，复用校验通过的缓存时也会返回。
使用 `-m` 时，`source` 表示版本列表来源，压缩包地址以该版本的 `download_url` 为准。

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
| `info` / `i` | 检查 Grafana 健康状态；有凭据时，还会报告组织、仪表盘数量与偏好设置 |
| `list` / `ls` | 列出当前组织的所有仪表盘 |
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

- [用一条命令准备 Pigsty 控制节点](/zh/design/sty-setup/)
- [部署范围与验收](/zh/design/sty-deployment-flow/)
- [原生 sty boot](/zh/design/native-sty-boot/)
- [原生 sty conf](/zh/design/native-sty-conf/)
- [部署进度](/zh/design/deploy-progress/)
- [原生 Grafana 管理](/zh/design/native-grafana-management/)
- [复用 Pigsty 已经拥有的 CMDB](/zh/design/existing-cmdb-boundary/)
