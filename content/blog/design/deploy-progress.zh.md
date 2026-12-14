---
title: "用 Ansible 事件展示 Pigsty 部署进度"
linkTitle: "部署进度"
date: 2026-12-12
lastmod: 2026-12-14
description: "pig sty deploy 如何跟踪一次 Ansible 执行，展示任务进度并保留原始输出以便排查故障。"
tags: [sty, cli]
weight: 104
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-12<br>
> **状态：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布（Released）。事件采集已在 [`e3a8ceb`](https://github.com/pgsty/pig/commit/e3a8cebe66f6ca59f382f316580c56a30522f1b0) 实现。<br>
> **静态预览与空汇总：** 已在 [`f897da3`](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19) 实现。<br>
> **任务显示修订：** 2026-12-13，[`5ce4a1d`](https://github.com/pgsty/pig/commit/5ce4a1d0d704ba56fdc55937b4a174f4cc145621) 增加主机表和仓库大小采样，[`d2769c6`](https://github.com/pgsty/pig/commit/d2769c6f2fa7c92e5004bc96a3c405b925a81c5c) 调整输出级别和部署后检查。<br>
> **当前参考：** [`pig sty deploy`](/zh/sty/#sty-deploy)<br>
> **范围：** 控制节点上单次部署的进度展示、终端输出和执行汇总。

## 决策 {#decision}

Ansible 负责执行剧本。PIG 通过一个内嵌的通知回调观察本次执行，由 Go 归纳步骤、展示静态计划中的进度并汇总结果。
PIG 另行保留 Ansible 原始输出，方便操作人员在部署失败后查找原因，避免为了查看报错再次部署。
这项改动扩展了 [PIG 2.0 提案](/zh/design/pig-2-product-direction/) 中的 Ansible 事件采集方案。

## 背景 {#context}

[Pigsty 部署剧本](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/deploy.yml)
交替执行节点初始化和基础设施配置。可选组件可能跳过，PostgreSQL 角色又会按用户和数据库动态加载任务。
有时其他主机都已完成，最后一台从库还要等很久。此时操作人员最关心的是正在执行哪项任务、哪台主机还没返回，
以及上一次收到事件是什么时候。即使选择了安静模式，事后排查故障时也可能需要模块返回的详细报错。

循环项密集返回时，事件列表会把其他主机挤出屏幕。下载软件包时，列表又可能几分钟没有新消息。
给每台主机固定一行，方便一直盯着同一台机器。单独采样目录大小，可以在两次任务事件之间看到仓库是否还在增长。

## 考虑过的方案 {#alternatives}

- 解析终端文本会依赖输出插件、语言和终端颜色。文本中还可能含有敏感模块参数。
- 单独运行 `--list-tasks` 会再次加载配置清单，仍会漏掉[动态加载的任务](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_reuse.html)。
  各项任务耗时相差很大，无法据此推算剩余时间。
- 单独安装执行器会给每台控制节点增加安装和版本管理工作。
- 滚动窗口适合追溯事件顺序，跟踪一台主机时容易看丢。需要时用 `-v` 打开。
- [仓库任务](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/repo/tasks/build.yml)会分批下载依赖，目录中还可能有缓存，无法根据包数推算剩余字节数。

## 契约 {#contract}

PIG 在 Pigsty 目录下用选定的配置清单执行一次剧本。调用即同意部署，进度采集失败不会触发重跑。
回调放在临时私有目录中，插件搜索路径只对本次子进程生效。回调使用 Ansible 自己的 Python 解释器和标准库，
无需修改剧本或配置启用列表。

PIG 将临时目录加到 `ANSIBLE_CALLBACK_PLUGINS` 的最前面。若没有设置这个环境变量，且配置可能改变回调路径，
PIG 通过控制节点上的 `ansible-config dump --format json` 查询生效的目录，只使用其中的回调搜索路径。
查询失败时，本次运行保留原配置，停用进度事件，确保旧版控制节点上的自定义输出回调仍可用。

所有输出模式都将 `SIGINT` 和 `SIGTERM` 转发给正在运行的 `ansible-playbook` 并等待它退出。
进程退出后，即使后代进程仍持有事件管道，已经收到的完整汇总依然有效。缺少汇总时，面板不会显示成功。

回调遍历已加载的 Play 和静态任务块，包括 `rescue` 和 `always` 分支，再按 Ansible 任务标识在各个 Play 内匹配位置。
进度条记录已经到达的最远位置。空 Play 直接推进到本阶段末尾，分批重复执行不会使进度倒退。
动态加载的任务和处理器会增加实际观察到的任务数，但不增加计划中的位置。主机结果和循环项另行计数。

只有进程成功退出、事件完整、汇总中有实际执行的主机且没有失败或不可达的主机时，才会显示 100%。
计划不可用、使用并行策略或事件序号断档时，面板只显示观察到的任务数，隐藏百分比。
并行执行时，交错返回的结果只计入 Play 汇总，不据此标记单个步骤完成。

私有管道传递事件类型、计数、计划位置、本次执行的主机编号、主机显示标识和任务元数据。
回调从剧本声明读取 Play 和任务的 `name`，保留未展开的模板。任务自身的标签优先，缺省时可用已识别的继承标签。
步骤归类仍依据已知标签和任务标识，独立于显示名称。

回调可以提取包名、路径和文件属性、命令返回码、HTTP 状态码、文件大小、已知服务状态和循环项结果。
循环项只显示剧本中的字面量和已识别的仓库软件包列表模板结果。对于字典，只取能标识这一项的字段。
看似普通的名称或路径也可能由凭据展开。原始字典、渲染后的循环标签和任意模块输出都不能直接转发。
受保护的任务省略任务名、标签、模块名和结果细节。事件按管道的原子写入上限截短，Go 在显示前再次校验。
地址旁可显示经过校验的节点名，优先使用
[节点身份角色](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/node_id/tasks/main.yml)
分配的名称。回调只从已识别且未受保护的身份任务读取 `nodename`，不传递整份事实数据。

清单中的 IP 地址和 `localhost` 直接显示。遇到别名时，优先使用该主机在 `ansible_host` 中直接指定的 IPv4 或 IPv6 地址。
其次使用符合 DNS 格式、长度不超过 63 个 ASCII 字符的清单主机名。都不可用时才显示 `host #N`。
Go 在显示前校验主机标识。回调无需查询 DNS 或展开模板。内部仍按编号统计，即使两个别名指向同一地址，也能分别记录就绪检查结果。

面板保留四栏 24 步。在刷新区上方打印一次日志路径，方便选中复制。顶部显示开始时间、已用时间和计划进度。
任务计时和等待中的主机数在步骤面板下面的两条分隔线之间显示。任务标题左侧显示 Play 和任务原名，右侧对齐标签。
在线性任务中，每台主机首次发来事件时分配一行，完成或跳过后仍保留在原位，切换任务时清空。
最近返回的循环项排在消息开头，结束后保留最后一项和项数。消息使用主机行的剩余列，预留最后一列避免终端换行。
只改写有变化的行。空间不足时优先压缩步骤面板，剩余主机显示汇总，避免轮流切换。

下载仓库软件包期间，交互式主机表可以旁路运行 `ansible`，用 `du -sk` 采样当前正在下载的 `infra` 节点。
目标限于同一份静态清单中直接声明的 IPv4 主机，目录只接受可确定的路径分量。每轮最多 5 秒。
每轮与开始部署时的清单版本核对，向 YAML 清单插件提供私有临时副本。清单内容变化时跳过采样。
同目录下的 `host_vars` 或 `group_vars` 可能使副本与原清单的含义不同，存在这些文件或目录时也跳过采样。
任务结束或部署中断时取消采样。只接收与目标和目录匹配的数值，旁路输出不进入部署日志和结果。
采样失败时保留任务计时。以 MiB 显示目录占用及相对首次采样的增量，独立于计划进度。

[输出级别](/zh/sty/#deploy-verbosity)围绕当前任务逐档增减信息。安静模式依次收起主机行、实时面板和成功汇总。
只看异常时（`-qqq`），服务检查中失败或状态未知的项目仍要提示。服务告警不改变部署退出码。

主机表下方最多留十行给近期事件（`-v`）或 Ansible 原文（`-vv`）。先排当前任务和主机，剩余空间才显示历史。
每个循环事件在到达时保存经校验的消息，后续循环项只更新主机行，便于回看前一项。
每个 `v` 同时传给 Ansible。文本模式下，`-vvv` 和 `-vvvv` 均直接转发原生输出，后者用于连接调试。
这两档与显式 `--progress=raw` 一样，跳过部署后的服务检查。JSON 和 YAML 保持独立的服务检查，
只返回一个 `pig.sty.deploy/v1` 结果，不含原文或日志路径。

控制节点默认将每次运行的标准输出和标准错误合并保存到 `~/.pig/logs/deploy/` 下的独立文件，安静模式和结构化输出也会记录。
PIG 检查目录的所有者和权限，拒绝主目录下日志路径中的符号链接，以 `0600` 权限创建文件。
日志写入失败时，PIG 在文本模式下警告，Ansible 继续运行。可用 [`--no-log`](/zh/sty/#deploy-log) 关闭本次记录。

[静态部署预览](/zh/design/sty-deployment-flow/)只读取项目、清单和剧本，不启用回调，也不创建日志。
只有实际执行才建立事件通道。原生与结构化模式静默观察汇总。完整零主机汇总返回 `200818`，进程退出 1。
若回调不可用或事件不完整，保留 Ansible 自身结果，禁止重跑。

## 影响 {#impact}

操作人员可以直接定位等待中的从库。分享终端截图和逐行进度时应注意其中的主机地址和名称。
原始日志可能含有凭据或配置清单中的值，与 PIG 自身的应用日志分开保存。操作人员自行决定保留期限，分享前应先检查内容。
只有明确选择查看 Ansible 原文时，终端才会显示这些内容。

未知 Play 用序号表示，并行策略按 Play 汇总。回调采用非阻塞写入，事件序号断档或缺少末尾汇总时会明确提示。
Ansible 执行失败时命令失败。完整汇总显示处理了零台主机时，即使 Ansible 退出码为 0，命令也会失败。末尾汇总区分了失败、已恢复和已忽略的错误。

对于主库、从库和 PgBouncer，PIG 汇总每台已检查主机最后一次就绪检查的结果。没有执行检查的主机不参与统计。
这些结果不能证明应用入口可用、复制正常或服务在部署结束后仍然健康。[部署后的服务观测](/zh/design/sty-deployment-flow/#contract)单独汇报。

## 验证与演进 {#verification}

运行 `PIG_TEST_ANSIBLE="$(command -v ansible-playbook)" go test -count=1 ./cli/sty -run TestDeployAnsible`，
核对事件管道和真实的本机 `du` 采样。夹具覆盖渲染后的循环值、已知包名和受保护任务。单独核对采样大小与剧本退出码。

运行 `go test ./cli/sty -run 'TestDeploy(TaskTable|Repo|Verbose)'` 核对本次修订，覆盖乱序完成、循环、重试、
任务缩容和小窗口。用本地连接延长下载任务，在两次采样之间增加测试目录的内容，核对显示的增量，
同时确认计划位置和日志路径保持不变。

运行 `go test ./cli/sty ./cmd -run 'Deploy(DetailLevels|LevelPlans|ServiceOutputLevels|OutputLevels|PlainMilestones)'`，
核对八档输出、原生参数、计划中的检查范围、服务告警和结构化输出。对照默认、`-v`、`-vv` 的同一帧，
确认短窗口中历史记录不会挤掉主机行。

[第一版面板](https://github.com/pgsty/pig/commit/f2c819a9da719765fa0f245a7dfb54a1bbc2d673) 只跟踪主要步骤。
在 [`8013a55`](https://github.com/pgsty/pig/commit/8013a55194571107df253461ba21ca295e9bf5b8) 上执行
`PIG_TEST_ANSIBLE="$(command -v ansible-playbook)" go test ./cli/sty -run '^TestDeployAnsibleCallback$' -count=1`，
可验证任务计划位置、动态任务、循环、空主机组、受保护任务、错误忽略、错误恢复和未恢复的失败。
用 `go test ./cli/sty ./cmd -run Deploy` 可验证各档输出、窗口边界、日志权限和故障处理。
用 `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go test -c -o "$TMPDIR/sty.test" ./cli/sty`
编译测试程序后，也可以在容器中运行同一项测试。

2026-12-12 的 Linux arm64 容器测试覆盖 AlmaLinux 9 和 10（2.14.18、2.16.19），
Ubuntu 24.04 和 26.04（2.16.3、2.20.1），Debian 12 和 13（2.14.18、2.19.11）。
另外验证了 Rocky Linux 8（2.16.3）、Oracle Linux 7.9（2.9.27）、Debian 11（2.10.17）
和 Ubuntu 22.04（2.12.0）。其中两个最老的 Ansible 版本来自 PyPI。每台控制节点都用本地模拟任务验证了
逐行输出和伪终端界面。macOS 上还验证了 Ansible 2.22.1。上述跨平台测试覆盖回调和显示。

[主机标识改动](https://github.com/pgsty/pig/commit/7d5f43321034b2fd2d94220fec6834af11848445)
补充了直接使用 IP、通过别名指定 IP、共用地址、异常标识过滤和失败提示的测试。
更新后的回调在 Rocky Linux 8、9、10，Debian 12、13 和 Ubuntu 22.04、24.04、26.04 上通过验证。
四台主机的显示效果在 Debian 13 上用本地任务验证。

[回调兼容性测试](https://github.com/pgsty/pig/commit/e3a8cebe66f6ca59f382f316580c56a30522f1b0)
覆盖上述八种控制节点以及 Oracle Linux 7.9 和 Debian 11。十种环境都用本地任务验证了默认进度和主机标识。
在 `ansible.cfg` 中配置自定义输出回调后，七种环境可以同时加载两种回调。
Oracle Linux 7.9（Ansible 2.9.27）、Debian 11（2.10.17）和 Ubuntu 22.04（2.12.0）上的
`ansible-config` 无法输出 JSON。PIG 在这三种环境中均保留了原有的自定义回调。
显式设置 `ANSIBLE_CALLBACK_PLUGINS` 后，进度回调也能同时生效。

执行 `go test ./cli/sty -run 'TestDeploy(CallbackSearchPath|ForwardsTermination|RecapWithInheritedPipe)'`
可在本机验证回调路径、信号转发和末尾汇总，无需连接真实集群。

## 当前状态 {#status}

任务进度表与部署后检查已随 [PIG v1.14.0](/zh/release/pig-1.14.0/) 发布。
