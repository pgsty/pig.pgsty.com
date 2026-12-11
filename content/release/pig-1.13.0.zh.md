---
title: "pig v1.13.0"
linkTitle: "v1.13.0"
date: 2026-12-11
description: "管理 Mimus 19 软件包及实例，校验 PostgreSQL 成员继承的序号与角色，使用 P-384 生成本机 SSH 密钥。"
tags: [ext, inventory, sty, catalog]
weight: -5
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.13.0
---

PIG v1.13.0 支持安装 Mimus 19 软件包和管理其实例，修复了两类合法 Pigsty Inventory 被误报的问题，并调整了 `pig sty boot` 配置本机 SSH 的方式。[与 v1.12.2 的完整差异](https://github.com/pgsty/pig/compare/v1.12.2...v1.13.0)

## Mimus 19 {#mimus}

`pig install mimus` 安装内核和 contrib，加上 `mimus-extra` 可安装全部 17 个原生扩展包。两个包组均支持 EL 9/10、Debian 12/13、Ubuntu 22.04/24.04/26.04 的 x86_64 和 aarch64 平台。给 Mimus 单装 pgvector 时用 `mimus-19-vector`。通用别名 `vector` 会选择标准 PostgreSQL 的扩展包。[Mimus 包组](/zh/ext/#mimus)

```bash
pig install mimus mimus-extra --plan
pig ext import mimus mimus-extra
```

一台主机同时安装 PGDG 19 和 Mimus 19 时，PIG 根据实例 `postmaster.opts` 中记录的服务端路径选择内核，再执行启停。新数据目录需要先用所属内核的 `pg_ctl` 绝对路径启动一次。如果 Pigsty 工作目录含有 `fork/mimus` 模板，可用 `pig sty conf fork/mimus -v 19` 选用。[实例控制](/zh/pg/#service-control-commands) · [Pigsty 配置](/zh/sty/)

## Inventory 校验 {#inventory}

PostgreSQL 集群成员可从所在组、上级组或 `all.vars` 继承 `pg_seq` 和 `pg_role`，主机自身的声明优先。原样的 `build/oss.yml` 因此可以给七个独立构建集群分别使用序号 1 和 primary 角色。同一集群内重复的序号仍会报错。

数据库的 `schemas` 列表既可以写模式名，也可以写 `{name: app, owner: app_owner}` 这样的映射。可选的 `state` 取值为 `create` 或 `absent`。[Inventory 校验](/zh/inventory/#inv-validate)

## 本机 SSH {#ssh}

`pig sty boot` 优先尝试现有 ECDSA、Ed25519 和 RSA 密钥。需要生成新密钥时，以调用用户的身份创建 ECDSA P-384 密钥对。已有的密钥文件和公钥授权限制均予保留。[Pigsty 引导](/zh/sty/#sty-boot)

## 扩展目录 {#catalog}

目录仍有 632 条记录。与 v1.12.2 相比，29 条记录有变化，其中 10 条更新了扩展版本。TimescaleDB 升至 2.32.3，PGroonga 升至 4.1.1，HypoPG 升至 1.4.6，三个 Pgpool 扩展均升至 4.7.4。pgvector 的 DEB 和 RPM 包版本现均为 1.0.0。[内嵌目录](https://github.com/pgsty/pig/blob/v1.13.0/cli/ext/assets/extension.csv)

## 升级 {#upgrade}

通过 RPM 或 DEB 安装 PIG 的 Linux 主机可运行 `sudo pig update -v 1.13.0`，再用 `pig version` 确认版本。如需运行 `pig ext reload` 刷新本地目录，请先备份对 `~/.pig/extension.csv` 的自定义修改。[安装指南](/zh/install/)

## SHA-256 校验和 {#checksums}

```checksums
77256e15aabf5154ece29efe6a892fb163b583cdcaa0b48f74701206269a4eae  pig-1.13.0-1.aarch64.rpm
8b9500ebe8ed45916cbbbfb17934bf6bc61d724110e4f9eff631ee238e59aa9a  pig-1.13.0-1.x86_64.rpm
89282ccfc66410fda7ec6ce6ffd8e83f2c3a7be6eb32ffbaa41eae79e8e7ad19  pig-v1.13.0.darwin-amd64.tar.gz
db9fa75c408ab6f45df3b92543dd4952aa9434a6be9b309fa09663edcb58f007  pig-v1.13.0.darwin-arm64.tar.gz
69a7cde919f7c648971f15d822d886cc87b4920bbdd771fc4bcfac748a732703  pig-v1.13.0.linux-amd64.tar.gz
fd668088d594b66fdb4295d1012d3e6ad68dd4ea0e94fe1b7eb906ba1cce0785  pig-v1.13.0.linux-arm64.tar.gz
3eaf5964344be18ebb025bcf2668d1d91f8a20103d1543dc510feb4c864df376  pig_1.13.0-1_amd64.deb
5e3e7b7eb3321153312b0b3f75eef349f45433bac33b4ce659b883ade68e7fcb  pig_1.13.0-1_arm64.deb
```

[下载 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.13.0/checksums.txt)

{{< release-card >}}
