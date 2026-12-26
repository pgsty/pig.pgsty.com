---
title: "pig v1.14.1"
linkTitle: "v1.14.1"
date: 2026-12-16T09:39:32+08:00
description: "拦截有歧义的恢复目标，识别清单中的类型变化，预览部署范围，并核对 Pigsty 下载包。"
tags: [inventory, sty, ext, pitr]
weight: -7
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.14.1
---

PIG v1.14.1 在恢复前拦截有歧义的事务 ID，修复了清单比较漏报变更的问题，并让脚本能直接读取 Pigsty 下载包的版本、来源和本地路径。[查看自 v1.14.0 以来的变更](https://github.com/pgsty/pig/compare/v1.14.0...v1.14.1)

## 核对恢复目标 {#recovery}

[`pig pb restore`](/v1.14/zh/pb/#pb-restore) 和 [`pig pitr`](/v1.14/zh/pitr/#recovery-target) 的 `--xid` 只接受 `1` 到 `4294967295` 之间的十进制事务 ID，且不能带前导零。PostgreSQL 可能把 `02000` 当作八进制数，回放到事务 **1024** 就停止。要恢复到事务 **2000**，请写 `--xid 2000`。

请检查恢复脚本是否会给事务 ID 补零，执行前重新核对计划。过去如果用过补零的 ID，请核对恢复日志和恢复出的数据，确认回放实际停在哪里。PIG 现在也会报告写入 PITR 操作指引时遇到的错误。

## 检查清单变更 {#inventory}

- [`pig inv diff`](/v1.14/zh/inventory/#inv-diff) 能识别 YAML 键的类型变化，包括列表内的映射。把整数键 `6379` 改为字符串键 `"6379"`，现在会显示差异。
- 命令行补全从本地 YAML 中选取无歧义的路径。若两个键写法相同，请编辑上一级映射。显式传入空选择器时，命令以退出码 2 结束。
- `pig inv edit`、`pig inv cmdb dump` 和 `pig sty conf` 在替换文件前会再次检查目标。如果其他进程已修改文件，请先核对最新内容再重试。命令元数据将 `cmdb dump` 归为写操作。

## 预览部署与核对下载包 {#sty}

[模块命令](/v1.14/zh/ops/)和服务检查会纳入与 `all` 并列声明的组。[`pig sty deploy --plan`](/v1.14/zh/sty/#sty-deploy) 无法可靠估算 play 的直接目标时，会显示 `deferred`。[`pig sty conf`](/v1.14/zh/sty/#sty-conf) 在写入前完整校验清单。使用 `-s` 或 `build/*` 模板时，会跳过本机和管理地址两处的 SSH 与 sudo 探测。`pig sty setup -s` 仍会准备控制节点。

[`pig sty get`](/v1.14/zh/sty/#sty-get) 省略版本时下载最新版。查看 `sty list` 和 `sty get` 的 JSON 或 YAML 输出，`data.result.source` 给出版本清单来源，`data.result.releases` 列出选中的版本。使用镜像时，以各版本的 `download_url` 为准。`sty get` 还在 `data.result.path` 中返回压缩包的本地路径。

## 软件包与升级 {#upgrade}

[内嵌目录](/v1.14/zh/ext/#catalog-count)增至 637 个条目。新增的 `pg_pinecone` 0.15.0 依赖 `vector`，在支持的平台上适用于 PostgreSQL 17–19。PIG 现在按需加载目录，软件包别名与 Pigsty 保持一致，PGDG APT 仓库改用 HTTPS。

在通过 RPM 或 DEB 安装的 Linux 主机上，执行 `sudo pig update -v 1.14.1`，再用 `pig version` 核对版本。本地缓存可能仍显示旧的条目数。请先备份自定义内容，再用日常运行 PIG 的账号执行 [`pig ext reload`](/v1.14/zh/ext/#ext-reload)。详见[安装指南](/v1.14/zh/install/)。

## SHA-256 校验和 {#checksums}

```checksums
49c79191cb5b1e0bfe84fced8c1fa6b570d16b466bd32c7fbe1f45eaf77a4bbc  pig-1.14.1-1.aarch64.rpm
ab6d5efeed4c4ad823288614615672ffaa4f79e4b8969cb370f747c391dc84dd  pig-1.14.1-1.x86_64.rpm
55e6b45f7eb60fe0e4ae94ae3bc15cc8e5174b36932a1a0524475fb60b00fd20  pig-v1.14.1.darwin-amd64.tar.gz
481ea3f24c20de188fe7fbcd443b0bc442c4192acb788fff62d8d2a41aabc551  pig-v1.14.1.darwin-arm64.tar.gz
1a74a753cb324e6b32fe6338b7bb51c3a860db31142f1006c646eeda4112f1e0  pig-v1.14.1.linux-amd64.tar.gz
60fe782f731787f30e1cb2380e49809840d0fe48a2c3a4e84784ab218765c3cd  pig-v1.14.1.linux-arm64.tar.gz
c9170d639747bebacef07e8bbaeec42c787cc1b8eee75356cd7911be92a291d6  pig_1.14.1-1_amd64.deb
32f225cd7eade1fbfde260d0d823b7638704cb2d6399a18d9385c5638366d9cf  pig_1.14.1-1_arm64.deb
```

[下载 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.14.1/checksums.txt)

{{< release-card >}}
