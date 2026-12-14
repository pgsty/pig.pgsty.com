---
title: "从面向人类到 Agent-Native：PIG 的 CLI 契约"
linkTitle: "Agent-Native CLI"
date: 2026-02-12
lastmod: 2026-12-14
description: "PIG 如何分别提供终端文本、结构化结果、执行计划与环境上下文。"
tags: [cli]
weight: 10
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-02-12<br>
> **状态：** 随 [pig v1.1.0](/zh/release/pig-1.1.0/) 发布，并在 [pig v1.10.0](/zh/release/pig-1.10.0/) 中完成验收修订。2026-11-11 的输出修订（[`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20)）已随 [pig v1.11.0](/zh/release/pig-1.11.0/) 发布。截至 2026-12-05 的采集、输出和输入校验修订已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **2026-12-12 和 2026-12-13 修订：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布，提交见[验证章节](#verification)。<br>
> **当前参考：** [`pig` 命令总览](/zh/cmd/)<br>
> **范围：** PIG 命令的自动化接口，以及外部工具的原生透传接口。

## 决策 {#decision}

PIG 为终端用户提供文本，为自动化提供结构化结果。产生稳定数据的命令提供 JSON 或 YAML 与状态码，
支持计划的工作流还提供执行计划。`pig pt` 等透明透传命令保留外部工具的输出、提示与退出码。

## 背景 {#context}

PIG 最初是一套便捷的软件包管理 CLI。随着它扩展到 PostgreSQL、Patroni、pgBackRest、
Pigsty 与软件仓库操作，纯面向人的接口出现了几个问题：

- 自动化只能抓取带颜色的自然语言文本；
- 外层进程退出为零时，内层操作仍可能已经失败；
- 破坏性工作流在执行前无法被审阅；
- Agent 需要连续调用许多发现命令才能理解当前主机；
- 包装器容易把子进程输出与结构化结果混在一起。

v1.1.0 引入了全局输出选择、稳定结果对象、执行计划与 `pig context` 快照。
后续重构明确了各命令支持的输出方式。

## 考虑过的方案 {#alternatives}

考虑过以下方案：

1. **解析人类文本。** 文案、翻译、颜色与上游工具变化都会让它失效。
2. **把所有子进程输出捕获进 JSON。** 这会破坏交互程序、流式输出、终端控制与原生退出语义。
3. **设计一个万能结果模式。** 软件包事务、恢复计划、指标和环境快照拥有不同的稳定语义，强行拍平只会丢失信息。

## 契约 {#contract}

未知命令或选项在文本、JSON、YAML 三种输出下均退出 2。配置初始化失败退出 8，系统错误码为 `990701`。不支持的输出格式会在输出初始化前以 1 退出。软件包安装预检失败时，计划和执行都以非零状态退出，包括主机平台没有受支持的包管理器的情形。 [退出码](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [安装计划](https://github.com/pgsty/pig/commit/cf56d6ca971835b78b2bbcc45bb311270ccbbc74)

长期有效的契约是：

- 文本是面向人的默认接口；
- 只有在 PIG 拥有稳定结果时，命令才声明支持结构化输出；
- 结构化 stdout 只包含一个可解析结果，诊断与被包装工具的输出进入 stderr；
- 计划描述动作、范围、风险和预期效果，但不执行动作；
- PIG 自己拥有的破坏性操作在缺少确认时默认失败；
- 状态码区分用法、确认、环境、依赖与执行失败；
- `pig context` 提供有边界的环境快照，不要求调用方自行拼接；
- 透明透传命令保持上游契约。

2026-10-16 修订将同一契约应用于 [`pig ext`](/zh/ext/)：

- 可用性判断与各格式摘要共用矩阵优先级、架构别名及元数据回退规则。
  macOS 只报告声明支持的 PostgreSQL 版本，不承诺存在安装包。
  这里描述的是目录中的包快照；默认 [构建目标](/zh/build/#build-ext) 仍按版本元数据与本机安装规则选择，
  不受包矩阵影响。
- 部分导入失败必须返回失败，同时保留已解析、已下载和未解析的条目。
  已完成的下载留在磁盘上，操作不承诺全有或全无事务。
- [`pig pe`](/zh/pe/) 将 HTTP 4xx/5xx 视为失败。错误详情只包含状态码与标准说明，
  不包含响应体或服务端自定义的状态描述。
- [`pig license issue`](/zh/cmd/#license) 明确交付新签发的凭据，成功时在结构化结果的
  `data.captured_output` 中保留 Token。参数中省略签名私钥，私钥加载的原始错误在命令内部
  替换为固定文案。参数错误和不含私钥的签名密钥诊断在所有输出格式中保持可读。
  其他敏感命令包装器继续隐藏捕获输出与错误详情。

2026-11-11 接受的修订要求早期错误渲染识别所有支持的输出参数形式，包括 `-ojson`，并尊重原生参数边界。
下载进度在文本模式进入 stderr，在结构化旧式包装器捕获期间关闭；不能出现在结果前面，
也不能进入 `captured_output`。有上限的旧式诊断捕获同时保留开头与结尾，并明确标记截断，
以保留最后的失败上下文。既有敏感输出隐藏规则继续覆盖全部保留的诊断内容。

2026-12-03 的修订将扩展名校验提前到版本探测、镜像刷新和包操作之前。`ext add`、`ext rm`、`ext update` 遇到空白或以 `-` 开头的名称时拒绝整批请求。普通名称没有命中目录时，仍按扩展分别报告结果。[扩展参考](/zh/ext/)

数据库名、角色名、会话状态、查询匹配表达式或 exporter 主机名无效时，错误指出字段并省略原值。PIG 在命令提示和结果元数据中也省略 `pg psql -c` 的输入，调用方可以直接取得 psql 的原生输出。[PostgreSQL 参考](/zh/pg/#pg-psql) · [Exporter 参考](/zh/pe/#select-an-exporter)

Exporter 端口无效时，所有输出格式都在发起 HTTP 请求前返回退出码 2。端口填零使用默认值。连接合法端口失败时，退出码为 1。[Exporter 参考](/zh/pe/#select-an-exporter)

`build spec` 的 `os_user` 为 `current`。配方目录位于调用者的家目录，由调用者自行初始化。[构建参考](/zh/build/#build-spec)

PIG v1.12.0 的机器帮助省略零位置参数命令的 `args`，可重复的参数声明 `variadic`。对于必须经 `--` 转交的原生参数，帮助返回 `after_dash: true`。fork 的位置参数与 `--list` 或 `--dst-data` 互斥，`required_unless` 标识替代选项。

2026-12-12 的修订保留单独调用命令组时的帮助。拼错子命令、使用冲突选项或指定无效日志行数时，PIG 以 2 退出，脚本据此区分输入有误、执行失败和成功。Patronictl 原生透传和本身能执行的父命令沿用各自的参数规则。

[`pig do`](/zh/do/) 的两个位置参数已能说明 `pgsql-user` 和 `pgsql-db` 的操作目标。转发的 Ansible 参数可能带有私密值，子进程也可能回显这些值。转发额外参数时，PIG 日志和 `data.args` 省略转发部分，结构化结果隐藏捕获输出和错误详情。子进程仍收到原始参数，文本模式仍向终端显示 Ansible 的输出。

2026-12-13 的修订要求同一份机器结果在 JSON、JSON Pretty 和 YAML 下具有相同语义。
保留需要原生进度和退出码的文本命令。生成机器结果所需的额外核验不得延长原生文本命令的等待时间或改变其成败。
错误只报告一次。[日志快照](/zh/cmd/#structured-output)按记录输出。

[Exporter 指标](/zh/pe/#output-and-errors)是查询数据。若按诊断消息截取头尾，成功结果就会丢失中间的样本。
因此保留 `captured_output` 字段，从响应直接选取指标。沿用公共 HTTP 客户端的连接和响应头超时，
不把连接时限用作正文下载时限，也不对正常响应另设截断阈值。

## 影响 {#impact}

这种分离让脚本更可靠，也让 Agent 能够依据风险与输出能力选择命令。与此同时，每个结构化字段都需要保持兼容，
stdout 纯净性需要测试，包装器也不能承诺比被委托工具更高的稳定性。

输出方式由命令决定：PIG 操作使用 PIG 结果，转发工具使用原生输出。

## 验证与演进 {#verification}

v1.10.0 已提交修订的固定源码与回归测试证据包括：
[可用性与计数](https://github.com/pgsty/pig/commit/863a271a924a1634630247643d9d96200a98572d)、
[部分导入失败](https://github.com/pgsty/pig/commit/a0e9cc477f3834607c03620cb7c77187773218b5)、
[exporter HTTP 失败](https://github.com/pgsty/pig/commit/2214f598101c82ffb2b3bf2a6a7dd15d6f025483)。上述修订已随 [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0) 发布。

最初框架随 [v1.1.0](https://github.com/pgsty/pig/releases/tag/v1.1.0) 发布。
命令层整合提交 [`fb93602`](https://github.com/pgsty/pig/commit/fb93602) 随后删除重复包装器，
统一计划与输出处理。Patroni 后来改为透明透传，直接使用上游接口。

当前测试覆盖结构化 stdout 隔离、结果渲染、计划、确认门与环境上下文采集。

输出修订已在 [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) 中补充进程级参数错误测试，并通过旧式包装器执行隔离的 HTTP 下载，验证 stdout 恰好能解析为一个结果；
诊断截断测试保留末尾失败信息，并在超过捕获上限后继续读完输入。

本地修订 `bb1aaf8017fe` 的命令行测试用 `pg_config` 替身记录调用次数。仅选择 `host` 或传入非法模块时，调用次数均为零。选择扩展时，快照复用本次完成的扫描，遇到部分安装信息会重试。

结果和计划把写入失败返回给调用方。渲染计划时，程序在输出副本上填入默认 API 版本，同一份计划可以重复读取。相关测试见本地修订 `2629796369e6`。

`ext info` 完整表格的属性、软件包信息和操作命令均来自当前目录中的同一条记录。
实时结果会固定到当前目录选中的那一行，并在同版本目录重载后按原查找索引重新绑定，而已采集的 JSON/YAML 载荷保留采集时的快照。
JSON/YAML 解码会清空私有行指针，在名称和软件包两个索引中按精确的名称、软件包与版本匹配；自定义目录出现重复三元组时按已采集字段（元数据、属性、包信息与操作命令）消歧，平局时回退到简版显示而不猜测。
单行渲染、重复条目绑定、解码与重载的测试分别见本地修订 `a6c0e7096b6c`、`f6aea6972c0e`、`571a788932d4`。本地修订 `8ff1421fa266` 验证了修改实时结果时目录中的依赖列表保持原值。即使随后重载同版本目录，修改过的结果仍按自身字段生成简表。

`pig install` 在解析别名前检查请求中的包名，展开后再检查传给包管理器的参数。空白包名、以 `-` 开头的包名和带 APT 卸载后缀的包名，在执行与 `--plan` 时均返回退出码 2。Debian 版本前缀可以以 `-` 结尾，`bash=5.2.15-` 会作为单个参数 `bash=5.2.15-*` 传给 APT。本地修订 `8b101a3e9e6f` 覆盖版本前缀与卸载标记。

`ext add`、`ext rm`、`ext update` 与 `ext import` 在调用原生工具前校验最终解析出的软件包名（拒绝空白、仅含分隔符的空展开、前导 `-`、APT 安装/升级的尾部 `-` 以及 APT 卸载的尾部 `+`/`-`）；
支持 `--plan` 的命令（`pig install`、`ext add`、`ext rm`）遇到非法输入或非法展开包名均返回退出码 2，而 `ext add --plan` 中未命中目录的普通名称仍按未找到报告。
使用 `pig install -n` 时原始包名保留完整参数边界，不按空白或逗号拆分、也不替换 `$v`（仍会裁剪首尾空白并解析 `=VERSION`）；普通模式未命中目录时维持原有回退行为。
`--plan` 预览采用只读配置初始化，不会创建或修改 `~/.pig/config.yml`。
参数校验测试见本地修订 `47136c8a1be6`、`195be079d3fc`、`78fd1bf87c32`、`2daa86f3bd7e`。只读初始化的测试见 `31cd6279da3e`。

`ext import` 先解析并校验整批请求，再检查下载工具、创建目标目录。即使目录不可用或缺少工具，非法展开也会返回退出码 2。整批都没有可用包时退出码为 6。通过内核预检后，若只有部分名称不可用，结果保留已完成的下载，列出失败名称，并返回退出码 1。本地修订 `a770c21329d9` 和 `401946c128a9` 分别覆盖部分下载和内核预检。[导入参考](/zh/ext/#ext-import)

2026-12-03 在本地修订 `b8a63f36f42d` 和 `401946c128a9` 验证了 EL 8 与 Debian 11 的安装预检。解析器识别出不可用的内核或包别名时，预览和执行都返回状态码 `100502`、退出码 6。即使同时请求普通包，包管理器调用次数也是零。指定 PG 17 安装 PGTDE 会返回用法错误，扩展名前后带空白时结果相同。[安装参考](/zh/cmd/#pig-install)

修订 `7582fe6d624a` 的 `TestExtPackageCommandsRejectOptionLikeNames` 验证请求被拒绝时包管理器调用次数为零。修订 `6710235c3034` 的 `TestConnectionInputPrivacy` 检查文本、JSON、YAML 中的输入回显，并验证调用方能收到查询结果。

修订 `b2f2b62acf9b` 中，`pg psql` 将库名作为单个参数传入，并在命令提示中按需加引号。修订 `e96797677445` 的 `go test ./cmd -run '^TestConnectionInputPrivacy$'` 检查文本、JSON 和 YAML 下的 exporter 端口退出码及输入脱敏。修订 `9f5038e5afb3` 的 RPM 初始化测试和命令注解测试验证构建用户的权限要求。

2026-12-04 用 `go test ./internal/ancs ./cmd` 核对公开命令树的 JSON 与 YAML 参数序列化。定向测试涵盖 `pt set` 的重复赋值、原生参数边界和 fork 的条件参数。在 PostgreSQL 容器中，`pg fork --list` 可返回空列表，同时指定名字和 `--list` 会以参数错误退出（状态 2）。 [0e3b82f](https://github.com/pgsty/pig/commit/0e3b82fdc47c6f3492ff24ab3764c91a7daf34fb) · [49f6911](https://github.com/pgsty/pig/commit/49f69118cac8b58b90fadac2fa6836f18ef548ff)

2026-12-12 在 [`b74a010`](https://github.com/pgsty/pig/commit/b74a01045cc821a095c2ed88c06f645f62e142b1) 上运行 `go test ./cmd ./cli/do ./cli/ext`，覆盖 10 个命令组的空调用与拼写错误。Ansible 替身验证了 [`45b1c08`](https://github.com/pgsty/pig/commit/45b1c08068cc8d61cc29b443cbf7fe5026825367) 的参数转发、脱敏和失败报告。[`abf784b`](https://github.com/pgsty/pig/commit/abf784b3fd5e49dd968aa04347300103ce3244b1) 的目录测试在模拟的 Debian 13 和 EL9 amd64 环境逐条解析可用扩展的安装建议。独立的 PostgreSQL 18.7 实例成功执行了生成的 `CREATE EXTENSION "uuid-ossp";`。

2026-12-13 在本地验证了[错误提示](https://github.com/pgsty/pig/commit/c9c562a9ebddb6749213ff3bd11e644714e00156)、[帮助中的必填参数](https://github.com/pgsty/pig/commit/e00c427a3dce2072a8a547c640f3010b43bf713b)和[日志读取](https://github.com/pgsty/pig/commit/c555985fa9e74ae64e6127cac152ecdf7aba8b5a)。
日志快照不支持 YAML 和 JSON Pretty。指定这两种格式时，在查找日志前返回 `990101`，退出码为 2。原生 patronictl 参数与 JSON Lines 快照沿用各自的输出规则。

本地回环 HTTP 服务返回 5,000 条匹配的样本。[Exporter 测试](https://github.com/pgsty/pig/commit/521c6e8057b05bcf2a6a81f8d3cb2346a057c582)逐一对照文本、JSON、JSON Pretty 与 YAML 中的完整结果，另有测试覆盖无效端口、取消和 HTTP 错误。

## 当前状态 {#status}

按具体命令选择其支持的输出方式。结构化结果与透传行为见 [`pig` 参考文档](/zh/cmd/)。
