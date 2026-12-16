---
title: "编辑声明，保留文档：无损 Pigsty Inventory"
linkTitle: "无损 Inventory"
date: 2026-07-18
lastmod: 2026-12-16
description: "为什么 pig inventory 将 YAML 语义与源字节分离，让局部编辑能够保留注释、顺序、锚点与格式。"
tags: [inventory, sty]
weight: 50
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-07-18<br>
> **状态：** 已实现并随 [pig v1.6.0](/zh/release/pig-1.6.0/) 发布；2026-10-16 至 2026-10-17 的验收修订已随 [pig v1.10.0](/zh/release/pig-1.10.0/) 发布。 PostgreSQL 成员标识继承和数据库 schema 映射已随 [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0) 发布。<br>
> **此前修订：** 2026-11-12 的 CMDB 标量修复在 [`f569d0d`](https://github.com/pgsty/pig/commit/f569d0d4f75e39942baf393a224f21a617b29699) 中实现，已随 [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0) 发布（Released）。多行编辑和导出校验已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **集群标识和主库计数：** 2026-12-12 在 [`40c1da1`](https://github.com/pgsty/pig/commit/40c1da1899bd4f6ec9af7364eaded52799c19807) 中实现。<br>
> **声明摘要与草稿判断：** 已在 [`a30cb3d`](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713) 实现。<br>
> **节点总览与模块详情** 已于 2026-12-13 在 [`497487a`](https://github.com/pgsty/pig/commit/497487a7de963ddaa37b4f96ffea5a8e7cdd6f09) 中实现。<br>
> **多参数查询与跨模块按名称查看集群** 已于 2026-12-13 在 [`a756bc4`](https://github.com/pgsty/pig/commit/a756bc43d2306061a2ea82aed0e4ba9a4cf4aee4) 中实现。<br>
> **PostgreSQL 参数与对象校验** 已在 [`a8b0e17`](https://github.com/pgsty/pig/commit/a8b0e17c7b09bed89910c32e5451256244961238) 实现。<br>
> **命令命名** 已于 2026-12-13 在 [`3c49786`](https://github.com/pgsty/pig/commit/3c49786d707eaad6bcc4125284f636f6e48e7598) 中实现。[`inv info`](/zh/inventory/#inv-status-list-show) 确认来源，[`inv desc`](/zh/inventory/#inv-desc) 查看实例与参数，[`sty check`](/zh/sty/#sty-check) 检查部署条件。<br>
> **清单校验、摘要与命令命名：** 已随 [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0) 发布。<br>
> **2026-12-15 修订** 静态组覆盖、带类型的比较与并发写入。已随 [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1) 发布。<br>
> **当前参考：** [`pig inventory`](/zh/inventory/)<br>
> **范围：** 静态 Pigsty Inventory 的查看、局部编辑、校验、比较与安全写入。

## 决策 {#decision}

PIG 同时把 `pigsty.yml` 视为配置声明和人工维护的源文档。语义解析器负责判断 Inventory 的含义，
原始字节则决定它的书写方式。局部编辑只替换指定的源范围，并在原子写入前重新解析完整候选文件。

这样可以避免 YAML 工具常见的失败模式：逻辑上正确的一次编辑，却悄悄重写整份文件的注释、键顺序、
引号、锚点、块标量或换行风格。

## 背景 {#context}

Pigsty Inventory 是长期存在的运维资产，包含拓扑、调优、凭据、注释、示例、锚点和本地有意义的顺序。
普通的“解析—修改—序列化”流程可能生成有效但无法审阅的差异，并改变运维人员没有选择的结构。

另一方面，没有语义校验的纯文本编辑又可能把无效或自相矛盾的配置写入磁盘。
设计必须同时获得源文件格式与整份配置的正确性。

## 考虑过的方案 {#alternatives}

- **使用一个 YAML 序列化器完整往返。** 在真实 Pigsty 语料上，没有选定的序列化器能够逐字节保留完整源契约。
- **用正则表达式处理 YAML。** 引号、注释、别名、块标量和嵌套集合让纯文本语义判断不安全。
- **只编辑规范化生成副本。** 活跃 Inventory 属于运维人员，仍会与生成表示发生漂移。
- **允许替换所有节点类型。** 锚点、别名、标签与块标量需要比普通映射和标量更严格的处理。

## 契约 {#contract}

PostgreSQL 参数按实际使用它的模板逐处校验。[实例配置模板](https://github.com/pgsty/pigsty/blob/7b92e3055d5a22702cf6f02d2560815469a51946/roles/pgsql/templates/postgresql.auto.conf)
接受普通参数名或带一层扩展前缀的参数名。SQL 层允许更多层级，[Supabase 模板](https://github.com/pgsty/pigsty/blob/978fc4424186139ae5970e44d9c5664d651e4d9d/conf/supabase.yml)
就用到了这种写法。两者都要求参数值为标量。静态校验无法判定目标实例安装的扩展支持哪些参数。
键名格式错误时，诊断给出上层映射路径和键在源文件中的位置，避免回显键中的敏感内容。
即使脱敏后的路径相同，源文件中不同位置的问题也要分别报告。

业务用户名和状态遵循[用户任务](https://github.com/pgsty/pigsty/blob/359c2d6c70b07daac90c23ab84ea6aa41a37ca1e/roles/pgsql/tasks/user.yml)的约束。
只对准备创建或更新且允许登录的业务用户提示缺少密码。数据库状态遵循[数据库任务](https://github.com/pgsty/pigsty/blob/5fb28e5c05a334c480a9e912a870485b8ffde555/roles/pgsql/tasks/database.yml)，
创建选项和扩展声明依据 [SQL 模板](https://github.com/pgsty/pigsty/blob/7b92e3055d5a22702cf6f02d2560815469a51946/roles/pgsql/templates/pg-db.sql)校验。

[精简安装剧本](https://github.com/pgsty/pigsty/blob/21ce11922597e0ac2bfbfef8fc065f99de271f1b/slim.yml)
支持 PostgreSQL 和 etcd 独立运行。两者均已声明时，缺少 `infra` 只给出提示，其他清单保留原有警告。静态校验无法确定操作者将使用哪个部署剧本。

判断 TLS 组设置是否冲突时，采用最近声明的整份 `pg_parameters`，主机可以覆盖组上的映射。
只有已知且非空的设置才参与冲突判断。[Patroni 模板](https://github.com/pgsty/pigsty/blob/40b07e69e5cb3564fb3cad1adfe699ba99961fd0/roles/pgsql/templates/oltp.yml)
在 PostgreSQL 17 及以下版本和 `gpsql` 模式跳过集群级设置。无法静态判断的值只给出提示。

可选的 Ansible 检查要求至少一个插件解析成功。否则，Ansible 可能只剩隐式的 localhost，仍返回成功。
仅为校验子进程设置 [`ANSIBLE_INVENTORY_ANY_UNPARSED_IS_FAILED`](https://docs.ansible.com/projects/ansible/latest/reference_appendices/config.html#inventory-any-unparsed-is-failed)，
并丢弃主机变量和原始诊断内容。

2026-12-12 的修订只在校验完整清单时检查主库数量。按有效 `pg_cluster` 汇总主机并去重。遍历只声明子组的父组，在引用处解析集群标识和角色中直接指向字符串标量的别名。归属未定的主库可能属于其他组声明的集群。已知多个主库，或成员均可确定却没有主库时，报告 `PIG_PG_PRIMARY_COUNT`。无法解析的集群标识或角色标为 `UNVERIFIABLE`。局部编辑的文档可以缺少成员。

静态校验按组层级解析 PostgreSQL 成员的 `pg_cluster`、`pg_seq` 和 `pg_role`。距离主机最近的声明优先，显式空值会触发校验错误。只继承序号或角色默认值的主机不会因此成为集群成员。数据库 schema 可以声明为名称或带名称的映射。

显式指定的 Pigsty home 始终指向选定的部署，即使目录尚不存在。命令行、环境变量和配置文件中的 `~/` 都按当前用户家目录展开。编辑器按物理行定位折叠的普通标量，支持 CRLF。删除紧凑列表映射的首键若会连同列表标记一起删掉，编辑器会拒绝。CMDB 导出将长的普通字符串写在一行，并重新解析生成的 YAML，验证与原声明等价。 [部署目录解析](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [YAML 编辑与导出](https://github.com/pgsty/pig/commit/87d671b20151e2b51724f02ce07bd2c041d174b6)

- 拒绝重复键与多文档 YAML；
- selector 只定位一个无歧义的声明片段；
- 语义解码与源范围发现是两项独立职责；
- 编辑从确定的源文件版本开始，文件被并发修改时失败；
- 编辑片段只进行插入上下文所必需的规范化；
- 提交前重新解析并校验完整候选文件；
- 写入使用同目录临时文件、sync、rename 与目录 sync；
- 拒绝符号链接与不安全路径变化；
- 成功编辑后移除组和其他用户的权限，保留所有者原有的读写权限；
- 除非命令明确属于原始文本输出接口，诊断、diff、计划与结构化结果都不输出声明值。

2026-10-16 的验收修订保留 `pg_users[].roles` 的角色名字符串与结构化授权对象兼容。
编辑、序列化和 CMDB 导出必须保留 YAML 1.1 字符串语义，包括 `"1:30"`；`"010"` 是回归对照，
不代表此前必然存在损坏。
2026-10-17 的修订进一步要求：作为字符串传入的日期与时间戳，经 PyYAML 加载后仍为字符串。
已有时间戳值作为不透明标量保留原始内容，不增加日期运算，也不归一化整个文档。
验收使用独立 YAML 解析器检查写出后的类型，不能仅依赖 PIG 自身的往返解析。

[`sty deploy`](/zh/sty/#sty-deploy) 与 [`do`](/zh/do/) 使用配置层已经解析的 Inventory 路径。
参数和环境中的相对路径以调用者 cwd 为基准，带引号的 `~/` 使用用户主目录，默认来源在执行时
也保持显式。来源缺失不得回退。静态检查仍不执行动态来源；执行边界继续由 Ansible 负责。

2026-11-12 的修订还为 `"="`、`"<<"` 与 `"1e1"` 这类数字形式字符串加上必要引号。
CMDB 导出将规范 JSON 数字转换为 YAML 1.1 格式：普通整数仍为整数，浮点指数包含所需的小数点
与指数符号，有符号和无符号 64 位整数保留完整精度。导出仍校验语义等价性，拒绝不能往返还原的值。
这项格式化只作用于生成的 CMDB YAML，不改写未编辑的源文本。

[`inv desc`](/zh/inventory/#inv-desc) 从文档中投影去重后的 IPv4 主机、组的直接成员、模块和受限角色。
同一份声明供模板地址绑定、`sty check` 和[部署预览](/zh/design/sty-deployment-flow/)使用。`inv desc` 不执行清单脚本、不读取运行状态，也不回显任意变量。

[v1.13.0 的命令树](https://github.com/pgsty/pig/blob/v1.13.0/cmd/inventory.go) 用 `inv status` 查看清单来源。
即使文件缺失，PIG 也能说明选中了哪个来源。采用 `inv info`（`i`）与 `ext info`、`repo info` 一致。
`status` 和 `st` 仅作隐藏兼容入口。结果类型沿用 `pig.inventory.status/v1`，`static_commands` 只列公开的静态清单操作。

`desc`（`d`、`de`）既能按节点展示部署拓扑，也能查看指定模块和集群的成员与参数。
`diff`（`df`）比较两份清单，不输出取值。两条命令使用不同的简写，`d` 后的参数始终按模块或集群名解析，
即使当前目录有同名文件，执行的操作也不会改变。
`list`（`ls`）展示 YAML 路径，`show`（`s`）会打印可能含密码的 YAML 原文。
`cmdb`（`c`）仍须指定子命令，`inv c ck` 核对数据库投影。
控制节点检查归入[部署流程](/zh/design/sty-deployment-flow/#contract)。

总览固定前五列，方便对照不同清单上的主机。其他模块只在声明时占一列。
一个 Redis 节点可以运行多个进程，因此总览只列一次节点名，`inv d REDIS` 再按端口展开。
同一个 JUICE 文件系统可以挂载到多台主机，因此用文件系统名将这些挂载归到一起。
传入模块名后，按集群展示实例。

PostgreSQL 集群可能与模块同名。例如 [Vibe 模板](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/vibe.yml#L27)
声明了名为 `pgsql` 的集群。保留全大写模块名，确保 `PGSQL` 始终能选中整个模块。
其他参数先在各模块中精确匹配集群名，再转成大写匹配模块。`infra` 等隐含的集群名和 `juice_instances` 中的文件系统名都可直接查询。
Ansible 分组名可以和集群名不同，多个组也可以共同声明同一个集群。
所有参数都在同一份文档中解析，全部匹配成功后再按输入顺序输出，保留重复项。

保留 `pg_cluster` 原有的查询优先级。服务集群优先于节点分组。例如 [Vault 模板](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/demo/vault.yml#L38-L41)
把 `vault_cluster` 和 `node_cluster` 都设为 `vault`，此时查询 `vault` 仍应找到 Raft 成员。
其他无法区分的重名情况返回错误并列出候选模块，避免表格列顺序影响查询结果。

参数归属依据 [CMDB 参数目录](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/files/cmdb.sql#L1284-L1297)。
只匹配前缀会漏掉属于 PGSQL 的 Patroni、PgBouncer 和 pgBackRest 参数。
内置索引为每个参数名保存编号、模块、分区和类型，支持离线查看，也避免把默认值带进索引。
用固定版本的 Pigsty 源码运行 `go generate ./internal/pigstyparam` 可重新生成索引。

集群视图先从 `all.vars` 选出本模块显式声明的参数，再由最近一层组声明逐键覆盖。
空集合、`false`、`0` 和 `null` 都能覆盖上层的值。主机对参数的覆盖留在实例行，避免把单台主机的端口或角色当成整个集群的设置。
同一集群在同层分组中对同一参数给出不同的显示值时，用 `?` 标记冲突。

文本视图先列实例，再列集群参数。CMDB 分区决定换行位置，省去分区标题。
模块详情用元素个数概括列表。按集群名查看时，只展开各模块中格式明确的字段，例如 PostgreSQL 用户名和 Kafka 主题的分区数与副本数。
MinIO 账户用访问密钥标识，因此只展示账户策略。JuiceFS 挂载详情隐藏元数据连接串和存储选项。
合并同层声明时比较展示的字段，避免两份长度相同的名单掩盖冲突。

etcd 和 Vault 根据清单里的投票成员数推算 Raft 法定人数。未设置 `etcd_learner` 时沿用
[Pigsty 角色默认值](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/roles/etcd/defaults/main.yml)。
计算时排除 learner，成员身份冲突或 learner 标志不可读时将票数标为未知。摘要不推断在线状态。

默认的 `pig.inventory.summary/v1` 和单模块的 `pig.inventory.module/v1` 保留原有字段。
指定一个集群时用 `pig.inventory.cluster/v1`，沿用模块的成员格式，只包含一个集群。
多个参数共用一份 `pig.inventory.selection/v1`，按输入顺序写入 `results`。调用方可按位置对应参数，无须回显输入或暴露从变量值生成的名称。

样例地址检查限定在 `10.10.10.0/24` 的已知位置，末段为 9–19、21–29、31–33、41–43、51–52、61–62、71–72。
只在主机键和管理地址查找这些位置。在标量中检查已知样例密码，跳过注释。草稿仍可编辑。
`sty check` 在草稿上跳过远端探测，若没有其他错误则返回 `200708`，退出 8。

完整静态清单的投影应覆盖与 `all` 同级的组。遍历时把它们视为 `all` 的隐含成员，编辑时保留原始路径。同一台主机跨组只计一次。
映射键按解析后的标量身份比较，序列中的映射也适用。数字键与加引号的字符串键可以拼写相同。解析为相同布尔值的不同写法应视为等价。

省略选择器可以表示整份文件。显式空白必须在查找来源前拒绝。补全只提供模块名、能唯一确定的字面集群名和能明确定位的键，不能为补全执行动态来源。

仅靠原子替换，两个编辑者都可能基于同一旧版本提交。[编辑](/zh/inventory/#inv-edit)时，在提交阶段锁定原文件，再核对文件身份和内容，持锁直到替换结束。遇到冲突时保留片段，供用户手工合并。编辑器打开期间不持锁。忽略协作锁的其他写入者仍可能干扰保存。

## 影响 {#impact}

编辑器比普通 YAML marshal 更复杂；当无法证明源文件保真时，一些语法有效的片段也会被有意拒绝。
换来的结果是可审阅差异：未选择部分逐字节稳定，无效 YAML 无法落盘，并发修改不会被静默覆盖。

Inventory 可以包含自定义凭据字段，无法仅凭字段名可靠脱敏。
用 `show` 查看所选声明的原始文本。结构化查询和校验结果省略任意变量的取值。

## 验证与演进 {#verification}

验收覆盖同级组、嵌套组、列表中的数字键和两个独立进程的同时编辑。修改不同键时，每一项已确认成功的写入都须保留。即使内容相同，替换文件身份也应让正在编辑的旧副本失效。

用 `go test ./cmd -run 'InventoryDesc|InventoryInfoAndStyCheckCLI|InventoryCompatibilityCommandsHidden|StyCheck'`
核对新旧入口在帮助中的可见性、选项映射、结果类型和退出码。

用[完整高可用模板](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/conf/ha/full.yml)
对照 `pig inv d` 和 `pig inv d REDIS`。4 个 Redis 节点分属 3 个集群，共声明了 11 个端口。
实例名可与 [Redis 监控目标](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/roles/redis/tasks/main.yml#L60-L68)核对。
用 [Vibe 模板](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/conf/vibe.yml#L108)
检查 `pig inv de JUICE jfs` 能否识别挂载并隐藏元数据连接地址。

在 Vibe 上运行 `pig inv d pgsql PGSQL`，只有第一项应列出数据库名和用户名。
在完整高可用模板上运行 `pig inv de pg-meta pg-test ETCD`，检查返回顺序。
再核对末尾参数无法识别时整个查询失败，以及 JSON 和 YAML 都省略展开的名称。
在 [Kafka 模板](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/demo/kafka.yml)
上查询 `kafka` 应回退到 `KAFKA`，查询 `kf-test` 则只展开该集群的主题。

2026-12-12 的校验用例覆盖嵌套声明、实例覆盖、加密设置、非法参数名和编辑失败。
使用 [Pigsty 配置模板](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf) 检查 `NOLOGIN` 角色是否触发了多余的密码警告。
固定版本的旧校验脚本用于对照。遇到差异时，依据实际消费配置的角色核对，例如
[PostgreSQL 标识](https://github.com/pgsty/pigsty/blob/21ce11922597e0ac2bfbfef8fc065f99de271f1b/roles/pg_id/tasks/main.yml)
和 [etcd 凭据](https://github.com/pgsty/pigsty/blob/f2326091b5df00d10b7c4c8fb67181d8b7406a03/roles/pgsql/tasks/etcd.yml)。

回归测试覆盖上级组默认值、主机覆盖、集群内序号重复、非法角色，以及 schema 的两种声明格式。[成员标识](https://github.com/pgsty/pig/commit/a2d86ac1288197ca280b8e737a76ea6ba8616ac4) · [Schema 声明](https://github.com/pgsty/pig/commit/e221d8245c510d0df19b05dd80867f9f7300c9c3)

v1.10.0 已提交修订的固定源码与回归测试证据包括：
[来源解析与角色授权](https://github.com/pgsty/pig/commit/7be9b2b6cd31603de0e8a564aa5e9859b936b8e3)、
[日期形式字符串保留](https://github.com/pgsty/pig/commit/a3ea1e50befbf412ae1267d57f1dbf1b26dd530d)、
[独立 YAML 消费端验收](https://github.com/pgsty/pig/commit/eb3fc1e4ff39318972277fd96626ffa2c449f01d)。上述修订已随 [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0) 发布。

根级 Inventory 契约与既有 CMDB 边界建立于
[`ba6e678`](https://github.com/pgsty/pig/commit/ba6e678)，实现落地于
[`ea43858`](https://github.com/pgsty/pig/commit/ea43858)。测试覆盖真实 Pigsty 配置语料、逐字节往返、
局部替换、受保护 YAML 形式、并发变更拒绝、原子写失败、selector、校验和无敏感值诊断。

后续重构移除了旧选项并分离校验阶段，但没有改变源文件保真模型。

[2026-11-12 的标量实现](https://github.com/pgsty/pig/commit/f569d0d4f75e39942baf393a224f21a617b29699)
包含精确整数与 CMDB 导出回归测试。将 `PIG_TEST_PYYAML` 指向 PyYAML 6.0.3 时，测试使用独立解析器
检查输出类型与数值，覆盖最大的无符号 64 位整数。本地验收已通过这项独立消费端检查。

## 当前状态 {#status}

静态 Inventory 仍是主要配置来源。selector、校验 profile、结构化输出与明确标记为实验性的 CMDB 桥接，
均以当前 [`pig inventory` 参考文档](/zh/inventory/)为准。
