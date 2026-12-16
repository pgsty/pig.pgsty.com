---
title: "把 Pigsty 的部署范围和验收结果说清楚"
linkTitle: "部署范围与验收"
date: 2026-12-12
lastmod: 2026-12-16
description: "区分模板能填的地址、清单声明的主机、剧本实际处理的目标和部署后可观察的服务。"
tags: [sty, inventory, cli]
weight: 13
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-12<br>
> **状态：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布（Released）。初版流程已在 [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64) 实现。<br>
> **服务状态修订：** 2026-12-13，[`3368962`](https://github.com/pgsty/pig/commit/3368962722e64fe05f02c8343bab841774fcb9fe) 增加按主机分列的状态表，[`d2769c6`](https://github.com/pgsty/pig/commit/d2769c6f2fa7c92e5004bc96a3c405b925a81c5c) 增加部署后的独立检查。<br>
> **就绪检查入口** 已于 2026-12-13 在 [`3c49786`](https://github.com/pgsty/pig/commit/3c49786d707eaad6bcc4125284f636f6e48e7598) 中实现。部署前用 [`sty check`](/zh/sty/#sty-check)，部署后用 [`sty status`](/zh/sty/#sty-status)。<br>
> **2026-12-15 修订** 预览范围、草稿引导与发行包元数据。已随 [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1) 发布。<br>
> **当前参考：** [Pigsty 安装](/zh/sty/)、[清单中的实例](/zh/inventory/#inv-desc)、[确认规则](/zh/cmd/#plan-and-confirm)<br>
> **范围：** 控制节点上从选模板到部署后验证的一次操作。无需保存上次命令的状态。

## 决策 {#decision}

每一步只回答操作者当前需要判断的问题。模板决定可以填哪些参数，清单描述期望的主机，剧本决定执行范围，部署后检查提供当下的服务观测。
保留 [setup 的停止点](/zh/design/sty-setup/)和[部署进度的单次执行契约](/zh/design/deploy-progress/)。无需为了查看清单而运行 Ansible，也无需为了重做验收而重新部署。

## 背景 {#context}

同一个地址可以同时出现在三个组、多个变量和一段注释中。替换了几处文本，不能说明新增了几台主机。
例如给单机模板三个地址可能只改变一台主机。给 `ha/citus` 一个地址后，其余声明仍可能指向示例环境。
另一种误判来自 Ansible。没有主机匹配时进程可能成功退出。即使剧本确实改过主机，结束时的回调也无法证明服务现在仍然可用。

## 备选方案 {#alternatives}

- 记录上次模板并自动挑选剧本。清单可以来自 Git、手工编辑或 `-i` 指定的候选文件，历史选择可能早已失效。
- 用 `ansible-playbook --list-hosts` 做预览。动态清单和插件可能在预览时执行代码。静态计划可以明确标出无法解析的部分。
- 让服务检查失败直接改变部署退出码。控制节点可能访问不到一项正常运行的服务。共用一个退出码会诱使自动化脚本为了重试只读检查而再次执行部署。
- 只提供手动检查。操作人员看完剧本汇总仍需另跑一次命令才能判断服务状态。部署后对确认过的目标自动检查，保留单独复查整份清单的入口。
- 将就绪检查留在 `inv` 下，用户很难从名字区分 `check` 和 `validate`。同一份有效清单换一台控制节点，就绪结果可能改变。文件校验归 `inv`，部署条件归 `sty`。

## 契约 {#contract}

- [`sty template`](/zh/sty/#sty-template) 使用本地项目的模板查找和版本规则。没有模板目录时只提供明确标注的内置示例。`setup` 依据主机键分配连续地址，超量报错，残留样例标为草稿。
- [`inv desc`](/zh/inventory/#inv-desc) 沿用 [Pigsty 首页](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/nginx/index.html.j2#L603-L652) 的排法，每个节点一行。分组预览容易漏掉同机部署的实例。实例名只用静态可读的标识和序号拼出，组成员和草稿详情留在结构化结果中。
- [`sty check`](/zh/sty/#sty-check)（`ck`）包含 [`inv validate`](/zh/inventory/#inv-validate) 的默认校验，并检查项目目录和本地工具。仅显式选择网络或 SSH 检查时才连接目标。`sty status`（`st`）复查服务。Grafana 用 `sty gf i` 查基本信息，用 `sty gf ls` 列出仪表盘。
- `sty check` 和 `inv desc` 使用相同的草稿判断规则。草稿可以通过静态校验，但不能通过就绪检查，也不触发目标探测。样例地址判断是启发式的，实验环境可能实际使用这些地址。
- 终端给出当前能执行的下一步。自定义项目和候选清单保留各自的选择器。`slim` 和 `infra` 明示安装剧本，复用清单或模板有特定前置步骤时先建议预览。附加剧本单独列出，模板注释中的命令不会自动执行。
- [`sty deploy --plan`](/zh/sty/#sty-deploy) 与执行共用项目、清单和参数。预览只读本地文件。省略 `--plan` 就授权执行一次。完整汇总明确报告零主机时返回失败。缺失事件不构成重试理由。
- [`sty status`](/zh/sty/#sty-status)（别名 `st`、`verify`）从静态声明生成固定的协议和健康检查。只访问能确定的 IPv4 主机，限制并发、时长和响应大小。禁用项跳过，未知项保留。没有可用观测时不报成功。Patroni 允许切主，按集群检查主节点数量。启用 TLS 后缺少可用的项目 CA 时，跳过连接并报告 `unknown`。
- 剧本成功退出且汇总完整后，按所选剧本限定服务范围，只探测本次有任务成功返回的主机。未确认的目标记为未知。原生文本模式、`--no-status`、事件不完整、静态清单无效或部署失败时不发起探测。若清单内容与部署开始时不同，跳过自动检查，避免访问新目标。按主机列出各服务的结果，区分失败与缺少观测。
- 实验环境经常沿用模板地址，服务检查也不会发送登录凭据。样例地址和样例密码只影响部署前的就绪判断。自动检查和单独复查都要求主机键是明确的 IPv4 地址。自动检查还要求该主机在本次部署中有任务成功返回。
- `pig.sty.deploy/v1` 分别报告剧本结果、`data.services.status` 和逐项检查。服务异常不会触发重新部署。
- 结构化输出分别使用 `pig.sty.template/v1`、`pig.inventory.summary/v1`、现有计划格式和 `pig.sty.verify/v1`。部署预览会缩短过长的主机列表，结构化结果保留成员和逐项检查，省略原始变量和响应正文。

文本预览应优先列出项目、清单、剧本和估算目标。根据部分成员给出精确数量会低估操作范围。需要交给 Ansible 展开嵌套组或解析未知主机键时，推迟目标数判断。可复制命令必须保留完整参数。

模板详情应在准备项目之前说明剩余样例地址和必须明确选择的密码策略。草稿应引导用户查看、编辑并在本地复查同一份文件。复查保留用户已选的 Ansible 解析，远程探测需要另行指定。

[版本列表](/zh/sty/#sty-list)和[下载](/zh/sty/#sty-get)保留既有文本记录，只在成功时增加 `data.result`。版本筛选与文本表格共用同一套规则。版本列表和压缩包可能来自不同镜像，分别标明列表来源和每个包的地址。

## 影响 {#impact}

[原有的 `inv check`](https://github.com/pgsty/pig/commit/3b8d35b3ba964aba791a08bbe7df6f0df8f62464) 和 `inv ck` 保留为隐藏兼容入口。
新旧写法使用同一套检查，各自解析参数，沿用 `pig.inventory.check/v1` 和原退出码。

脚本需要区分 `setup` 成功、`local_ready`、剧本退出状态和服务检查结果。`sty check` 遇到草稿退出 8。
`deploy` 收到完整零主机汇总时退出 1。单独执行 `status` 时，服务检查失败退出 1，没有结论且没有明确失败时退出 9。
只凭协议握手不能确认应用可登录，只凭 etcd 端口可达不能确认仲裁。备份和恢复仍有各自的验收流程。

## 验证 {#verification}

在可信夹具上将静态目标与 Ansible 列出的主机对照。另测带空格的项目路径、80 列终端与下载失败。传输失败时不能返回已完成的文件结果。

用 `go test ./cmd -run 'InventoryInfoAndStyCheckCLI|InventoryCompatibilityCommandsHidden|StyCheck'`
核对新旧入口在帮助中的可见性、选项映射、结果类型和退出码。

执行 `go test ./cli/sty ./cmd -run 'Deploy|Status|Verify'` 核对本次修订。用本机服务区分剧本成功后探测失败和剧本自身无法连接主机，
核对清单和项目 CA 的选择。用只修改服务端口的清单替换原文件，确认新端口没有收到请求。[Grafana 子路径](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/grafana/grafana.ini.j2)固定，响应内容不能指定新的连接目标。

在 [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64) 运行
`go test ./inventory ./cli/inventory ./cli/sty ./cmd`。测试覆盖声明去重、草稿、路径传递、计划无副作用、空汇总和本机协议替身。
设置 `PIG_TEST_ANSIBLE` 指向本地 `ansible-playbook` 可运行 `TestDeployAnsibleCallback`。
使用 [Pigsty 模板快照](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf) 时，
用 `pig sty template NAME -o json` 读取 `hosts`，逐项对比 `pig inv desc -i FILE -o json` 的 `host_count`，再核对 `--pg` 筛选结果。

## 当前状态 {#status}

[声明摘要](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713)、
[剧本预览](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19)和
[服务检查](https://github.com/pgsty/pig/commit/dfcd85538a734e8be382f42d81890f77a27f9ce4)已实现。
[配置文件替换](/zh/design/native-sty-conf/#contract)和[删除确认](/zh/design/ops-cli-safety/#contract)沿用各自的操作边界。
