---
title: "pig repo"
description: "添加提供 PostgreSQL 与扩展的软件仓库，或为无法联网的主机制作离线仓库"
weight: 110
icon: fas fa-warehouse
categories: [参考]
tags: [repo]
---

PGDG 提供 PostgreSQL 和常用扩展，Pigsty 补充更多软件包，系统依赖由发行版仓库提供。用 `pig repo`（别名 `r`）为本机配置软件源，也可以把联网主机准备好的仓库带到离线主机。

## 快速上手 {#quick-start}

主机已有可用系统源时，先查看 PostgreSQL 软件源，再将它们追加到现有配置。

```bash
pig repo info pgdg               # 查看本系统对应的地址及仓库定义
pig repo add pgsql -u            # 写入软件源并刷新索引
pig repo status                  # 检查本机实际配置
```

修改系统仓库或刷新包索引需要 root 或 sudo 权限。要让 PIG 接管新主机的软件源，使用 [repo set](#repo-set)。

## 模块 {#modules}

一个模块可将多个软件源写入同一个文件。PIG 会按本机发行版、版本和 CPU 架构筛选条目。用 `repo list` 查看本机各模块包含哪些仓库。

| 模块 | 提供的软件包 |
|:---|:---|
| `pgdg` | PGDG 上游的服务端、客户端和扩展 |
| `pgsql` | PGDG 与 Pigsty 的 PostgreSQL 扩展仓库 |
| `pigsty` | Pigsty 的基础设施和 PostgreSQL 扩展仓库 |
| `node` | 发行版基础软件、依赖库和系统更新 |
| `infra` | 基础设施与监控工具 |
| `extra` | 附加厂商仓库，包括适用于本机的 TimescaleDB 软件源 |
| `all` | 默认模块，写入 `node,pgsql,infra` |

要在支持的平台上测试 PostgreSQL 19 beta，请添加 `beta` 模块。PG 14–18 稳定版使用 `pgsql`。

## 追加还是替换 {#trust-and-configuration-ownership}

`repo add` 写入所选模块的文件。`repo set` 和 `repo add -r` 会先将原有仓库定义移入备份目录。如果这些文件平时由其他工具管理，也要修改该工具中的配置。

| 系统 | 模块配置文件 | 备份目录 |
|:---|:---|:---|
| EL | `/etc/yum.repos.d/<模块>.repo` | `/etc/yum.repos.d/backup/` |
| Debian / Ubuntu | `/etc/apt/sources.list.d/<模块>.list` | `/etc/apt/sources.list.d/backup/` |

替换前会先核对模块，后续写入或刷新索引失败时，PIG 尝试恢复本次备份的配置。重试前请检查回滚结果和实际启用的文件。普通追加操作中，某个模块失败时，其他已成功写入的模块可能保留。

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

### repo status {#repo-status}

显示主机上当前配置的仓库文件。

```bash
pig repo status
```

## 修改仓库 {#change-repositories}

### repo add {#repo-add}

传入一个或多个模块名，也可用逗号分隔。无参数时选 `all`。`-u`（`--update`）表示写入后刷新索引，`-r`（`--remove`）表示写入前先备份原配置。

```bash
pig repo add pgdg pigsty -u      # 添加两个模块的配置文件
pig repo add pgdg --region china # 指定使用国内地址
pig repo add pgsql -m -u         # 使用镜像并刷新索引
```

`-m / --mirror` 明确选择内置的 `china` 定义，PGDG 优先使用腾讯云镜像。`--region default` 或 `--region europe` 可选对应区域。省略区域时 PIG 探测网络，缺少指定区域地址的条目回退到默认地址。

普通的 `repo add … -u` 先写配置再刷新索引。若刷新失败，新写的文件仍在启用目录中。请检查文件及其仓库地址，再运行 `pig repo update`。

### repo set {#repo-set}

要让 PIG 接管主机软件源时使用 `set`，别名为 `overwrite`。替换时移走哪些文件，见[仓库备份与恢复](#repo-rm)。

```bash
pig repo set                     # 备份并写入默认模块，刷新索引
pig repo set node,pgsql          # 替换为系统源和 PostgreSQL 源
```

`set` 会自动刷新索引。

### repo rm {#repo-rm}

直接执行 `pig repo rm` 会备份符合条件的配置文件。指定模块名时只处理所选配置文件。移除软件源不会卸载已安装的软件包。

在 Debian 和 Ubuntu 上，备份会将 `/etc/apt/sources.list.d/` 下的 `.list` 和 Deb822 格式的 `.sources` 文件都移到 `/etc/apt/sources.list.d/backup/`。 若顶层 `/etc/apt/sources.list` 非空，PIG 会将其移到 `/etc/apt/sources.list.d/backup/.pig-root-sources.list`，在原处留下空文件。 恢复顶层文件时，用 `ls -a` 查看这份隐藏备份。

```bash
pig repo rm pgdg -u              # 移除指定模块并刷新
```

`all` 会展开为默认模块文件名。要备份主机上匹配的全部仓库文件，请省略所有参数。

### repo update {#repo-update}

`pig repo update` 刷新选包使用的仓库索引。在 EL 8/9 上调用 `dnf makecache`，在 Debian 和 Ubuntu 上调用 `apt-get update`。如果某个仓库报错，解决后再从该仓库装包。

## 仓库定义 {#repository-definitions}

可用的本地仓库目录 `~/.pig/repo.yml` 优先于内嵌目录。每一项记录所属模块、发行版、架构和各区域的地址。[内嵌仓库定义](https://github.com/pgsty/pig/blob/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f/cli/repo/assets/repo.yml)

EL 8 及以上的 PGDG 和 Pigsty 仓库通过 `module_hotfixes=1` 绕过 DNF 模块过滤。BaseOS、AppStream 和 EPEL 保留原生过滤。生成 EL 7 的 YUM 文件时会省略这个 DNF 选项。这里的 EL 7 兼容仅指仓库定义，包括 x86_64 上归档的 CentOS 7、EPEL 软件源以及适用的 Pigsty、PGDG 条目。

### repo reload {#repo-reload}

`pig repo reload` 下载当前仓库目录并写入 `~/.pig/repo.yml`。请先另存自定义条目。要重新使用内嵌目录，可移走这个文件。要把新定义写入本机配置，需再执行相应的 `repo add` 或 `repo set`。

## 签名密钥 {#repo-key}

选择 Pigsty 仓库时，会在本机准备内嵌公钥，离线时也能执行。EL 写到 `/etc/pki/rpm-gpg/RPM-GPG-KEY-pigsty`，Debian、Ubuntu 写到 `/etc/apt/keyrings/pigsty.asc`。只选 `pgdg` 或 `node` 会跳过这一步。内置定义在 EL 上使用 `gpgcheck=0`，在 APT 上使用 `trusted=yes`。要对 Pigsty 源启用签名校验，可在公钥就绪后执行 `pig sty boot`。

默认公钥准备失败时，PIG 给出警告，并在关闭校验的状态下继续。配置显式要求某把密钥时，准备失败会中止写入。APT 的 `signed-by` 使用密钥环绝对路径，EL 会导入显式指定的 `gpgkey`。

## 离线仓库 {#offline-repository}

在一台与目标系统版本、架构相同的联网主机上准备离线包。索引目录应专用于准备分发的软件包。

```bash
pig ext import vector -v 18      # 将软件包和依赖下载到 /www/pigsty
```

```bash
pig repo create                  # 为 /www/pigsty 生成索引
pig repo cache                   # 将仓库打包到 /tmp/pkg.tgz
```

将 `/tmp/pkg.tgz` 复制到离线主机。可放到相同路径，或用 `repo boot -p` 指定实际位置。

```bash
pig repo boot                    # 解包并配置本地软件源
pig repo update                  # 读取本地索引
pig ext add vector -v 18         # 为该主版本安装软件包
```

### repo create {#repo-create}

`pig repo create /srv/repo` 为一个软件包目录创建索引，也可传入多个目录逐个处理。Linux 默认目录是 `/www/pigsty`。生成的文件包括 `repo_complete` 完成标记和系统包管理器使用的索引。

优先使用 PATH 中的 `sow`。Linux 找不到它时，改用 `createrepo_c` 或 `dpkg-dev` 提供的 `dpkg-scanpackages`。macOS 必须安装 `sow`，默认在当前目录操作。使用 `sow` 时，一个目录只放一种包格式。

SOW 会清理 i386 DEB 等不需要的包，生成 SHA-256 清单。`annobin-docs` 等文档 RPM 可保留。传统后端生成 MD5 清单。分发前请核对包的校验和。

### repo cache {#repo-cache}

`pig repo cache` 将 `/www/pigsty` 打包到 `/tmp/pkg.tgz`。位置参数指定要包含的顶层目录。`-d /srv` 选择父目录，`-p /mnt/pkg.tgz` 指定输出文件。不同系统版本和架构请分别保存。

```bash
pig repo cache pigsty docker     # 归档 /www/pigsty 和 /www/docker
```

归档中必须包含 `pigsty` 及其中的普通文件 `repo_complete`。可选目录缺失会报告，符号链接会被拒绝。打包失败时保留原输出文件。

### repo boot {#repo-boot}

`pig repo boot -p /mnt/pkg.tgz` 将指定归档解到 `/www`，`-d` 可更改目标目录。默认输入为 `/tmp/pkg.tgz`。EL 会将 `pigsty` 目录写入 `local.repo`，Debian 和 Ubuntu 写入 `local.list`。随后刷新包索引。

PIG 先解到暂存目录，检查 `pigsty/repo_complete` 后才移入目标位置。若目标已有完整仓库，会直接复用，即使包中另有其他仓库也会跳过解包。遇到目标路径冲突会中止，重试前请先检查残留目录。

## 设计记录 {#design-records}

- [自动安装 Pigsty 仓库公钥](https://pig.pgsty.com/zh/design/automatic-pigsty-repo-key/)

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/repo.zh.md)
