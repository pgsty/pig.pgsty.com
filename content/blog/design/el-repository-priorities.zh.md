---
title: "为 EL 仓库的 DNF 优先级留出间距"
linkTitle: "EL 仓库优先级"
date: 2026-12-05
lastmod: 2026-12-06
description: "为 Pigsty、稳定版 PGDG 和发行版 RPM 仓库分配不同的优先级，让站点能够在层级之间插入自建源。"
tags: [repo, catalog]
weight: 99
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-05<br>
> **状态** EL 8–10 的仓库优先级已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **当前参考** [仓库定义](/zh/repo/#repository-definitions)。<br>
> **范围** PIG、pgext 和 Pigsty 的 RPM 仓库选包顺序。

## 决策 {#decision}

Pigsty PGSQL 使用 10，Pigsty INFRA 使用 20，稳定版 PGDG 及其 common 仓库统一使用 40。发行版仓库沿用 DNF 默认值 99。各地区镜像和两种架构使用同一套权重。

## 背景 {#context}

Rocky 10 的 AppStream 和 PGDG 都提供 `postgresql18-server`。AppStream 服务端与面向 PGDG 编译的扩展使用不同的目录。DNF 可以成功完成混装，直到 `pig pg init -v 18` 才报错。PIG v1.11.0 给 Pigsty PGSQL 和 INFRA 分别设置了相邻的 11 和 12，PGDG 使用 DNF 默认值。[已发布的仓库目录](https://github.com/pgsty/pig/blob/365bf1282fdb2319e2367740e792ba59bcc04d04/cli/repo/assets/repo.yml)

## 备选方案 {#alternatives}

只把 `pgdg18` 调到 98 能解决 EL 10 上这一次冲突，但 PGDG common 和其他稳定大版本仍与发行版处于同一优先级。托管的 AppStream 配置可以排除 PostgreSQL 包，单独使用 PIG 的用户也可以保留发行版原装的 AppStream 文件，再添加 PGDG。

## 约定 {#contract}

多个仓库提供同名包时，DNF 优先选择数字较小的源。平台可用的各个稳定版 PGDG 仓库同为 40，事务仍按指定的大版本和依赖关系选包。按需启用的内网源使用 1。EPEL、PGDG extras、nonfree、beta 和第三方源继承 DNF 默认值。站点源可以用 15 插在两个 Pigsty 源之间，用 30 排在 PGDG 前，用 60 排在发行版前。

权重写在仓库元数据中。pgext 的 RPM 目录同时供 `pgext repo` 和 `pgext gen conf` 使用。Pigsty 读取生成的平台默认值或 Inventory 中的 `repo_upstream`。PIG 单独维护带发布方签名密钥绑定的目录。各渲染器都按条目中的 `meta.priority` 写入配置。

## 影响 {#impact}

原先设为 15 的站点源会优先于 Pigsty INFRA，设为 60 的源现在排在稳定版 PGDG 之后。使用自定义目录或 Inventory 覆盖的管理员需要更新对应定义，再在节点上重新应用相关模块。托管 AppStream 对 PostgreSQL 软件包的排除规则，以及 EPEL 对 PgBouncer 的排除规则继续生效。EL 7 沿用原有 Yum 权重，Debian 和 Ubuntu 沿用各自的 APT 配置。

## 核验 {#verification}

PIG 的 `TestEmbeddedELRepositoryPriorities` 与 pgext 的 `TestEmbeddedRPMRepositoryPriorities` 核对内置目录。Rocky 10.1 的干净环境保留原装 AppStream，实际选中了 PGDG 服务端，并加载了 vector、pgcrypto 和 pgjwt。另用七个仓库提供同名 RPM 的七个版本，每次停用当前最优先的源。PIG、pgext 和 Pigsty 两条角色模板产生的配置均使 DNF 按 10、15、20、30、40、60、99 依次选包。 [PIG 仓库目录与回归测试](https://github.com/pgsty/pig/commit/9d1b608aef2e8f81250ce176d37921b15427b7b4)

## 状态 {#status}

PIG 内置的 EL 仓库目录已采用新权重。选包规则见[仓库手册](/zh/repo/#repository-definitions)，正式版本见[发布注记](/zh/release/)。
