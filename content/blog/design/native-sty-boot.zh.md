---
title: "把 Pigsty 控制节点引导设计成可恢复事务"
linkTitle: "原生 sty boot"
date: 2026-08-14
lastmod: 2026-12-14
description: "为什么 pig sty boot 在提权前解析来源、分离硬失败与收尾告警，并在软件源准备失败时恢复仓库定义。"
tags: [sty, repo, install]
weight: 90
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-08-14<br>
> **状态：** 已实现并随 [pig v1.8.0](/zh/release/pig-1.8.0/) 发布。2026-11-11 的离线来源修订在 [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) 实现，已随 [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0) 发布。<br>
> 2026-12-11 的 SSH 修订已在 [`7f38447`](https://github.com/pgsty/pig/commit/7f3844738160cb5805bd74812c643fe01c742319) 实现，新建密钥默认使用 P-384，已随 [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0) 发布。<br>
> 2026-12-12 的在线仓库签名约束已在 [`4f9a25c`](https://github.com/pgsty/pig/commit/4f9a25c62986cd537635cfaf789b210ecd6fb6d1) 实现。<br>
> **项目选择：** 已在 [`20fb724`](https://github.com/pgsty/pig/commit/20fb7241046fe91d14d0f00972b18904c681a588) 实现。<br>
> **在线仓库签名与项目选择：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布。<br>
> **当前参考：** [`pig sty boot`](/zh/sty/#sty-boot)<br>
> **范围：** 准备 Pigsty 控制节点及其软件来源，不包括部署数据库集群。

## 决策 {#decision}

`pig sty boot` 应当是一套原生、能够处理失败的控制节点引导工作流。
它在提权前解析显式来源，准备在线或离线仓库，只安装必要的控制节点软件包，证明 Ansible 真正可用，
并执行有边界的收尾检查。

仓库替换具有事务语义：软件包准备失败时恢复原有仓库定义。
可选便利功能可以告警，但无效的显式输入、软件包失败和最终不可用的 Ansible 环境属于硬失败。

## 背景 {#context}

旧命令把工作委托给 Shell bootstrap 脚本，来源选择、下载、sudo 边界、仓库回滚、错误分类与结构化自动化都难以观察。
仅仅存在 `ansible-playbook` 二进制也可能产生假就绪，因为它使用的 Python 环境可能缺少必要模块。

离线安装还带来另一种歧义：控制节点已经可用时，仍可能需要为后续节点准备本地仓库。

## 考虑过的方案 {#alternatives}

- **继续调用旧脚本。** PIG 无法拥有事务，也无法可靠解释部分失败。
- **要求整个命令一开始就以 root 运行。** 显式下载与来源校验不需要权限，应在一次有边界的提权前完成。
- **把 Ansible 二进制存在视为就绪。** 可执行文件使用的 Python 环境可能缺少必要模块。
- **Ansible 已就绪时跳过仓库工作。** 用户明确指定离线来源时，仍需要准备该仓库。
- **把所有收尾检查设为硬失败。** locale 便利、本机 SSH 修复或目录初始化失败，不一定让控制节点不可用。

## 契约 {#contract}

- 显式本地路径和 URL 必须校验，失败时不能悄悄回退到在线模式；
- 自动发现的离线来源必须通过所有者与权限检查；
- 2026-11-11 修订遵循 Pigsty 当前离线包默认位置，仅当该位置不存在时回退到旧位置；
  显式路径不回退，默认候选不安全或不可读时，也不能用另一个包掩盖问题；
- 已提交的本地仓库可以优先于选定的软件包；
- 下载与受限归档解压使用原生有边界实现；
- 离线包必须包含 `pigsty/repo_complete` 完成标记；附加根目录先预检并在 `pigsty` 前 rename，
  冲突与中断残留都会使操作停止，由用户检查并清理；
- 来源解析完成后只进行一次提权，并可禁止或要求非交互提权；
- 软件包准备失败时，被替换的仓库定义可以恢复；
- 就绪检查实际执行 Ansible，并验证它会使用的 Python 模块；
- 结果区分 ready、offline、online 与 existing 模式；
- 硬失败和收尾告警使用不同结构化字段；
- bootstrap 不声称 Pigsty 部署已经成功。

在线引导为 `node` 和 `pigsty` 复用[仓库签名公钥](/zh/design/repository-signing-keys/#contract)。
引导阶段不接受上游目录中显式关闭校验的条目。无法确定所需的签名公钥、准备公钥失败或源定义存在信任冲突时，
在仓库备份、写入与安装前停止。`--keep` 的缓存刷新回退仅用于已通过签名策略检查的配置。
保留下来的无关源不纳入本次检查。离线包内重新生成的索引没有发布方签名，仍按本地仓库处理。

P-384 默认值适用于修复本机免密 SSH 时需要新建的密钥。先按 ECDSA、Ed25519、RSA 的顺序复用可用密钥对。
如果仅剩可用私钥，可以从私钥补回缺失的公钥。需要新建时，只有 `id_ecdsa` 的公私钥路径都未被占用才生成 ECDSA P-384 密钥对。
如果文件冲突导致修复失败，保留原文件并给出警告。

即使 boot 通过 `sudo` 提权，也由调用用户生成密钥、修改 `authorized_keys`。带有限制选项的授权保留原限制，
已注释停用的密钥继续停用。[OpenSSH 授权文件格式](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT)

同一时间只有一个 boot 进程能修复同一个 SSH 目录。遇到并发修复会给出警告，等前一次结束后可重试。

显式传给 `sty init` 的 `-H` 和 `-p` 必须指向同一目录。刷新已有安装时保留 `ansible.cfg`，以免切换清单来源。
`boot` 中 `-p` 指离线包。调用用户选定的项目目录随 sudo 传递。已选目录不可用时提示初始化该目录，避免在另一个位置创建默认项目。
没有选定项目时，沿用调用用户的默认目录。下一步提示和项目选择见[部署范围与验收](/zh/design/sty-deployment-flow/)。

## 影响 {#impact}

原生工作流比脚本启动器更大，但副作用与回滚状态可见。
它能够在已经可用的控制节点上继续准备离线内容，也能为自动化提供稳定结果而不隐藏可选问题。

控制节点准备好后，生成 Inventory、部署所选服务，再检查服务状态。

## 验证与演进 {#verification}

原生实现落地于 [`222616e`](https://github.com/pgsty/pig/commit/222616e)，
并在 [`74e084e`](https://github.com/pgsty/pig/commit/74e084e) 中继续收敛。
测试覆盖来源优先级、权限检查、受限解压、sudo 自重启、仓库回滚、locale 修复、Ansible/Python 就绪、
本机 SSH、初始化、告警分类与结构化结果。v1.8.0 发布页记录了交付状态。

离线包改进提交
[`8fa3abb`](https://github.com/pgsty/pig/commit/8fa3abb136ac5afeb9c58e24383c7b575a42c3b8)
保留多个通过校验的顶层仓库，继续使用 `repo_complete` 完成标记。
该改进已随 [v1.8.1](/zh/release/pig-1.8.1/) 发布。2026-11-11 的离线来源优先级修订已在 [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) 实现，回归测试覆盖首选离线包位置优先、缺失时回退旧位置，以及主候选不安全或不可读时禁止回退。

Pigsty 于 2026-12-10 将新建的本机 SSH 密钥切换到 P-384。PIG v1.12.2 生成的密钥仍为 RSA-2048。
见 [Pigsty bootstrap 变更](https://github.com/pgsty/pigsty/commit/d6fa2315258e5046b62b8922de540c3a836aaa8c) 和
[PIG v1.12.2 源码](https://github.com/pgsty/pig/blob/v1.12.2/cli/sty/boot_ssh.go#L175-L181)。

在实现 P-384 的提交上运行 `go test -race -count=1 ./cli/sty -run LocalSSH`。测试用 OpenSSH 检查新密钥，
验证已有密钥可以复用，并检查带限制选项的条目和并发修复都不会造成重复授权。

在线签名测试覆盖 APT 和 EL 软件源，并检查指定 `--keep` 后遇到签名错误仍会停止。
运行 `go test -count=1 ./cli/repo ./cli/sty -run "Test(SignedBootstrapRepositories|OnlineBootStopsOnSigningFailureEvenWithKeep)"`。

## 当前状态 {#status}

`pig sty boot` 准备控制节点。配置 Inventory 后，单独执行部署。
来源模式、环境控制与后续步骤见 [`pig sty` 文档](/zh/sty/)。
