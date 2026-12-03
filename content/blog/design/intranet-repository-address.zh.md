---
title: "通过 HTTP 访问 Pigsty 内网仓库"
linkTitle: "内网仓库地址"
date: 2026-12-03
lastmod: 2026-12-03
description: "EL 和 Debian 上的 local 模块都通过 HTTP 访问管理节点，离线启动则直接注册磁盘目录。"
tags: [repo, catalog]
weight: 91
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-03<br>
> **状态** Implemented，地址展开见 `1b6e677`，替换时的刷新检查见 `a0c1422`。<br>
> **当前参考** [添加仓库](/zh/repo/#repo-add)与[离线启动](/zh/repo/#repo-boot)。<br>
> **范围** `pig repo add`、`pig repo set` 中的仓库地址，以及内置的 `local` 模块。

## 决策 {#decision}

EL、Debian 和 Ubuntu 的内置 `local` 模块统一通过 HTTP 访问仓库。用 `-I` 或 `--admin-ip` 指定管理节点的 IPv4 地址，默认值为 `127.0.0.1`。

## 背景 {#context}

v1.11.0 的 EL 目录使用 `file:///www/pigsty`，DEB 目录则使用 Pigsty 的模板变量 `${admin_ip}`。经 Pigsty 部署时，Ansible 会填入地址。独立执行 PIG 会把占位符原样交给 APT，APT 把它当作主机名解析。[EL 目录](https://github.com/pgsty/pig/blob/365bf1282fdb2319e2367740e792ba59bcc04d04/cli/repo/assets/repo.yml#L2) · [DEB 目录](https://github.com/pgsty/pig/blob/365bf1282fdb2319e2367740e792ba59bcc04d04/cli/repo/assets/repo.yml#L48)

## 备选方案 {#alternatives}

两端都用文件源，每个客户端就得各存一份仓库。若 EL 只在显式传参时切换到 HTTP，显式指定默认值 `-I 127.0.0.1` 与省略参数就会访问不同的仓库。

## 行为契约 {#contract}

PIG 先按目录原始定义匹配签名策略并选出地区 URL，再替换其中的 `${admin_ip}`。APT 信任冲突检查与写文件使用同一个具体地址。固定 URL 按原值使用。内网源在 APT 上使用 `trusted=yes`，在 EL 上使用 `gpgcheck=0`。

用 `repo set` 或 `repo add -ru` 替换仓库且只选中 `pigsty-local` 时，刷新必须能访问该源。DNF 重新验证元数据，并在本次调用中将源不可达视为错误。Yum 3 下载失败时可能沿用旧索引，因此先清除这个仓库的元数据缓存。刷新失败后，PIG 恢复原有仓库配置。EL 日常安装软件包时仍按目录中的 `skip_if_unavailable` 设置处理。

`repo boot` 通过文件 URL 注册解包目录，HTTP 服务启动前即可使用。两种操作写入本平台同一个 `local` 模块文件。

## 影响 {#impact}

EL 客户端使用新版内置目录刷新内网源或从中安装包时，需要能通过 HTTP 访问仓库。旧目录若明确写了 `file:///www/pigsty`，仍会使用该目录及原有信任设置。要切换到 HTTP，把这一项改为地址模板即可。使用官方目录的节点也可在升级 PIG 后刷新目录。旧版 PIG 会把占位符直接写入文件。

## 验证 {#verification}

以下命令在源码提交 `a0c14229ec2b224b0b84c31b095199ddb0ec995e` 上验证地址展开和替换回滚，并生成 Linux 验收用的二进制。

```sh
go test ./cli/repo ./cmd -run 'Test(LocalRepoAdminIP|InvalidRepoAdminIP|RepoAdminIP|LocalReplacementRequiresFreshMetadata)'
probe_dir=$(mktemp -d)
for arch in arm64 amd64; do
    CGO_ENABLED=0 GOOS=linux GOARCH="$arch" go build -mod=readonly -trimpath -o "$probe_dir/pig-$arch" .
done
```

在 Debian 12 与 Rocky 9 的隔离容器中，用 `1b6e677` 的 Linux arm64 构建执行 `pig repo set local -I 127.0.0.2 --region default`。APT 从指定回环地址取得软件包索引，DNF 从同一地址取得 primary 元数据。两端省略地址与显式指定 `127.0.0.1` 时，生成的文件逐字相同。

在 barn 的 Debian 13 和 Rocky 9.9 虚拟机上，分别用 `repo set local -I` 指向对端，APT 和 DNF 从对端下载了 DEB 包和 RPM 包。两端缓存 HTTP 索引后关闭服务，再执行替换均返回 PIG 错误码 `110805`。两台虚拟机都恢复了原来的文件源，离线仍能查到测试包。CentOS 7 amd64 容器中的 Yum 3 也通过了冷缓存和热缓存两种回滚测试。

## 当前状态 {#status}

实现已通过原生包管理器验证。已发布的版本见[发布注记](/zh/release/)。
