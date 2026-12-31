---
title: "安装"
linkTitle: "安装"
description: "在 Linux 或 macOS 上安装、升级和卸载 pig：安装脚本、软件仓库、发布压缩包或源码构建"
weight: 30
icon: fas fa-download
categories: [任务]
tags: [install, repo]
---

PIG 是一个没有运行时依赖的单文件程序。[下载页](/zh/download/)提供稳定版 PIG v{{< param version >}}。安装脚本默认使用所选镜像上的最新版本。装完用 `pig version` 核对版本。要固定版本，可使用 [v1.14.1](/v1.14/zh/install/) 或 [v1.13.0](/v1.13/zh/install/) 安装指南中的命令。也可以[从源码构建](#build-from-source)当前版本。

| 方式 | 适用场景 |
|:---|:---|
| [安装脚本](#script-installation) | 想在 Linux 主机上马上装好，一条命令 |
| [软件仓库](#repository-installation) | 希望 `apt upgrade` 或 `dnf update` 顺带升级 PIG |
| [发布压缩包](#download-release-artifacts) | 在 macOS 上，或主机无法执行安装脚本 |
| [源码构建](#build-from-source) | 要修改 PIG，或构建尚未发布的提交 |
{.full-width}

## 安装脚本 {#script-installation}

```bash
curl -fsSL https://repo.pigsty.cc/pig | bash     # 中国大陆镜像
curl -fsSL https://repo.pigsty.io/pig | bash     # 全球
```

脚本检测 CPU 架构，下载匹配的 RPM 或 DEB 包，再用 `rpm` 或 `dpkg` 安装，因此需要 root 或
`sudo`。装完检查一下：

```bash
pig version
```

要安装某个特定版本，把版本号作为参数传入：

```bash
curl -fsSL https://repo.pigsty.cc/pig | bash -s {{< param version >}}
```

## 软件仓库 {#repository-installation}

PIG 发布在 [Pigsty Infra 仓库](https://pigsty.cc/docs/repo/infra/)中。添加一次之后，系统包管理器
就会像对待其他软件包一样安装和升级 PIG。下例使用中国大陆镜像，其他地区可将域名换成 `repo.pigsty.io`。

运行 `apt-cache policy pig` 或 `dnf --showduplicates list pig` 可查看仓库提供的版本。要安装稳定版 v{{< param version >}}，可使用上方的[指定版本安装命令](#script-installation)。

如果之前使用了 `pigsty-infra.list` 或 `pigsty-infra.repo`，启用下面的签名配置时一并停用旧的 Pigsty Infra 条目，只保留一份活动定义。

```bash {tab="APT (Debian / Ubuntu)" group="install-pig-repository" value="apt" copy="all"}
(
  set -e
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT
  curl -fsSL https://repo.pigsty.cc/key -o "$key"
  printf '%s  %s\n' {{< param pigsty_key_sha256 >}} "$key" | sha256sum -c -
  sudo install -D -m 0644 "$key" /etc/apt/keyrings/pig/pigsty.asc
  sudo tee /etc/apt/sources.list.d/infra.list >/dev/null <<'EOF'
deb [signed-by=/etc/apt/keyrings/pig/pigsty.asc] https://repo.pigsty.cc/apt/infra generic main
EOF
  sudo apt-get update
  sudo apt-get install pig
)
```

```bash {tab="DNF (EL)" value="dnf" copy="all"}
(
  set -e
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT
  curl -fsSL https://repo.pigsty.cc/key -o "$key"
  printf '%s  %s\n' {{< param pigsty_key_sha256 >}} "$key" | sha256sum -c -
  sudo install -D -m 0644 "$key" /etc/pki/rpm-gpg/pig/pigsty.asc
  sudo tee /etc/yum.repos.d/infra.repo >/dev/null <<'EOF'
[pigsty-infra]
name=Pigsty Infra for $basearch
baseurl=https://repo.pigsty.cc/yum/infra/$basearch
enabled=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/pig/pigsty.asc
module_hotfixes=1
EOF
  sudo dnf install pig
)
```

上述命令先核对公钥文件的 SHA-256 摘要，再安装公钥。主密钥指纹为
`9592 A7BC 7A68 2E73 3337 6E09 E793 5D8D B9BD 8B20`。装好 PIG 后，添加仓库时会自动准备相应的公钥。[仓库签名密钥](/zh/repo/#repo-key)

## 发布压缩包 {#download-release-artifacts}

在[下载页](/zh/download/#packages)或 [GitHub Release](https://github.com/pgsty/pig/releases/tag/v{{< param version >}})
选择与系统匹配的文件：

| 系统 | 格式 | 架构名称 |
|:---|:---|:---|
| EL | RPM | `x86_64`、`aarch64` |
| Debian、Ubuntu | DEB | `amd64`、`arm64` |
| Linux | tar.gz | `amd64`、`arm64` |
| macOS | tar.gz | `amd64`（Intel）、`arm64`（Apple Silicon） |
{.full-width}

解压后把 `pig` 可执行文件放到 `PATH` 中的某个目录。以 Apple Silicon 为例：

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v{{< param version >}}/pig-v{{< param version >}}.darwin-arm64.tar.gz
tar -xzf pig-v{{< param version >}}.darwin-arm64.tar.gz
sudo mkdir -p /usr/local/bin
sudo install -m 0755 pig /usr/local/bin/pig
pig version
```

当前版本提供 [SHA-256 校验和](https://github.com/pgsty/pig/releases/download/v{{< param version >}}/checksums.txt)，
Linux 上用 `sha256sum`、macOS 上用 `shasum -a 256` 比对。

在 macOS 上，PIG 可以查询扩展目录、编辑 Pigsty 配置清单，以及执行其他不需要安装 Linux 软件包
的命令。PostgreSQL 软件包需要装在[受支持的 Linux 主机](/zh/intro/#linux-compatibility)上。

## 升级 {#update}

在 Linux 上，`pig update` 从镜像下载独立的 RPM 或 DEB。APT 和 YUM 索引中的版本可能稍晚更新。升级前请查看 [v{{< param version >}} 发布说明](/zh/release/pig-{{< param version >}}/)。

```bash
sudo pig update            # 下载并安装最新正式版软件包
sudo pig update -v {{< param version >}}  # 指定版本
sudo pig update -m         # 从国内镜像下载
pig version
```

在 macOS 上或通过压缩包安装时，请下载对应架构的 [新版压缩包](#download-release-artifacts)，核对 SHA-256 后替换 `pig`，再运行 `pig version`。PIG v1.15.0 在 macOS 上执行 `pig update` 时提示的 `/get` 脚本用于下载 Pigsty 源码，不能用来升级 PIG。

扩展目录有自己的更新节奏，往往比 PIG 发版更频繁。不升级 PIG 也能单独刷新：

```bash
pig ext reload
```

它把目录元数据下载到 `~/.pig/`，不会动已安装的软件包。

## 卸载 {#uninstall}

```bash
sudo apt remove pig              # 以 DEB 安装
sudo dnf remove pig              # 以 RPM 安装
sudo rm /usr/local/bin/pig       # 以压缩包安装到此路径
```

卸掉 PIG 后，PostgreSQL 和扩展照常运行。如需一并清除下载的目录文件，删除 `~/.pig/`。

## 源码构建 {#build-from-source}

构建当前源码需要 Git、Make，以及 [go.mod](https://github.com/pgsty/pig/blob/v{{< param version >}}/go.mod) 中指定的 Go 版本。

```bash
git clone --branch v{{< param version >}} https://github.com/pgsty/pig.git
cd pig
make build
./pig version
```

`make build` 生成适用于当前平台的 `./pig`。要构建开发版，请把克隆命令中的 `v{{< param version >}}` 换成 `main`。未打标签的开发版会在版本号中标明 `-dev` 和提交 ID。发布用的 RPM、DEB 和 tar.gz 由 GoReleaser 构建。

下一步：按[快速上手](/zh/start/)安装 PostgreSQL 并启用第一个扩展。
