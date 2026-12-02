---
title: "pig v0.2.0"
linkTitle: "v0.2.0"
date: 2025-02-14
description: "调整 PGDG YUM 仓库和扩展构建依赖，修正 DocumentDB 的预加载标记。"
tags: [catalog, repo, build]
weight: 49
authors: [Vonng]
release_url: https://github.com/pgsty/pig/releases/tag/v0.2.0
---

## 扩展目录 {#new-extensions}

内置目录沿用 v0.1.4 的 400 条记录。此版将 `documentdb_core` 标记为需要预加载，并调整了六条已有记录的目录 ID。

## 仓库与构建 {#extension-updates}

- PGDG YUM 定义移除 `pgdg12` 和 `pgdg12-nonfree`，PostgreSQL 13–16 的 non-free 仓库限定为 x86_64。
- `pig ext build` 调整了 EL、Debian、Ubuntu 的构建依赖，在日志中列出要安装的软件包，并移除 `-y` / `--yes` 选项。

[v0.1.4 到 v0.2.0 的源码差异](https://github.com/pgsty/pig/compare/v0.1.4...v0.2.0)

{{< release-card >}}
