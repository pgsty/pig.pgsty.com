---
title: "先编译和校验，再提交：原生 sty conf 流水线"
linkTitle: "原生 sty conf"
date: 2026-02-18
lastmod: 2026-12-16
description: "pig sty conf 如何校验模板、修改配置、保护凭据，并原子写入 Inventory。"
tags: [sty, inventory]
weight: 15
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-02-18；生产契约于 2026-08-14 定稿。<br>
> **状态：** 原生流水线已随 [pig v1.8.0](/zh/release/pig-1.8.0/) 发布；有序模板查找已在 [`ba771a5`](https://github.com/pgsty/pig/commit/ba771a587ec11a55dd43350cce4e9ce36586b308) 实现，2026-11-11 的区域修订已在 [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) 实现；两项修订均已随 [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0) 发布。下述 locale 与大版本继承规则已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **按作用域替换包别名：** 2026-12-12 在 [`40c1da1`](https://github.com/pgsty/pig/commit/40c1da1899bd4f6ec9af7364eaded52799c19807) 中实现。<br>
> **写入确认与候选文件：** 已在 [`c9f6564`](https://github.com/pgsty/pig/commit/c9f65643711dd72e836f6eb6ba57e707c46a21ef) 实现。<br>
> **包别名替换、写入确认与候选文件：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布。<br>
> **2026-12-15 修订** 写入前完整校验与预检范围。已随 [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1) 发布。<br>
> **当前参考：** [`pig sty conf`](/zh/sty/#sty-conf)<br>
> **范围：** 从受信 Pigsty 模板生成一份经过校验的静态 Inventory，不是任意 YAML 转换器。

## 决策 {#decision}

`pig sty conf` 应当像一台小型编译器：解析一个安全模板，读取结构，应用一组有边界的结构化变更，
校验完整候选文件，并且只在所有必要阶段成功后原子提交输出。

命令不调用旧 `configure` 脚本，也不回退到原始 Shell 执行。
结构化结果报告选中的输入、实际选择、变更类型与告警，但不返回生成的凭据值。

2026-11-08 的扩展与 Pigsty 使用相同的固定顺序解析模板裸名称：根目录、`ha`、`fork`、`app`、
`demo`、`build`。在预检和变更前完成一次解析，后续流水线和结构化结果统一使用选中的相对名称作为 mode。

## 背景 {#context}

模板配置看似简单，直到路径、符号链接、多 IP 占位符、固定版本模板、镜像、代理环境、生成凭据与部分有效 YAML
同时出现。文本替换流水线可能级联替换 IP，修改无关域名，泄露秘密，或在最终校验失败后截断目标文件。

输出 Inventory 可能包含管理员凭据，因此文件处理与结果渲染都属于安全边界。

Pigsty 将模板分组放入子目录，同时接受 `full` 这样的简写。构建模板跳过 IP 映射和管理员检查，
内核模板限定可选的 PostgreSQL 版本。这些规则都依据解析后的模板路径执行。

## 考虑过的方案 {#alternatives}

- **调用现有 Shell configure 脚本。** 解析、校验和结果语义仍在 PIG 控制之外。
- **使用全局搜索替换。** IP 与域名需要精确占位符边界和同时映射。
- **先写文件再校验。** 失败候选可能替换仍然可用的 Inventory。
- **接受任意绝对模板路径。** 命令应编译已知 Pigsty mode，而不是成为特权文件复制器。
- **为了方便返回生成密码。** 结构化日志与 Agent 轨迹不是秘密交付通道。
- **递归搜索所有目录，或遇到同名模板就拒绝。** 采用 Pigsty 的固定优先级；显式路径选择特定模板，
  无关目录不会自动获得简写。
- **硬编码别名表，或只按文件 basename 判断特殊行为。** 模板可用性由已安装文件决定，
  `app/mssql` 不应继承 `fork/mssql` 的规则。

## 契约 {#contract}

2026-12-12 的修订将大版本替换限定在包字段中的完整 Pigsty 别名。模板显式指定或继承大版本时遵循同一规则，其他数据和注释保持原样。重复指定同一版本应得到相同结果。

模板可以显式指定 locale，配置命令只补缺失的键。模板省略全局 `pg_version` 时，指定大版本会改写沿用默认大版本的软件包别名，同时保留组内显式固定的大版本。生成密码时也会轮换已有的 `mysql_root_password`、`mysql_monitor_password` 和 `mysql_cluster_password`。 [模板处理与测试](https://github.com/pgsty/pig/commit/28bef587c9b9b56584c5f40a99548b62541587a5)

内核模板从 `all` 开始继承 `pg_mode`，组和主机可声明该内核的大版本。PGTDE 的旧 18 模板和可选择 18/19 的新模板按实际模板区分。`fat` 只切换实例包的大版本，保留离线缓存中的完整版本集合。[配置参考](/zh/sty/#structural-mutations)

- 模板通过安全相对名称解析到 Pigsty 配置树下；
- 裸名称依次选择 `conf/`、`conf/ha/`、`conf/fork/`、`conf/app/`、`conf/demo/`、`conf/build/`
  下首个匹配的普通文件；显式相对路径不参与探测；
- 可省略开头的 `./`、`conf/` 前缀和 `.yml` 后缀；路径清理前就拒绝目录穿越分量，
  命中模板内容无效时不会回退；
- 预检、变更和既有 `mode`/`template_path` 结果字段统一使用解析后的 mode。旧版 Pigsty 根目录的内核模板与对应的 `fork/` 模板使用相同的版本规则。
- 拒绝绝对路径、目录穿越、路径逃逸，以及直接路径、符号链接父目录或硬链接造成的源/输出别名；
- 解析与 IP 冲突检查先于外部预检；
- 占位 IP 同时映射，无关地址保持不变；
- 域名替换只匹配精确模板 token；
- profile、region、proxy、locale 与 PostgreSQL 版本变更都是有边界的结构化操作；
- 2026-11-11 修订要求显式选择或探测出的区域为 `default` 时也写入，覆盖模板原有的 `china`；
  结果必须报告实际写入的区域值；
- 每个已知凭据标识符只生成一个随机值，结果只暴露标识符；
- 完整候选接受原生校验，并可选执行有超时边界的 Ansible 解析；
- 生成、校验或发布前检查失败时保留原文件。若发布后目录同步失败，重试前应先核对已写入的文件。
- 成功结果以 `0600` 权限原子写入。

[已知占位符](https://github.com/pgsty/pig/commit/db70655267159312c31d9b8d98f021f73d1414ce)包括 MySQL 示例中 Grafana 查看者使用的 `CHANGE_ME_GRAFANA_VIEW`。草稿判断与生成使用同一套规则。

替换确认与生成密码是两件事。`-g` 只决定如何生成密码。遇到已有文件，先确认覆盖，包含样例和 `-O` 候选文件。
非交互执行要求 `--force`，缺少确认退出 7。校验后写入同目录的私有临时文件，新建时拒绝占用已有路径，替换前复核文件版本。
检测到并发修改时退出 9。对比候选文件时，`inv diff` 保留当前清单的选择器，编辑候选时 `-i` 指向候选文件。

`--pg` 与 `-v`、`--version` 共享同一个大版本选择，重复指定两种选项会报错。
`conf` 按地址末段替换，允许主机键不连续。`setup` 按连续的主机键接收输入。替换记录、声明主机数和实际绑定数分别报告。两种计数的用途见[部署范围与验收](/zh/design/sty-deployment-flow/)。

模板最后一次变换完成后必须执行完整清单校验。中间片段可以暂时没有主库，发布这样的完整文件会与[配置清单校验](/zh/inventory/#inv-validate)冲突。`setup` 能在本地生成候选文件时也遵守同一规则。校验失败时保留原文件，覆盖之前在[写入锁](/zh/design/lossless-inventory/#contract)内复查文件版本。

`conf -s` 和 `build/*` 模板都跳过本机与管理地址的 SSH 和 sudo 探测。`setup` 准备控制节点有独立的操作范围。

## 影响 {#impact}

使用 `sty conf` 从已知模板生成新 Inventory。编辑已有 Inventory 时，使用无损的
`pig inventory` 工作流。

模板按已解析的路径校验显式大版本。`ha/citus` 接受 19，`demo/kernel` 拒绝全局版本覆盖，以保留集群各自的内核。PG 19 版 IvorySQL 模板也可选择 18。[模板校验](https://github.com/pgsty/pig/commit/7987b800c3c18fa9f7959d64ddfe1c6411c30d12)

根目录优先保护现有安装。在标准分组布局下，`full` 与 `ha/full` 选择同一模板，`oss` 与
`build/oss` 也一样。裸名称发生碰撞时使用文档规定的顺序；模板树存在重名时，显式路径是稳定的选择。
解析器不会额外建立从 `fork/mysql` 到 `fork/halo` 的兼容别名。

## 验证与演进 {#verification}

用只有从库的模板分别测试目标文件存在和不存在的情况。跳过模式下本机和管理地址的 SSH 与 sudo 探测次数均应为零，常规模板仍按设置执行预检。

原生 configure 方案最早记录于 2026-02-18，生产实现收敛于
[`74e084e`](https://github.com/pgsty/pig/commit/74e084e)，
最终契约同步提交为 [`adc4260`](https://github.com/pgsty/pig/commit/adc4260)。
测试覆盖目录穿越与别名、同时 IP 映射、域名边界、交互与关闭输入选择、版本处理、代理和区域变更、
凭据生成与脱敏、预检顺序、校验失败、权限与原子写入。

有序查找对齐 Pigsty 提交
[`d3f3aae`](https://github.com/pgsty/pigsty/commit/d3f3aaeeb34c10be967dd34880b67d68f34b26ff)。
PIG 实现记录于提交
[`ba771a5`](https://github.com/pgsty/pig/commit/ba771a587ec11a55dd43350cce4e9ce36586b308)，
包含模板解析器、版本锁定处理及配套回归测试。验证命令为 `go test ./...`、
`go vet ./...` 与 `make docs-check`。回归覆盖搜索优先级、显式路径、输入规范化、规范结果字段、
构建模板预检与 IP 行为，以及旧布局和分组布局下的版本固定模板。

2026-11-08 的 CLI 复核使用上述 Pigsty 提交 `d3f3aae` 中全部 54 个 `.yml` 条目，包含 Supabase 符号链接。
以裸名称、带目录的名称和 `./conf/ha/full.yml` 这样的文件名执行 `pig sty conf MODE -H FIXTURE -r default -s -n -o json -O OUTPUT`。
共执行 162 次调用，每份模板的三种写法都生成相同的 Inventory，并返回相同的规范名称；裸名称同时覆盖 `-c` 形式。
另行验证了不存在与非法模式、源/输出别名、根目录优先级和显式路径选择。2026-11-11 的 `default` 区域双向覆盖修订已在 [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) 实现，回归测试覆盖预设 `china` 与省略 `region` 的模板。这些检查验证配置生成，不代表部署验收。

2026-12-03，用本地修订 `a16f0300f418` 实际生成了 v4.6.0 和 Pigsty `181f4facf385` 模板的配置。旧 PGTDE 模板接受 18、拒绝 19，新模板两个版本都接受。两版 `fat -v 17` 都保留了四个大版本的缓存。当前 Mongo 模板生成 PG 19 配置，并提示部署节点需要对应的 DocumentDB 包。

用修订 `c566ce921107` 再次生成两版 `fat -v 17` 配置后，`ansible-inventory --list` 确认 `repo_packages` 的每个包名和顺序均与原模板一致。给新版模板副本添加一个实例包后，生成的配置将 `pg18-gis` 改为 `pg17-gis`，自定义包 `vendor-pg18-addon` 仍保留原名。

## 当前状态 {#status}

使用 `pig sty conf` 从 Pigsty 模板生成新 Inventory，使用 [`pig inventory`](/zh/inventory/) 查看或编辑已有声明。
当前参数、mode 与预检行为维护在 [`pig sty` 参考文档](/zh/sty/)中。
有序查找扩展与 `default` 区域覆盖已包含在 [pig v1.11.0 发布制品](https://github.com/pgsty/pig/releases/tag/v1.11.0)中，
实现证据见 `ba771a5` 与 `a95f37f`。
