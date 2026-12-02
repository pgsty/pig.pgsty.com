---
title: "pig v1.6.1"
linkTitle: "v1.6.1"
date: 2026-07-30
description: "pig v1.6.1 刷新了内置的扩展目录，并将内嵌的 Pigsty 版本对齐到 4.5.0。"
tags: [catalog, ext, install, repo]
weight: 11
authors: [Vonng]
release_url: https://github.com/pgsty/pig/releases/tag/v1.6.1
---

`pig` v1.6.1 是 [v1.6.0](/zh/release/pig-1.6.0/) 之上的维护版本：没有新增命令，也没有参数变更，
这次发布的重点是二进制里自带的那份扩展目录。

## 变更内容 {#what-changed}

- **扩展目录刷新**：内置的 `extension.csv` 记录了发布时的软件包版本。
  如果本机已有有效的 `~/.pig/extension.csv`，PIG 优先读取本地目录。
- **Pigsty 版本对齐到 4.5.0**：PIG 内嵌 Pigsty 4.5.0。`pig status` 联网查询最新 Pigsty 版本，查询失败时才使用这个内嵌值。
- **版本号同步**：构建元数据与 `pig update` 的版本字符串一并更新。

v1.6.1 发布包内置目录含 562 条记录，稳定支持的 PostgreSQL 主版本为 14–18。
具体软件包的可用性取决于 PostgreSQL 主版本、发行版和处理器架构。
运行 `pig ext reload` 后，这份发布快照可能会被更新的在线目录替换。

## 升级方式 {#upgrading}

```bash
pig update -v 1.6.1        # 从旧版本升级到此版本
```

在 Linux 上全新安装此版本时，将版本号传给安装脚本。

```bash
curl -fsSL https://repo.pigsty.cc/pig | bash -s 1.6.1   # 中国大陆镜像
curl -fsSL https://repo.pigsty.io/pig | bash -s 1.6.1   # 全球站点（Cloudflare CDN）
```

如果只想刷新目录、不升级二进制，也可以：

```bash
pig ext reload             # 把最新目录下载到 ~/.pig/extension.csv
```

完整版本历史见 [发布注记](/zh/release/)。

## 校验和 {#checksums}

```checksums
088e62bf7c64dbbe1d66cb54e6a6971e4d245e76ac0b9ab9de2280053b692e77  pig-1.6.1-1.aarch64.rpm
11b81f43754bcd7691752025ff0a95aa39745883d1cc17183e81fd357f50f5d3  pig-1.6.1-1.x86_64.rpm
f0512d26fd934a9ac7b0bf5aba22aba151991a4edcc8e995441f79f66fc6080a  pig-v1.6.1.darwin-amd64.tar.gz
595f122c210b1e5a5211de5b397bfcf2a803179f52a97aa38e68e8c567381533  pig-v1.6.1.darwin-arm64.tar.gz
d6c0ad7784c8df33539d60cb22259bb1b6f92a6fc26543f4384448dd630a83fd  pig-v1.6.1.linux-amd64.tar.gz
017fbae1c32858b5438514685e45959ceaeb6bf29ae11ecf0496b52d00908627  pig-v1.6.1.linux-arm64.tar.gz
571bc16bc8490190935ecb6d8dde9c5827e63eced0b7bbd05cfad1e4363e385b  pig_1.6.1-1_amd64.deb
54010b414aaf3971c435db714d5e1c0e039f30a11adf95a902040e177f911fa6  pig_1.6.1-1_arm64.deb
```

{{< release-card >}}
