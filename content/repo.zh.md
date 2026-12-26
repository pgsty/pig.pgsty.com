---
title: "pig repo"
description: "添加提供 PostgreSQL 与扩展的软件仓库，或为无法联网的主机制作离线仓库"
weight: 110
icon: fas fa-warehouse
categories: [参考]
tags: [repo]
---

PIG 要装东西，主机上得先有对的软件仓库：PGDG 提供 PostgreSQL 和常用扩展，Pigsty 仓库提供 PGDG 没有打包的
几百个扩展，操作系统仓库提供它们的依赖。手写这些仓库定义，需要为每个操作系统版本、架构和地区挑对 URL。

`pig repo` 根据内置目录替你写好这些定义，并按模块分组管理。它还能制作离线仓库：在能联网的主机上下载软件包、
打包，再到无法联网的主机上解包使用。

## 快速上手 {#quick-start}

主机自带的系统仓库可用时，添加 PGDG 与 Pigsty 仓库并刷新元数据：

```bash
pig repo add pgsql -u            # 添加 PGDG + Pigsty 仓库并刷新
pig repo add pgsql -m -u         # 同上，使用中国镜像
pig repo status                  # 查看本机当前的仓库配置
```

想让 PIG 接管全部仓库定义，例如新装的主机或镜像源已经坏掉的主机，就直接替换：

```bash
pig repo set                     # 备份全部定义，写入 node + infra + pgsql，再刷新
```

修改仓库需要 root 权限，非 root 用户下 PIG 会自动使用 `sudo`。不指定 `--region` 或 `-m` 时，PIG 会探测网络自动选择地区。

## 模块 {#modules}

模块是一组服务于同一目的的仓库。增删的单位是模块，而不是单个仓库。

| 模块 | 包含 | 适用场景 |
|:---|:---|:---|
| `pgsql` | PGDG 与 Pigsty PGSQL | 系统仓库可用，需要 PostgreSQL 和扩展 |
| `node` | 操作系统仓库：EL 的 BaseOS、AppStream、EPEL 等；Debian/Ubuntu 的 main、updates、security | 让 PIG 一并管理系统仓库 |
| `infra` | Pigsty Infra：监控与基础设施工具、PIG 本身、部分 PostgreSQL 分支内核 | 运行 Pigsty 或需要这些工具 |
| `all` | `node` + `infra` + `pgsql` | `repo add`、`repo set` 不带模块时的默认值 |
| `pgdg` | 仅 PGDG | 不需要 Pigsty 扩展仓库 |
| `pigsty` | 仅 Pigsty Infra 与 PGSQL | 不需要 PGDG |
| `local` | Pigsty 内网仓库 | 管理节点通过 HTTP 在 `/pigsty/` 提供软件包 |
{.full-width .wide .expand}

可选模块用于添加第三方仓库：`extra`（PGDG non-free、TimescaleDB、Citus）、`beta`（PostgreSQL 20 的 PGDG 测试仓库）、
`percona`（带 pg_tde 的 Percona PostgreSQL）、`groonga`（PGroonga）、`llvm`、`nginx`、`docker`、`grafana`、`haproxy`、
`redis`、`mongo`、`mysql`、`kube`、`gitlab`。

在 EL9、EL10 的 `x86_64` 主机上，使用 `pig repo add extra -u` 启用包含 `pgdg19-nonfree` 的可选仓库组，可安装 `db2_fdw_19` 和 `oracle_fdw_19` 等包。

并非每个仓库在所有平台上都存在，例如 PGDG 没有为 EL 8 发布 PostgreSQL 19 软件包。PIG 只保留适用于本机操作系统版本和架构的仓库，
用 `pig repo list` 查看本机的结果。Pigsty 当前的 EL 部署基线为 9.9 和 10.3。PGDG 镜像继续为 9.8 和 10.2 主机同步兼容仓库。
EL 8–10 的内置 EPEL 定义排除 `pgbouncer`，以便从 PostgreSQL 仓库安装。Debian 11 的历史安装使用 PGDG 官方签名的 `bullseye-pgdg` 归档，该归档已停止更新。需要旧版系统库的主机还应配置匹配的 [Debian 归档](https://archive.debian.org/)。

## 追加还是替换 {#trust-and-configuration-ownership}

修改仓库有两种方式，选哪种决定了之后由谁管理这些文件。

- `repo add` 写入所选模块的文件，其他仓库定义一律不动。适合给别人管理的主机补上 PostgreSQL 仓库。
- `repo set` 把现有定义全部移到备份目录，写入所选模块，再刷新元数据；中途失败时 PIG 会恢复备份。
  适合让 PIG 全权管理主机的仓库配置。`repo add -r` 效果相同，只是不刷新元数据。

| 平台 | 模块文件 | 备份目录 |
|:---|:---|:---|
| EL | `/etc/yum.repos.d/<module>.repo` | `/etc/yum.repos.d/backup/` |
| Debian / Ubuntu | `/etc/apt/sources.list.d/<module>.list` | `/etc/apt/sources.list.d/backup/` |
{.full-width}

如果这些文件由 Ansible 等工具管理，请在那个工具里修改定义，否则它下次运行时会覆盖 PIG 写入的内容。

APT 按 URI 和 suite 合并软件源。同一个 Release 的信任选项必须一致。重新添加的模块采用新策略。
保留的源若与它冲突，PIG 会在写入公钥和仓库定义前报错。迁移方法见[签名密钥](#repo-key)。

遇到仅 root 可读的 APT `.list` 或 `.sources` 文件时，用 `sudo -H pig repo add pgsql` 追加仓库，让 PIG 能检查这些源是否冲突。
使用 `sudo -H` 时，PIG 从 root 的 `~/.pig/repo.yml` 读取自定义目录。

## 查看仓库 {#inspect-repositories}

### repo list {#repo-list}

列出本机操作系统和架构上可用的模块与仓库。

```bash
pig repo list                    # 按本机过滤
pig repo list all                # 列出全平台目录条目
```

在 Linux 上，JSON 和 YAML 的 `modules` 按本机系统和架构选择，加 `all` 后，`repos` 列出全部条目及各自的模块和可用状态。在 macOS 上，默认的 `repos` 是 `[]`。加 `all` 可以浏览全部条目，每条都标为本机不可用，`modules` 提供跨平台的模块名称。

### repo info {#repo-info}

显示各地区 URL、元数据和按默认地区渲染的目录定义。添加源时，`--region`、`-I` 及本机已有的发行版密钥环共同决定最终写入的内容。

```bash
pig repo info pgsql
pig repo info pgdg pigsty
```

`repo info all` 展示的是目录中 `pigsty`、`pgdg` 和 `node` 的合集。写入仓库文件时，`repo add all` 和 `repo set all` 展开为 `node`、`infra` 和 `pgsql` 三个模块。

### repo status {#repo-status}

列出本机的仓库文件。在 Debian 和 Ubuntu 上，`repo_files` 包括 `/etc/apt/sources.list` 以及
`/etc/apt/sources.list.d/` 下的 `.list` 和 Deb822 `.sources` 文件，已禁用的定义也会列出。
在 APT 上，`active_repos` 列出包缓存里的网络仓库地址。用 `apt-cache policy` 查看软件包优先级和本地 `file:` 源。

```bash
pig repo status
```

## 修改仓库 {#change-repositories}

### repo add {#repo-add}

添加模块，保留其他定义。不指定模块时添加 `all`。

```bash
pig repo add pgsql -u            # 添加一个模块并刷新元数据
pig repo add pgdg pigsty         # 多个模块（也可用逗号分隔）
pig repo add all extra -u        # 核心模块，再加第三方扩展仓库
pig repo add all -ru             # 先备份移走全部定义，再添加并刷新
pig repo add pgsql --region europe
pig repo add local -I 192.0.2.10 -u  # 使用管理节点上的 HTTP 仓库
```

| 参数 | 说明 |
|:---|:---|
| `-u, --update` | 添加后刷新软件包元数据 |
| `-r, --remove` | 先备份并移除全部现有定义 |
| `-m, --mirror` | 使用中国镜像，等同 `--region china` |
| `--region` | 选择目录中的地区，如 `default`、`china` 或 `europe`。省略时根据网络探测 |
| `-I, --admin-ip` | 仓库 URL 中 `${admin_ip}` 对应的 IPv4 地址，默认 `127.0.0.1` |
{.full-width}

EL、Debian 和 Ubuntu 的内置 `local` 模块都通过 HTTP 访问 80 端口上的仓库，可用 `--admin-ip` 指定地址。
默认地址指运行 PIG 的这台机器。要使用磁盘上的离线包，请用 [`repo boot`](#repo-boot)。
两个命令写入同一个 `local.repo` 或 `local.list` 文件。

### repo set {#repo-set}

备份全部现有定义，写入所选模块，然后刷新元数据，等同 `repo add -ru`。别名：`overwrite`。

```bash
pig repo set                     # node + infra + pgsql
pig repo set node,pgsql          # 只要系统仓库、PGDG 和 Pigsty 扩展仓库
pig repo set all docker -m       # 加上 Docker，使用中国镜像
```

`repo set` 与 `repo add` 一样支持 `--admin-ip`、`--region` 和 `-m`。在 Debian 和 Ubuntu 上，备份也包括 `/etc/apt/sources.list`。

### repo rm {#repo-rm}

预览或移除仓库定义。

```bash
pig repo rm pgdg --plan          # 查看准备删除的文件路径
pig repo rm pgdg                 # 在终端确认后删除
pig repo rm node pigsty -yu      # 在脚本里删除两个模块并刷新缓存
pig repo rm                      # 把当前定义移入备份目录
```

带模块名时，EL 上删除对应的 `.repo`，Debian 和 Ubuntu 上删除对应的 `.list`，直接删除前没有备份。`all` 选中 `node`、`pgsql`、`infra` 三个模块。目标本来就不存在也算成功。如果同名 Deb822 `.sources` 文件仍在，输出会给出它的路径。

JSON 和 YAML 模式执行具名删除时需要 `-y`。缺少确认会以状态码 7 退出，并给出保留原参数的预览和执行命令。无参数的 `repo rm` 与 `repo set` 一样自动备份，已有同名备份会被覆盖。用 `pig repo rm --plan` 可逐一查看来源和目的路径。

### repo update {#repo-update}

刷新软件包元数据：EL 上执行 `dnf makecache`（EL 7 为 `yum makecache`），Debian 和 Ubuntu 上执行 `apt-get update`。

```bash
pig repo update
```

## 仓库定义 {#repository-definitions}

PIG 的内置目录是 [`cli/repo/assets/repo.yml`](https://github.com/pgsty/pig/blob/v{{< param source_version >}}/cli/repo/assets/repo.yml)。
其中每个仓库都写明了支持的操作系统版本、架构，以及各地区的 URL。`--region` 选择对应地区的 URL，
某个仓库没有该地区的 URL 时退回 `default`。

要修改仓库定义，把自己的目录放到 `~/.pig/repo.yml`，格式参照上面的文件。该文件存在时，PIG 用它代替内置目录。
在同一操作系统版本、同一架构上可用的仓库必须各用一个名称。

内网仓库 URL 里写 `${admin_ip}` 就能用 `-I` 指定地址。写明的 HTTP 地址或 `file:` 路径按目录原值使用，
包括旧 EL 目录里的 `file:///www/pigsty`。

在 EL 上，内置仓库通过以下 DNF 设置选择软件包。

- PGDG、Pigsty 以及 `nginx`、`percona`、`mysql`、`redis` 仓库设置了 `module_hotfixes=1`，AppStream 中的 DNF 模块流不会屏蔽它们的包。
- `node` 模块中的 `appstream` 仓库排除了 `postgresql*` 和 `libpq*`，发行版自带的 PostgreSQL 不会与 PGDG 的包冲突。
- 托管的 EPEL 仓库排除 `pgbouncer`。

在 EL 8–10 上，多个已启用仓库提供同名包时，DNF 优先选择数值较小的仓库。

| DNF 优先级 | 内置仓库 |
| --- | --- |
| 1 | 按需启用的 `pigsty-local` |
| 10 | `pigsty-pgsql` |
| 20 | `pigsty-infra` |
| 40 | `pgdg-common` 和当前平台可用的稳定版 PGDG 大版本仓库 |
| 99（DNF 默认值） | 发行版源、EPEL，以及 PGDG extras、nonfree、beta 等可选仓库 |

站点可以用 `meta.priority` 插入自建源。例如，15 排在 INFRA 前面，30 排在 PGDG 前面，60 排在发行版源前面。
已有站点源若设为 15，INFRA 从 12 调为 20 后，该站点源就会优先于 INFRA。
在 EL 10 上，即使同时启用优先级为 99 的发行版 AppStream，PG18 服务端也会取自 PGDG，与扩展共用 `/usr/pgsql-18`。

已有节点要应用新权重，请先更新正在使用的自定义目录，再按该节点的地区执行 `pig repo add pgsql infra --region <region>`。

### repo reload {#repo-reload}

同时向 repo.pigsty.io 和 repo.pigsty.cc 请求目录，把首个通过解析的响应写入当前用户的 `~/.pig/repo.yml`。
要把新地址应用到已有的 PIG 托管源，按对应模块和地区再执行一次 `pig repo add`。

```bash
pig repo reload
```

该命令会覆盖 `~/.pig/repo.yml`。有本地修改的话先备份；删除该文件即可回到当前 PIG 版本内置的目录。

EL 上使用 v1.11.0 的用户应先升级 PIG 二进制，再重载公共目录。旧程序读取当前目录时，可能把字面量 `${admin_ip}` 写进本地源 URL，或漏写 TimescaleDB 校验元数据所需的公钥。

升级后，重载旧目录缓存即可移除 ClickHouse 服务端源条目。清理主机上已有的 `click.repo` 或 `click.list`，先执行 `pig repo rm click --plan` 核对路径，再执行 `pig repo rm click -y`。PostgreSQL 扩展 `pg_clickhouse` 仍在扩展目录中。

## 签名密钥 {#repo-key}

执行 `pig repo add pgsql -u` 时，会先准备 Pigsty 和 PGDG 各自的公钥，再写入源文件并刷新索引。

| 来源 | 校验方式 |
|:---|:---|
| Debian、Ubuntu 系统仓库 | PIG 通常写入 `/usr/share/keyrings/` 下的发行版归档密钥环。追加内置系统源时，若保留的源具有相同 URI 和 suite，PIG 沿用其指向同一密钥环的路径。旧源使用 APT 默认信任库时，两条定义都省略 `signed-by`。 |
| 其他在线 APT 源 | `signed-by` 指向 `/etc/apt/keyrings/pig/` 下对应发布方的公钥。APT 验证 Release 签名，再依据校验和验证索引和软件包。 |
| 在线 RPM 源 | `gpgcheck=1` 校验 RPM 包签名，`gpgkey` 指向 `/etc/pki/rpm-gpg/pig/` 下的公钥，由 DNF 或 Yum 使用。 |
| EL 上的 TimescaleDB | 上游采用 `repo_gpgcheck=1` 和 `gpgcheck=0`。DNF 验证元数据签名，再按元数据校验包摘要。GitLab 同时开启两项校验，分别提供元数据与软件包签名公钥。 |
| `pigsty-local` 与 `repo boot` | 离线流程生成无签名索引。选择这个源意味着信任本地软件包或提供它的内网服务。 |
{.full-width}

PIG 只安装所选仓库的公钥。所选仓库引用未知公钥时，PIG 在改动源文件前报错。切换区域镜像时沿用原发布方的签名。
PIG 检查启用的 APT 源是否有信任冲突，跳过已禁用的 Deb822 条目。
刷新结果以包管理器的退出状态为准。`repo set` 刷新失败时，PIG 恢复原有仓库文件，保留已安装的公钥。
仓库设置了 `skip_if_unavailable=1` 时，DNF 可以跳过不可用仓库并返回成功，即使本次替换只选了这一个仓库。
APT 遇到网络错误也可能返回成功。如果需要让这类错误触发回滚，请在执行 `repo set` 前将
`APT::Update::Error-Mode "any";` 写入 APT 配置。

**升级已有主机。** 升级 PIG 后，重新添加主机上已配置的模块。如果 `infra`、`pigsty`、`pgsql` 共用一个 APT Release，一次执行 `pig repo add infra pigsty pgsql -u`。只配置了 `pgsql` 的主机可执行 `pig repo add pgsql -u`。若冲突来自管理员维护的源，PIG 会指出文件路径。
可以调整该源的签名配置。需要接管整台主机的仓库时，可用 `repo set` 统一替换。

**自定义目录。** 例如 `key: pgdg-apt` 会引用内置的 PGDG APT 公钥。自有密钥可通过 APT 的 `meta.signed-by` 或 EL 的
`meta.gpgkey` 指定，每条定义任选一种方式。APT 的 `meta.signed-by` 支持绝对路径密钥环文件和 40 位十六进制 OpenPGP 指纹。末尾的 `!` 要求签名密钥精确匹配。输入可用逗号或空格分隔，写入时保留顺序，指纹转为大写，各项用逗号连接。同一 URI 和 suite 如有多条定义，签名项顺序需一致。APT 沙箱用户（默认为 `_apt`）需要能读取公钥，并能遍历各级父目录。
EL 上的多把公钥可用空格或逗号分隔。DNF 或 Yum 在校验元数据或软件包时，将公钥导入相应的密钥库。
旧目录中没有声明公钥的条目，如果仓库名和默认上游 URL 与内置定义匹配，会继承对应的签名策略，显式关闭校验的条目除外。
如需免签，省略 `key` 并配置原生信任选项。
内网镜像若自行重新签名，应配置自己的公钥。

自定义仓库开启 `repo_gpgcheck=1` 并显式指定 `meta.gpgkey` 时，DNF 首次导入元数据公钥会要求确认。
DNF 4 从 `[main]` 读取 `assumeyes`。无人值守部署时，先核对公钥指纹，再按仓库 ID 确认导入。下面的模块名和仓库 ID 都是 `corp`。

```bash
pig repo add corp
sudo dnf -y --disablerepo='*' --enablerepo=corp makecache
```

**更新公钥。** 上游公钥随 PIG 二进制发布。升级 PIG 后重新添加相应模块，即可安装续期后的公钥。`repo reload` 更新仓库定义。
发行版的归档公钥由系统密钥环包更新。指纹复核与 RPM 密钥轮换见[设计记录](/zh/design/repository-signing-keys/)。

内置的 `kube` 仓库跟踪 Kubernetes v1.36。续期后的公钥指纹不变，有效期至 2029-02-22。升级 PIG 后，先用 `pig repo info kube` 核对仓库定义，备份对模块文件所做的定制。沿用原区域执行 `pig repo add kube -u`，即可重写模块文件、安装续期公钥并刷新元数据。已安装的 Kubernetes 软件包不受影响。

## 离线仓库 {#offline-repository}

对于无法联网的主机，先在一台操作系统版本和架构都相同、可以联网的主机上制作仓库，再打成一个包带过去：

```bash
# 在联网的构建主机上
pig repo add pgsql -u
pig ext import -v 18 pg18 pgsql-common postgis vector   # 下载包及依赖到 /www/pigsty
pig repo create                                   # 建索引并标记完整
pig repo cache                                    # 打包为 /var/tmp/pkg.tgz
```

把 `/var/tmp/pkg.tgz` 复制到目标主机，然后：

```bash
pig repo rm                      # 可选：移走主机访问不到的在线仓库定义
pig repo boot                    # 解包到 /www/pigsty，并添加为本地仓库
pig repo update
pig install -v 18 pg18 postgis vector
```

如果要离线安装的是 Pigsty 本身，[`pig sty boot`](/zh/sty/#sty-boot) 会替你完成目标主机上的这些步骤。

### repo create {#repo-create}

把一个装满软件包的目录建成本地仓库。默认目录在 Linux 上是 `/www/pigsty`，在 macOS 上是当前目录。

```bash
pig repo create                  # /www/pigsty
pig repo create /srv/repo        # 其他目录
```

`PATH` 中有 [`sow`](https://sow.pgsty.com/zh/docs/reference/cli/create/) 时，PIG 调用
`sow create --pigsty --timeout 10m`。这十分钟是等待目录锁的时限。SOW 报错时命令随即退出。
SOW 处理目录顶层的 RPM 和 DEB，清理 i386 的 DEB 包和 Patroni 3.0.4 包，最后把剩余包的 SHA-256 写入 `repo_complete`。

未安装 SOW 时，EL 使用 `createrepo_c`，Debian 和 Ubuntu 使用 `dpkg-dev` 提供的 `dpkg-scanpackages`。
这些后端各有自己的清理规则，清单使用 MD5。macOS 需要安装 SOW。`repo cache` 和 `repo boot` 只检查
`repo_complete` 标记是否存在。分发离线包之前，请另行核对清单中的校验和。

### repo cache {#repo-cache}

把 `/www` 下的仓库打成离线包。

```bash
pig repo cache                   # 打包为 /var/tmp/pkg.tgz
pig repo cache pigsty docker     # pigsty 加上 /www 下的另一个仓库
pig repo cache -d /srv -p /tmp/pkg.tgz
```

| 参数 | 说明 |
|:---|:---|
| `-d, --dir` | 存放仓库的目录（默认 `/www/`） |
| `-p, --path` | 输出的离线包（默认 `/var/tmp/pkg.tgz`） |
{.full-width}

离线包必须包含带 `repo_complete` 文件的 `pigsty` 仓库，所以列出仓库时要把 `pigsty` 写上。
指定了但不存在的仓库会被跳过并在结果中报告。不接受符号链接。打包失败时，输出路径上已有的离线包保持不变。

### repo boot {#repo-boot}

解开离线包，并把它注册为本地仓库。

```bash
pig repo boot                    # 把 /var/tmp/pkg.tgz 解到 /www
pig repo boot -p /mnt/pkg.tgz    # 其他离线包
pig repo boot -d "./weekly repo" # 相对于当前目录的目标路径
```

| 参数 | 说明 |
|:---|:---|
| `-p, --path` | 要读取的离线包（默认 `/var/tmp/pkg.tgz`，不存在时找 `/tmp/pkg.tgz`） |
| `-d, --dir` | 目标目录（默认 `/www/`） |
{.full-width}

PIG 先解到临时目录，再把仓库移到位，然后用绝对文件 URL 注册 `<目标目录>/pigsty`。
EL 将定义写入 `/etc/yum.repos.d/local.repo`，Debian 和 Ubuntu 写入 `/etc/apt/sources.list.d/local.list`。之后请执行 `pig repo update`。

- `<目标目录>/pigsty` 已经是完整仓库时，PIG 直接沿用它。要替换就先把旧目录移走。
- 如果解包会覆盖已有路径，PIG 会停止。上次运行中断的话，把残留目录移走后重试。
- 从默认路径自动找到的离线包必须属于 root（或在 `sudo` 下属于你本人），且其他用户不可写，否则 PIG 拒绝使用。用 `-p` 显式指定的文件不做这项检查。

## 设计记录 {#design-records}

- [自动安装 Pigsty 仓库公钥](/zh/design/automatic-pigsty-repo-key/)
- [仓库签名公钥](/zh/design/repository-signing-keys/)
- [内网仓库地址](/zh/design/intranet-repository-address/)
