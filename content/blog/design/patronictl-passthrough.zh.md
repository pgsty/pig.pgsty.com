---
title: "让 Patronictl 自己说话"
linkTitle: "Patronictl 透明透传"
date: 2026-07-21
lastmod: 2026-12-06
description: "为什么 pig pt 不再镜像 Patronictl 命令树，而是只保留少量 PIG 本地辅助功能的透明启动器。"
tags: [patroni, cli]
weight: 80
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-07-21<br>
> **状态：** 已实现并随 [pig v1.6.0](/zh/release/pig-1.6.0/) 发布。按调用选择目标、计划脱敏和保留目标的后续命令已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **当前参考：** [`pig pt`](/zh/pt/)<br>
> **范围：** Patronictl 集群命令，以及 PIG 拥有的配置选择、参数设置、服务、状态和日志辅助功能。

## 决策 {#decision}

`pig pt` 是已安装 `patronictl` 的透明启动器。PIG 选择配置并分派少量本地辅助命令；
其它命令词及其后的所有参数原样传递，保留原生提示、终端行为、输出格式与退出码。

PIG 不再维护一份持续变化的 Patronictl 命令树副本。

## 背景 {#context}

镜像 Patronictl 要求 PIG 复制命令、参数、位置语法、确认方式、格式和版本相关行为。
上游接口持续演进，PIG 的副本必然漂移。同一个操作通过 `patronictl` 与 PIG 调用时可能出现不同语义。

包装器在 Pigsty 环境中仍有价值：以数据库操作系统用户选择正确配置，提供本地服务和日志工作流，
并把一小段参数设置便利语法翻译为一次原生 edit-config 调用。

## 考虑过的方案 {#alternatives}

- **继续镜像全部上游命令。** 必然滞后，并重复 Patronictl 已经拥有的校验。
- **只允许经过测试的命令白名单。** 新上游命令仍要等待 PIG 发布后才能使用。
- **把原生输出捕获成 PIG JSON。** 会破坏交互编辑、流式输出、提示、终端保真和上游 schema。
- **完全删除 `pig pt`。** 确定性配置选择与本地 Pigsty 辅助能力仍然有价值。

## 契约 {#contract}

- 第一个非选项命令词决定本地分派还是透传；
- `set`、本地服务快捷命令、`status` 与 `log` 由 PIG 拥有；
- 其它命令和剩余参数原样转发；
- `pig pt -- COMMAND ...` 显式绕过本地名称冲突；
- 包装器参数必须出现在原生命令词之前；
- 原生 help 可以在没有本地 Patroni 配置时运行；
- Patronictl 拥有交互提示、原生 `--format` 和退出码；
- 会产生原生参数歧义的 PIG 全局结构化输出被明确拒绝；
- 配置按确定顺序解析，进程以数据库系统用户运行。

## 影响 {#impact}

自动化需要采用 Patronictl 的集群名在前的位置参数语法与原生输出参数。
部分 PIG 专有别名和结果 schema 被移除。换来的好处是：新 Patronictl 功能无需等待 PIG 发布，
行为也不再依赖滞后的包装器实现。

本地 `set` 辅助功能有意保持很小：它只分类 Patroni 标量键与 PostgreSQL 参数，然后执行一次原生 edit-config。

## 验证与演进 {#verification}

重写提交为 [`6cbc23b`](https://github.com/pgsty/pig/commit/6cbc23b)。
测试覆盖 token 边界、argv 原样保留、配置优先级、数据库用户执行、原生退出码、无配置 help、
输出模式拒绝、`--` 逃逸与本地辅助命令冲突。最终 help 路径修正在 v1.6.0 前完成。

配置文件、DCS 地址和 TLS 选项现在随本次操作传递。并行转发测试为两个数据库账户分别指定配置，检查各自收到的完整参数。
`pt set` 拒绝以 `-` 开头的键名。`pt set --plan` 按分层 URL（校验主机、端口范围且路径不含 `@`）与裸 `host[:port]` 端点白名单对 `--dcs-url` 凭据脱敏（空白、不透明或歧义输入默认整体遮蔽）。当 DCS 目标被遮蔽时，计划省略可复制的后续命令。结构化 `pt status`（及其内部 `ListResult`）失败时不透传原始 `patronictl` stderr，仅返回带脱敏 DCS 地址的 PIG 诊断。
[配置选择的实现与测试](https://github.com/pgsty/pig/commit/4ae4bf6cafb509a7c60e8341c5ea73e59a6377be) · [计划 DCS 凭据脱敏](https://github.com/pgsty/pig/commit/febae60bd0a85c3eeafe6ff6a1e083f08943839a) · [脱敏加固与目标保留](https://github.com/pgsty/pig/commit/36fa552fdfecf98c22f9d6d001482adc0f06aa55) · [状态安全诊断与文本提示对齐](https://github.com/pgsty/pig/commit/b751009912273c81b034503c717343ff208bede5) · [空 `--dcs-url` 拒绝](https://github.com/pgsty/pig/commit/2daa86f3bd7ed6bc0ca77bfa398cf472d91a90c0)

配置值可能是连接串、Shell 命令或自定义 GUC 中的令牌。计划会显示删除参数的操作，以及已知设置中可识别的数值、带单位数值和布尔值。其他值在整份计划中均被遮蔽，应用步骤提示操作者重新执行原命令。如果目标可安全显示，仍会给出可复制的集群核验命令。执行时，Patronictl 接收原始值。文本提示和结构化后续动作都使用该子进程实际选中的配置文件绝对路径与系统用户。测试覆盖四种计划输出格式，以及带空格和单引号的配置路径。[设置计划与执行目标测试](https://github.com/pgsty/pig/commit/fa27925682608bb9e2e9fcbc7a66a7ca3ee1466a)

## 当前状态 {#status}

透传命令语法以 Patronictl 自身文档为准；PIG 的配置选择与本地辅助功能以 [`pig pt`](/zh/pt/) 为准。
透传命令需要 JSON 输出时，使用 Patronictl 原生 `--format json` 参数。
