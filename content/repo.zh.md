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
{.full-width .wide .expand}

可选模块用于添加第三方仓库：`extra`（PGDG non-free、TimescaleDB、Citus）、`beta`（开发分支为 PostgreSQL 20 预留的 PGDG 测试仓库）、
`percona`（带 pg_tde 的 Percona PostgreSQL）、`groonga`（PGroonga）、`llvm`、`nginx`、`docker`、`grafana`、`haproxy`、
`redis`、`mongo`、`mysql`、`click`（ClickHouse）、`kube`、`gitlab`。

并非每个仓库在所有平台上都存在，例如 PGDG 没有为 EL 8 发布 PostgreSQL 19 软件包。PIG 只保留适用于本机操作系统版本和架构的仓库，
用 `pig repo list` 查看本机的结果。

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

在 Debian 和 Ubuntu 上，同一 URI 和 suite 的所有源必须使用相同的信任选项（`trusted`、`signed-by`），否则 APT
会拒绝整个源列表。因此 `repo add` 会沿用已有的策略，比如 `pig sty boot` 开启的签名校验。已有定义彼此冲突时，
PIG 在写入任何文件之前停止；请先理顺这些定义，或者用 `repo set` 整体替换。

## 查看仓库 {#inspect-repositories}

### repo list {#repo-list}

列出本机操作系统和架构上可用的模块与仓库。

```bash
pig repo list                    # 按本机过滤
pig repo list all                # 完整目录，不过滤
```

### repo info {#repo-info}

显示模块或仓库的定义：各地区的 URL、元数据，以及 PIG 将写入的 `.repo` 或 `.list` 文件内容。

```bash
pig repo info pgsql
pig repo info pgdg pigsty
```

`repo info all` 展示的是目录中 `pigsty`、`pgdg` 和 `node` 的合集。写入仓库文件时，`repo add all` 和 `repo set all` 展开为 `node`、`infra` 和 `pgsql` 三个模块。

### repo status {#repo-status}

显示主机上当前配置的仓库文件。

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
```

| 参数 | 说明 |
|:---|:---|
| `-u, --update` | 添加后刷新软件包元数据 |
| `-r, --remove` | 先备份并移除全部现有定义 |
| `-m, --mirror` | 使用中国镜像，等同 `--region china` |
| `--region` | `default`、`china` 或 `europe`；省略时根据网络探测 |
{.full-width}

### repo set {#repo-set}

备份全部现有定义，写入所选模块，然后刷新元数据，等同 `repo add -ru`。别名：`overwrite`。

```bash
pig repo set                     # node + infra + pgsql
pig repo set node,pgsql          # 只要系统仓库、PGDG 和 Pigsty 扩展仓库
pig repo set all docker -m       # 加上 Docker，使用中国镜像
```

`repo set` 与 `repo add` 一样支持 `--region` 和 `-m`。在 Debian 和 Ubuntu 上，备份也包括 `/etc/apt/sources.list`。

### repo rm {#repo-rm}

移除仓库定义。

```bash
pig repo rm                      # 把全部定义移到备份目录
pig repo rm pgdg                 # 删除 pgdg 模块的文件
pig repo rm node pigsty -u       # 删除两个模块并刷新元数据
```

不带参数时，`repo rm` 把所有仓库文件移到备份目录，与 `repo set` 的备份相同。带模块名时，只删除这些模块的文件；
`all` 指的是 `node`、`infra`、`pgsql` 三个模块的文件，而不是主机上的全部文件。删除一个本来就没配置的模块也算成功。

### repo update {#repo-update}

刷新软件包元数据：EL 上执行 `dnf makecache`（EL 7 为 `yum makecache`），Debian 和 Ubuntu 上执行 `apt-get update`。

```bash
pig repo update
```

## 仓库定义 {#repository-definitions}

PIG 的内置目录是 [`cli/repo/assets/repo.yml`](https://github.com/pgsty/pig/blob/main/cli/repo/assets/repo.yml)。
其中每个仓库都写明了支持的操作系统版本、架构，以及各地区的 URL。`--region` 选择对应地区的 URL，
某个仓库没有该地区的 URL 时退回 `default`。

要修改仓库定义，把自己的目录放到 `~/.pig/repo.yml`，格式参照上面的文件。该文件存在时，PIG 用它代替内置目录。

在 EL 上，有两项设置会影响你装到哪些包：

- PGDG、Pigsty 以及 `nginx`、`percona`、`mysql`、`redis` 仓库设置了 `module_hotfixes=1`，AppStream 中的 DNF 模块流不会屏蔽它们的包。
- `node` 模块中的 `appstream` 仓库排除了 `postgresql*` 和 `libpq*`，发行版自带的 PostgreSQL 不会与 PGDG 的包冲突。

### repo reload {#repo-reload}

从 repo.pigsty.io 下载最新的仓库目录（失败时改用 repo.pigsty.cc），保存到 `~/.pig/repo.yml`。

```bash
pig repo reload
```

该命令会覆盖 `~/.pig/repo.yml`。有本地修改的话先备份；删除该文件即可回到当前 PIG 版本内置的目录。

## 签名密钥 {#repo-key}

EL 默认用 `gpgcheck=0` 关闭 RPM 包签名校验。Debian 和 Ubuntu 默认用 `trusted=yes` 信任 APT 仓库元数据。添加新源时，同一 URI 和 suite 已有相容的信任设置，`repo add` 会沿用它。

所选模块包含 `pigsty-infra` 或 `pigsty-pgsql` 时，PIG 可以在本地安装内嵌的 Pigsty 公钥，也可以复用已有密钥文件。

| 平台 | 公钥文件 |
|:---|:---|
| EL | `/etc/pki/rpm-gpg/RPM-GPG-KEY-pigsty` |
| Debian / Ubuntu | `/etc/apt/keyrings/pigsty.asc` |
{.full-width}

在线模式下，[`pig sty boot`](/zh/sty/#sty-boot) 会在公钥就位后为所选 Pigsty 仓库开启校验。EL 使用 `gpgcheck=1`，Debian 和 Ubuntu 使用 `signed-by` 并去掉 `trusted=yes`。

使用自定义 `~/.pig/repo.yml` 时，可在 EL 仓库的 `meta` 下设置 `gpgcheck: 1` 和 `gpgkey`。Debian 和 Ubuntu 可设置 `trusted: "no"`，并用 `signed-by` 指向密钥文件。新源只设 `signed-by` 时，默认的 `trusted=yes` 仍然生效。

对 `pigsty-infra` 和 `pigsty-pgsql`，显式引用的密钥必须可用，PIG 才会写入定义。使用隐式公钥时，如果准备失败，PIG 会告警并对这些定义关闭校验。[仓库密钥策略](/zh/design/automatic-pigsty-repo-key/)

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
pig repo boot -d /srv            # 其他目标目录
```

| 参数 | 说明 |
|:---|:---|
| `-p, --path` | 要读取的离线包（默认 `/var/tmp/pkg.tgz`，不存在时找 `/tmp/pkg.tgz`） |
| `-d, --dir` | 目标目录（默认 `/www/`） |
{.full-width}

PIG 先解到临时目录，再把仓库移到位，然后写入指向 `/www/pigsty` 的本地仓库定义：EL 上是 `/etc/yum.repos.d/local.repo`，
Debian 和 Ubuntu 上是 `/etc/apt/sources.list.d/local.list`。之后请执行 `pig repo update`。

- `/www/pigsty` 已经是完整仓库时，PIG 直接沿用它，不解包。要替换就先把旧目录移走。
- 目标路径已存在时，PIG 停止。上次运行中断的话，把残留目录移走后重试。
- 从默认路径自动找到的离线包必须属于 root（或在 `sudo` 下属于你本人），且其他用户不可写，否则 PIG 拒绝使用。用 `-p` 显式指定的文件不做这项检查。

## 设计记录 {#design-records}

- [自动安装 Pigsty 仓库公钥](/zh/design/automatic-pigsty-repo-key/)
