---
title: "用一条命令准备 Pigsty 控制节点"
linkTitle: "sty setup"
date: 2026-12-12
lastmod: 2026-12-13
description: "把安装、引导和配置合并为标准流程，固定目标清单，保护已有项目，并把部署交给操作者。"
tags: [sty, inventory, install]
weight: 12
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-12<br>
> **状态：** 已在 [`4f9a25c`](https://github.com/pgsty/pig/commit/4f9a25c62986cd537635cfaf789b210ecd6fb6d1) 实现（Implemented）。发布情况见[发布历史](/zh/release/)。<br>
> **主机与剧本范围：** 已在 [`6d764c3`](https://github.com/pgsty/pig/commit/6d764c339bebe28905cafcff83640780d14ea004) 实现（Implemented），发布情况见[发布历史](/zh/release/)。<br>
> **发行包中的空证书目录：** [`f31be2f`](https://github.com/pgsty/pig/commit/f31be2f28ea64f62d86d64ce1d60531860826211) 已实现，尚未发布。<br>
> **当前参考：** [pig sty setup](/zh/sty/#sty-setup) 和 [Inventory 来源](/zh/inventory/#source-selection)<br>
> **范围：** 在一台控制节点准备一个标准 Pigsty 项目，至本地验收结束。

## 决策 {#decision}

用 `pig sty setup [CONF [IP...]]` 串起 init、boot 和 conf。三步共用一个 Home，最终清单固定为其中的
`pigsty.yml`。用户检查清单和实际剧本后自行部署。需要使用其他清单、指定离线包或只生成候选文件时，仍可分别调用各步骤。

## 背景 {#context}

[已有命令](https://github.com/pgsty/pig/blob/v1.13.0/cmd/sty.go)中，`-p` 分别表示安装目录、离线包和 SSH 端口。
[独立引导](https://github.com/pgsty/pig/blob/v1.13.0/cli/sty/boot_init.go)还会尝试补装默认目录。
直接串接三个命令会在自定义目录之外多装一个项目，也可能生成与部署实际读取的不同的清单。

[源码打包流程](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/bin/release)
会把 meta 模板复制成顶层清单。一个合法文件既可能是刚解包的样例，也可能保存着正在使用的密码。
本次操作开始前是否已有这个文件，决定了 setup 能否生成新配置。

## 备选方案 {#alternatives}

- 引入全部子命令参数会让用户重复选择路径与来源。标准流程只接受一个项目目录和一个模板。
- 依据模板名或文件内容相似度覆盖配置，可能轮换生产口令。保留已有清单，另行生成和比较候选。
- 自动执行部署会把安装控制端和更改所有目标主机合并为一次授权。部署必须单独调用。

## 契约 {#contract}

- 第一个位置参数是模板，缺省为 meta。后续参数是按顺序映射的 IPv4 地址，允许空格和逗号分隔。沿用[模板查找顺序](/zh/design/native-sty-conf/#contract)和大版本约束。
- `-v` 选择 Pigsty 版本，`-V` 选择 PostgreSQL 大版本。`-m` 统一使用中国镜像和区域。新建配置默认生成随机口令。
- `-p` 和 `-H` 指向同一个目录，冲突时拒绝执行。继承 Home 的环境和配置优先级，缺省目标为 `~/pigsty`。
  setup 拒绝 `-i` 和自定义输出文件。若实际 Inventory 指向其他位置或来源不明确，停止操作，保留原指向。
- `--plan` 只读。标明需要取得源码后才能核实的条件。交互确认只列项目、关键选项和系统变更风险。拒绝时只提示一次，退出码为 7。非交互执行使用 `--yes`。Pro 许可单独接受。
- `--progress=auto` 在交互终端按阶段分四行显示进度。原地刷新当前动作，保留各步结果和耗时，短步骤也可回看。
  `plain` 只显示摘要，`tui` 在支持的终端启用面板。计划和机器输出独立渲染。
  面板只显示预定义的动作和状态、发行版本与计数，不显示清单值或软件包管理器日志。选取地址或输入 sudo 密码时暂停刷新。
- 在线引导遵循[仓库签名契约](/zh/design/native-sty-boot/#contract)。本地离线包保留独立的信任范围。
- 仅引导阶段可提权，关闭其隐式安装步骤。沿用[引导的仓库恢复范围](/zh/design/native-sty-boot/#contract)。
  软件包、locale 和本机 SSH 的更改可能在后续失败后保留。
- 复用已有项目和清单。显式要求重写已有清单时拒绝执行。`--force` 只刷新源码，保留清单、ansible.cfg 和 PKI，不覆盖 Git 工作区。
  补建清单时允许发行包自带的空证书目录，写入前再次检查。若证书目录树中存在嵌套密钥、不可读的条目或符号链接，停止操作。
- 在提交前验证完整静态清单、控制端工具和 Ansible 解析。新清单权限为 `0600`。占位配置可供编辑，必须标示尚未就绪。
  结构化输出只含一份结果，报告阶段、未完成项和下一步，不含声明值、凭据或子进程正文。
- 只有连续声明的主机键能接收显式地址。多给地址报错，少给地址且仍有样例时标记草稿。读取项目模板后再确认实际容量。
- 终端与 `next_actions` 同步。保留显式或非默认 `-H`。新清单就绪时允许先编辑，并给出单独的部署命令。
  `slim` 和 `infra` 必须有对应的安装剧本。复用清单先建议 `deploy --plan`，草稿只提示编辑。

## 影响 {#impact}

默认入口只处理标准项目。已有动态清单继续由其权威来源维护。没有持久化项目标记，已有文件不会因重试被当成本次生成的样例。
本地验收无法证明远程主机可达。安装剧本由后续命令显式选择，见[部署范围与验收](/zh/design/sty-deployment-flow/)。

## 验证 {#verification}

运行 `go test ./cli/sty -run TestSetupReleasePKIDirectories`，核对空目录与符号链接的处理。

在实现提交上运行 `go test -count=1 ./cli/sty ./cmd -run "Test(Setup|StySetup)"`。
测试覆盖首次解包和再次执行、模板优先级与地址冲突、非默认目录、离线仓库、缺少确认、已有清单和 PKI、
并发修改、校验失败及单一脱敏结果。使用替身核对提权范围，确认没有执行部署剧本。

## 当前状态 {#status}

本决策接受了 [PIG 2.0 方向](/zh/design/pig-2-product-direction/)中的标准安装流程。
Catalog 锁定和运行状态诊断另行决策。部署结束后可单独运行 [`sty status`](/zh/sty/#sty-status)。
