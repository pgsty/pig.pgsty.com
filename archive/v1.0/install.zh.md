---
title: "安装"
description: "安装并验证 PIG v1.0.0 正式发行包或可执行文件，更新与卸载"
weight: 30
icon: "fas fa-download"
categories: ["任务"]
tags: ["install", "repo"]
---

在 Debian 或 Ubuntu 上安装 PIG v1.0.0，选用本次发行的 DEB。在 Enterprise Linux 上选用 RPM。两种包都把 `pig` 安装到 `/usr/bin`。各系统和架构的文件见[本版下载](/zh/download/)。

## 安装 Linux 软件包 {#linux-packages}

在可写目录中执行与系统对应的一组命令。需要 `curl` 和 sudo 权限。

### Debian 或 Ubuntu {#deb}

```bash
deb="pig_1.0.0-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.0.0/$deb"
sudo dpkg -i "./$deb"
dpkg-query -W pig  # 应显示已装的包版本 1.0.0-1
```

### Enterprise Linux {#rpm}

```bash
rpm_file="pig-1.0.0-1.$(uname -m).rpm"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.0.0/$rpm_file"
sudo rpm -Uvh "./$rpm_file"
rpm -q pig  # arm64 应显示 pig-1.0.0-1.aarch64
```

DEB 文件名中的架构为 `amd64` 或 `arm64`，RPM 则为 `x86_64` 或 `aarch64`。

如果从源码构建的 PIG 查到的软件包版本有出入，可对照发行包的[内嵌目录](/zh/ext/#catalog-count)。

## 从发行压缩包安装 {#download-release-artifacts}

只需要独立可执行文件时可用 tar 包。以下为 Linux ARM64 的命令。先校验下载文件，解压到新目录，再将可执行文件装入 `PATH`。

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v1.0.0/pig-v1.0.0.linux-arm64.tar.gz
printf '%s  %s\n' 08207dfedd6f72745631596a3d3293de65cc12e1544956a643d1da2165d2c876 pig-v1.0.0.linux-arm64.tar.gz | sha256sum -c -
dest=$(mktemp -d)
tar -xzf pig-v1.0.0.linux-arm64.tar.gz -C "$dest"
sudo install -d /usr/local/bin
sudo install -m 0755 "$dest/pig" /usr/local/bin/pig
```

`sha256sum` 应显示 `pig-v1.0.0.linux-arm64.tar.gz: OK`。运行 `/usr/local/bin/pig version` 可检查刚装好的可执行文件。

其他文件可对照[本次发行的 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.0.0/checksums.txt)。macOS 使用 `shasum -a 256`。

### Apple Silicon {#macos}

```bash
curl -fLO https://github.com/pgsty/pig/releases/download/v1.0.0/pig-v1.0.0.darwin-arm64.tar.gz
dest=$(mktemp -d)
tar -xzf pig-v1.0.0.darwin-arm64.tar.gz -C "$dest"
sudo install -d /usr/local/bin
sudo install -m 0755 "$dest/pig" /usr/local/bin/pig
pig ext info vector  # 在 macOS 上查看扩展信息
```

Intel Mac 选用 `darwin-amd64` 压缩包。用 PIG 安装 PostgreSQL 或扩展软件包需要[受支持的 Linux 主机](/zh/intro/#linux-compatibility)。

## 安装脚本 {#script-installation}

同期安装脚本 `https://repo.pigsty.io/pig`（国内镜像 `https://repo.pigsty.cc/pig`）会识别 Linux 软件包格式。不传版本号会下载最新版。要复现本版，请使用上面的固定制品地址。

## 从已配置的软件仓库安装 {#repository-installation}

主机已配置 Pigsty Infra 仓库时，先列出仓库中可用的版本。APT 源为 `https://repo.pigsty.io/apt/infra generic main`，RPM 源为 `https://repo.pigsty.io/yum/infra/$basearch`。确认列表里有目标版本，再运行相应的安装命令。

```bash
apt-cache madison pig  # 列出 Debian 软件包版本
sudo apt-get install pig=1.0.0-1
```

```bash
dnf --showduplicates list pig  # 列出 RPM 版本
sudo dnf install pig-1.0.0-1
```

要在新主机上配置 Pigsty Infra，请选择与包管理器匹配的软件源定义。同期手册的 APT 配置使用 `trusted=yes`，DNF 配置使用 `gpgcheck=0`，都直接信任镜像提供的软件包，不校验软件包签名。

### 配置 APT {#apt-repository}

```bash
echo 'deb [trusted=yes] https://repo.pigsty.io/apt/infra generic main' | sudo tee /etc/apt/sources.list.d/pigsty-infra.list
sudo apt-get update
```

### 配置 DNF {#rpm-repository}

```bash
sudo tee /etc/yum.repos.d/pigsty-infra.repo >/dev/null <<'EOF'
[pigsty-infra]
name=Pigsty Infra
baseurl=https://repo.pigsty.io/yum/infra/$basearch
enabled=1
gpgcheck=0
module_hotfixes=1
EOF
sudo dnf makecache
```

如果当前仓库已不提供所需版本的软件包，请使用上面的固定发行文件。

## 更新 PIG 或扩展目录 {#update}

```bash
sudo pig update -v 1.0.0  # 从镜像请求指定版本的 PIG
```

Linux 上的 `pig update` 下载安装包并调用 RPM 或 DEB 安装工具。省略 `-v` 会选择最新版。加 `--region china` 使用国内镜像。通过 tar 包安装的可执行文件可按上面的解压步骤替换。

`pig ext reload` 下载新的扩展目录到 `~/.pig/extension.csv`。要按发行时的内嵌目录查询，请使用没有下载过目录副本的用户目录。

## 卸载 PIG {#uninstall}

```bash
sudo apt remove pig  # 通过 DEB 安装
sudo dnf remove pig  # 通过 RPM 安装
sudo rm /usr/local/bin/pig  # 仅用于上面的 tar 包安装路径
```

按安装方式选择一条执行。已装的 PostgreSQL、扩展软件包以及 `~/.pig/` 下的用户配置均会保留。

## 从源码构建 {#build-from-source}

准备 Git、Make 和[发行版 go.mod](https://github.com/pgsty/pig/blob/dc8f34366373bd913182ecb71c6eee09ed589e92/go.mod) 指定的 Go 工具链。

```bash
git clone --branch v1.0.0 --depth 1 https://github.com/pgsty/pig.git
cd pig
git rev-parse HEAD  # dc8f34366373bd913182ecb71c6eee09ed589e92
GOWORK=off make build
./pig version
```

[快速上手](/zh/start/) 演示安装 PostgreSQL 并在测试数据库中启用扩展。

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [同期手册](https://github.com/pgsty/pigsty.cc/blob/e5ed3e870e5392619273ab6ac693838e3e656184/content/docs/pig/install.md)
