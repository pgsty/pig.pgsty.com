---
title: "把 Pigsty 的部署范围和验收结果说清楚"
linkTitle: "部署范围与验收"
date: 2026-12-12
lastmod: 2026-12-13
description: "区分模板能填的地址、清单声明的主机、剧本实际处理的目标和部署后可观察的服务。"
tags: [sty, inventory, cli]
weight: 13
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-12<br>
> **状态：** 已在 [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64) 实现（Implemented）。发布情况见[发布历史](/zh/release/)。<br>
> **当前参考：** [Pigsty 安装](/zh/sty/)、[清单摘要](/zh/inventory/#inv-summary)、[确认规则](/zh/cmd/#plan-and-confirm)<br>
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
- 把远程检查加入每一次安装和部署。控制节点的网络可见性、目标的登录权限和应用的可用性各有条件，分开检查便于定位问题，也允许独立重试。

## 契约 {#contract}

- [`sty template`](/zh/sty/#sty-template) 使用本地项目的模板查找和版本规则。没有模板目录时只提供明确标注的内置示例。`setup` 依据主机键分配连续地址，超量报错，残留样例标为草稿。
- [`inv summary`](/zh/inventory/#inv-summary) 沿用 [Pigsty 首页](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/nginx/index.html.j2#L603-L652) 的排法，每个节点一行。分组预览容易漏掉同机部署的实例。实例名只用静态可读的标识和序号拼出，组成员和草稿详情留在结构化结果中。
- `inv check` 复用摘要的草稿判断。草稿可以通过静态校验，但不能通过就绪检查，也不触发目标探测。样例地址判断是启发式的，实验环境可能实际使用这些地址。
- 终端给出当前能执行的下一步。自定义项目和候选清单保留各自的选择器。`slim` 和 `infra` 明示安装剧本，复用清单或模板有特定前置步骤时先建议预览。附加剧本单独列出，模板注释中的命令不会自动执行。
- [`sty deploy --plan`](/zh/sty/#sty-deploy) 与执行共用项目、清单和参数。预览只读本地文件。省略 `--plan` 就授权执行一次。完整汇总明确报告零主机时返回失败。缺失事件不构成重试理由。
- [`sty verify`](/zh/sty/#sty-verify) 从静态声明生成固定的协议和健康检查。只访问能确定的 IPv4 主机，限制并发、时长和响应大小。禁用项跳过，未知项保留。没有可用观测时不报成功。Patroni 允许切主，按集群检查主节点数量。启用 TLS 后缺少可用的项目 CA 时，跳过连接并报告 `unknown`。
- 结构化输出分别使用 `pig.sty.template/v1`、`pig.inventory.summary/v1`、现有计划格式和 `pig.sty.verify/v1`。部署预览会缩短过长的主机列表，结构化结果保留成员和逐项检查，省略原始变量和响应正文。

## 影响 {#impact}

脚本需要区分 `setup` 成功、`local_ready`、剧本退出状态和服务检查结果。`inv check` 遇到草稿退出 8。
完整零主机汇总或服务检查失败退出 1，服务没有结论且没有明确失败时退出 9。
只凭协议握手不能确认应用可登录，只凭 etcd 端口可达不能确认仲裁。备份和恢复仍有各自的验收流程。

## 验证 {#verification}

在 [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64) 运行
`go test ./inventory ./cli/inventory ./cli/sty ./cmd`。测试覆盖声明去重、草稿、路径传递、计划无副作用、空汇总和本机协议替身。
设置 `PIG_TEST_ANSIBLE` 指向本地 `ansible-playbook` 可运行 `TestDeployAnsibleCallback`。
使用 [Pigsty 模板快照](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf) 时，
用 `pig sty template NAME -o json` 读取 `hosts`，逐项对比 `pig inv summary -i FILE -o json` 的 `host_count`，再核对 `--pg` 筛选结果。

## 当前状态 {#status}

[声明摘要](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713)、
[剧本预览](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19)和
[服务检查](https://github.com/pgsty/pig/commit/dfcd85538a734e8be382f42d81890f77a27f9ce4)已实现。
[配置文件替换](/zh/design/native-sty-conf/#contract)和[删除确认](/zh/design/ops-cli-safety/#contract)沿用各自的操作边界。
