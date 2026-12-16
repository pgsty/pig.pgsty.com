---
title: "pig inventory"
description: "确认 Pigsty 配置清单的来源，查看声明的实例，编辑、校验和比较配置文件"
weight: 155
icon: fas fa-list-check
categories: [参考]
tags: [inventory, sty]
---

`pig inventory`（简写 `pig inv`）用来查看和编辑 Pigsty 的配置清单 `pigsty.yml`。
先用 `inv info` 确认清单来源，再用 `inv desc` 核对每台主机上要部署的实例。
检查文件用 `inv validate`，检查部署条件用 [`sty check`](/zh/sty/#sty-check)。

| 命令 | 别名 | 用途 |
|:---|:---|:---|
| [`inv info`](#inv-status-list-show) | `i` | 确认清单来源、路径和可读性 |
| [`inv desc [MODULE\|CLUSTER]...`](#inv-desc) | `d`、`de` | 按节点查看实例，或按名称查看模块和集群的详情 |
| [`inv list`](#inv-status-list-show) | `ls` | 列出分组、主机和键及其取值类型，不显示取值 |
| [`inv show`](#inv-status-list-show) | `s` | 原样打印 YAML，包括密码 |
| [`inv edit`](#inv-edit) | `e` | 在 `$EDITOR` 中编辑整个文件或其中一个片段 |
| [`inv validate`](#inv-validate) | `v` | 按 Pigsty 的规则校验文件 |
| [`inv diff FILE`](#inv-diff) | `df` | 与另一份配置清单对比声明差异，不输出取值 |
| [`inv cmdb`](#inv-cmdb) | `c` | 与 PostgreSQL CMDB 交换配置清单（实验性） |
{.full-width}

## 快速上手 {#quick-start}

```bash
pig inv i                                # 当前用的是哪个文件？
pig inv d                                # 每台主机上有哪些实例？
pig inv d PGSQL                          # 每个 PostgreSQL 集群有哪些实例？
pig inv de pg-meta                       # pg-meta 声明了哪些参数？
pig inv ls --depth 2                     # 声明了哪些分组和主机？
pig inv edit pg-meta                     # 只编辑 pg-meta 集群
pig inv validate                         # 单独校验清单文件
pig inv df candidate.yml                 # 对比当前清单和候选文件
pig sty check -p ssh --sudo              # 控制节点能否登录各主机并使用 sudo？
```

`show` 和交互式 `edit` 只接受文本输出。需要结构化编辑结果时，用 `--from FILE` 或 `--from -` 提供 YAML。见[脚本与 Agent](/zh/cmd/#automation)。

## 来源选择 {#source-selection}

所有读取配置清单的 PIG 命令，包括 [`pig sty deploy`](/zh/sty/#sty-deploy) 和 [`pig do`](/zh/do/)，
都按同一规则选择来源，取第一个配置了的：

| 优先级 | 来源 | 相对路径的基准 |
|:---|:---|:---|
| 1 | 全局参数 `-i, --inventory PATH` | 当前目录 |
| 2 | 环境变量 `PIGSTY_INVENTORY` | 当前目录 |
| 3 | `~/.pig/config.yml` 中的 `inventory` | Pigsty 目录 |
| 4 | Pigsty 目录下 `ansible.cfg` 的 `[defaults] inventory` | `ansible.cfg` 所在目录 |
| 5 | `pigsty.yml` | Pigsty 目录 |
{.full-width}

Pigsty 目录依次取全局参数 `-H, --home`、环境变量 `PIGSTY_HOME` 和配置项 `home`。三者都支持 `~/`，相对路径从当前工作目录解析。只有都未指定时才查找 `~/pigsty`。要使用部署目录以外的清单，可以用 `-i` 指定文件。

需要使用默认值时，省略对应参数。`-H`、`-i`、CMDB 命令的 `-d` 或位置选择器如果显式传入空串或纯空白，命令以状态码 2 退出。
项目和清单都使用本地路径。PIG 会先判断来源类型，遇到命名管道时无需等待写入端。

`pig inv info` 能识别动态来源，查看和编辑内容需要静态 YAML 文件。
[`pig do`](/zh/do/) 也能把目录或脚本交给 Ansible。[`pig sty deploy`](/zh/sty/#sty-deploy) 要求来源是普通文件。

<div id="inv-summary"></div>

## inv desc {#inv-desc}

`pig inv desc`、`pig inv d` 和 `pig inv de` 用法相同。无参数时按节点展示清单中声明的实例。
节点表汇总 `all.hosts`、嵌套组和与 `all` 同级的顶层组。同一台主机只计一次。草稿会在表格上方列出需要复核的原因。
Shell 可补全模块名和本地静态清单里能唯一确定的集群名。拼写有误且只有一个近似匹配时，文本错误会给出建议，仍需自行确认后重试。

指定模块或集群名后，显示对应的成员和配置。要比较两份文件，用 [`pig inv df FILE`](#inv-diff)。

```bash
pig inv desc
pig inv d PGSQL ETCD MINIO
pig inv d infra etcd minio
pig inv de pg-meta pg-test ETCD
pig inv d kf-test redis-ms jfs
pig inv desc -H /srv/pigsty -i /srv/pigsty/candidate.yml -o json
```

每个 IPv4 地址占一行，同一节点属于多个组时仍然只列一次。前五列固定为 `NODE`、`PGSQL`、`INFRA`、`ETCD` 和 `MINIO`。
清单中声明了 `VAULT`、`REDIS`、`KAFKA`、`MYSQL`、`JUICE`、`MONGO` 或 `APP` 时，表格会追加对应的列。
例如 `pg-meta-1` 是 `pg-meta` 集群的 1 号实例。`-` 表示没有可确定的实例名，`?` 表示声明冲突。
终端宽度不够时，表格分段显示，每段都保留 `NODE` 列。

PostgreSQL 主库显示为橙色，从库显示为绿色。设置 `NO_COLOR=1` 或重定向输出时，角色写在实例名后面，例如 `pg-meta-1 (primary)`。
角色来自静态清单。PIG 不运行 Ansible，也不连接主机。检查部署就绪状态用 [`pig sty check`](/zh/sty/#sty-check)。

**选择模块和集群**　可以混写一个或多个模块名和集群名。PIG 按输入顺序逐项显示，重复的参数也会重复显示。
只要有一个名字无法识别，整个命令就会以退出码 2 结束，指出出错的参数位置，不输出部分结果。

全大写的模块名始终指向模块。其他写法先按原样匹配模块详情里列出的集群名，区分大小写。
找不到集群时，再转成大写查找模块。`JUICEFS` 是 `JUICE` 的别名。

- `ETCD` 列出所有 etcd 集群。清单里有名为 `etcd` 的集群时，`etcd` 只查这个集群。
- 如果 Kafka 集群分别叫 `kf-meta` 和 `kf-test`，输入 `kafka` 会列出两者，输入 `kf-test` 只查后者。
- 如果有名为 `pgsql` 的 PostgreSQL 集群，`pgsql` 会选中它，`PGSQL` 始终列出所有 PostgreSQL 集群。

不同模块的集群重名时，PostgreSQL 集群优先。服务集群与 `node_cluster` 同名时，服务集群优先。
其他重名情况会提示可用的大写模块名。单独的 Ansible 分组名不会当作集群名。

**模块详情**　传入列名即可查看详情，例如 `pig inv d MINIO`。
首行给出集群数和实例总数。每个集群先逐行列出实例名、地址和实例变量，再显示合并后的集群参数。
同组参数尽量排在一行，换组时另起一行。未声明的模块返回 0 个集群、0 个实例。

PIG 从 `all.vars` 中选出属于该模块的参数，再依次应用父组和子组的 `vars`。同名参数只显示覆盖后的值，列表和映射也按整个参数替换。
例如，全局设置了 `pg_version: 17` 和 `pg_conf: oltp.yml`，集群只改了 `pg_version: 18`，就会沿用全局调优模板。
如果单独给某个从库改了端口，这个端口只出现在该实例所在行。

**PostgreSQL 集群详情**　按集群名查询时，文本输出会展开 `pg_users` 和 `pg_databases`，按声明顺序列出用户名和数据库名。
每项只取 `name` 字段，缺失或无法安全展示的名称显示为 `<hidden>`。例如，`pig inv de pg-sales` 可以看到下面的集群信息。

```text
pg-sales · 2 instances
├─ pg-sales-1  192.0.2.1  pg_seq=1  pg_role=primary
╰─ pg-sales-2  192.0.2.2  pg_seq=2  pg_role=replica  pg_port=5433
   pg_cluster=pg-sales
   pg_users=[writer, reader]  pg_databases=[sales, events]
   pg_version=18
   pg_conf=oltp.yml
```

PIG 按内置的 Pigsty CMDB 目录给参数分组。例如 `patroni_port`、`pgbouncer_enabled` 和 `pgbackrest_method` 都属于 `PGSQL`。
省略未显式设置的默认值和无法识别的全局变量。凭据、连接串和无法安全展示的标量显示为 `<hidden>`。
模块详情中的列表和映射只显示元素个数。按名称查询集群时，文本输出会展开部分字段。

| 模块 | 按名称查询时显示的详情 |
|:---|:---|
| `INFRA` | `infra` 集群的门户名称、直接声明的域名和服务名。隐藏代理后端地址。 |
| `ETCD`、`VAULT` | 根据清单成员计算 Raft 所需票数。`quorum 2/3` 表示 3 个投票成员中需要 2 票。etcd 的 learner 单独计数。 |
| `MINIO` | 桶名、数据目录模式和各账户的策略。隐藏 `access_key` 和 `secret_key`。 |
| `KAFKA` | 主题名、显式声明的分区数和副本数、用户名。 |
| `MYSQL` | 数据库名和用户名。 |
| `REDIS` | 各端口上的实例，以及 Sentinel 监控的主库名称。 |
| `JUICE` | 用文件系统名（如 `jfs`）查看挂载点、systemd 单元、端口、声明的属主和权限。隐藏元数据连接串和存储选项。 |
| `NODE` | 主机和 HAProxy 服务名。 |
| `APP`、`MONGO` | 指定应用或集群的成员与可安全展示的配置。 |
{.full-width}

票数仅根据清单推算，PIG 不检查成员是否在线或选举结果。遇到无法解析的 learner 标志或冲突的成员身份时，显示 `quorum ?`。

- `NODE` 按 `node_cluster` 分组，默认组名为 `nodes`，每台主机只出现一次。
- `REDIS` 在总览中用 `redis_cluster` 和 `redis_node` 组成节点名。详情按 `redis_instances` 中的端口逐个统计实例，例如 `redis-ms-1-6379`。
- `JUICE` 按 `juice_instances` 中的文件系统名归组，列出各主机上的挂载实例。

**结构化输出**　指定一个模块时，`-o json` 和 `-o yaml` 返回 `data.kind=pig.inventory.module/v1`。
指定一个集群时返回 `pig.inventory.cluster/v1`，只包含选中的集群。
两者都包含 `module`、`cluster_count`、`instance_count` 和 `clusters`。
传入多个参数时，PIG 返回一份 `pig.inventory.selection/v1` 文档，包含清单路径和按参数顺序排列的 `data.results` 数组，每项都有自己的 `kind`。

成员信息保留来源组、主机地址、已知的 PostgreSQL 角色和变量名，省略变量值、从变量值生成的显示名称、数据库名和用户名。

不传位置参数时，用 `-o json` 或 `-o yaml` 查看完整的 `hosts`、`groups`、各组直接成员、计数、`draft` 和 `review`，结果类型为 `data.kind=pig.inventory.summary/v1`。
没有声明 IPv4 主机、主机键无法解析为 IPv4、仍有已知样例地址或样例密码时，`data.draft` 为 `true`。
实验室实际使用的地址也可能命中样例规则，例如 `10.10.10.10`。用 `data.review` 核对原因，按需用 [`pig inv edit`](#inv-edit) 修改。

## inv info / list / show {#inv-status-list-show}

```bash
pig inv info                            # 当前路径与来源类型
pig inv list                            # YAML 路径和取值类型
pig inv list pg-meta --depth 1          # 只看 pg-meta 分组下的一层
pig inv show pg-meta                    # 该分组的原始 YAML
```

`info` 显示清单来源，不执行动态脚本。文件缺失时也能成功返回来源信息。
脚本需检查 `pig.inventory.status/v1` 结果中的 `data.source.exists` 和 `data.source.readable`。
可读的静态 YAML 来源会在 `static_commands` 中列出 `desc` 等可用操作。

`list` 列出分组、主机、键及其取值类型。输出中仍含组名、主机名和 IP 地址。

`inv s` 原样打印 YAML，密码也在其中。避免将原文写入日志。`show` 指定 `-o json` 或 `-o yaml` 时会在读取文件前返回参数错误。
查看实例和脱敏后的参数用 `inv d`。

## 选择器 {#selectors}

`list`、`show`、`edit` 可以带一个选择器，定位到某个片段：

```bash
pig inv e                                # 整个配置清单
pig inv e vars                           # 全局参数（all.vars）
pig inv e pg-meta                        # 一个集群分组
pig inv e pg-meta.vars.pg_databases      # 一个嵌套键
pig inv e 'pg-meta.hosts["10.10.10.10"]' # 含点号的键（如 IP 地址）用带引号的方括号
```

启用 Shell 补全后，可在 `pig inv edit vars.` 后按 Tab。`list`、`show` 与 `edit` 只补全本地静态 YAML 中能明确定位的键，不执行动态来源，也不显示标量值。
编辑整个文件时请省略选择器，显式传入 `''` 会报错。

## inv edit {#inv-edit}

在 `$EDITOR` 中打开选中的片段，保存后写回文件。文件其余部分，包括注释、键的顺序和格式，都保持原样。

```bash
pig inv edit                             # 整个文件
pig inv e pg-meta                        # 一个集群
pig inv e vars --from vars.yml           # 用文件内容替换片段，不打开编辑器
cat vars.yml | pig inv e vars --from -   # 同上，从标准输入读取
```

| 参数 | 说明 |
|:---|:---|
| `--from` | 用普通文件或标准输入（`-`）的内容替换片段，不打开编辑器 |
{.full-width}

保存前，PIG 会重新解析整个文件。改出了语法错误时，原文件不动，你编辑的临时副本也会保留，改好再试即可。
编辑期间如果有其他进程改动了原文件，PIG 拒绝覆盖。`"1:30"`、`"010"`、日期这类一旦去掉引号就会被 YAML
另作解释的字符串，会保留引号。

保存时，PIG 短暂锁定文件，再核对文件身份与内容。遇到冲突，请重新打开最新文件，从提示路径保留的片段中合并修改。
片段可能包含敏感信息，请妥善保管。其他编辑器可能忽略这把锁。

文件以原子方式替换，属主是执行命令的用户，权限为 `0600` 或原有的更严格属主权限。所以请用运行 Ansible 的账号
（通常是 Pigsty 的管理用户）执行 `edit`，不要加 `sudo`，否则文件会变成 root 所有。

## inv validate {#inv-validate}

校验完整的静态配置清单，检查 YAML、Ansible 的分组与主机结构以及 Pigsty 变量声明。
清单只能有一个文档，不能有重复键，须填写有效的 `admin_ip`，并用 IPv4 地址作为主机键。
诊断信息不显示配置取值。

```bash
pig inv validate                         # 当前配置清单
pig inv v ./pigsty.yml                   # 指定文件
pig inv v --strict                       # 警告也视为失败
pig inv v --ansible                      # 再用 ansible-inventory 解析一遍
pig inv v --strict -o json               # 用于 CI
```

| 参数 | 说明 |
|:---|:---|
| `--strict` | 将警告视为失败 |
| `--ansible` | 同时用 `ansible-inventory` 解析 |
| `--timeout` | `--ansible` 的超时时间（默认 `10s`） |
{.full-width}

使用 `--ansible` 时，找不到 `ansible-inventory` 会收到警告。程序已运行但无法解析清单时，校验失败。
加密或模板参数无法静态判断时，PIG 会提示 `UNVERIFIABLE`，请在渲染后核对。即使启用 `--strict`，这类提示也不会导致失败。

清单同时声明 PostgreSQL 和 etcd 时，缺少 `infra` 组只给出提示，其他清单仍会收到警告。
校验不会自动选择部署剧本。[精简安装](https://pigsty.cc/docs/setup/slim/) 请显式执行 `slim.yml`。

全局、组和主机变量中的 [`pg_parameters`](https://pigsty.cc/docs/pgsql/param/#pg_parameters) 使用映射，
键名可写成 `work_mem` 或 `cron.database_name`，不允许写文件包含指令。整个映射或单项为 `null` 时不写入对应设置。
参数值须为标量。列表型参数写成一个字符串，例如 `shared_preload_libraries: 'citus, pg_stat_statements'`。
`pg_users`、`pg_default_roles` 和 `pg_databases` 中的 `parameters` 也遵循这条标量规则。PostgreSQL 监听地址请用 `pg_listen` 设置。

[`pg_ssl_groups`](https://pigsty.cc/docs/pgsql/param/#pg_ssl_groups) 只能放在全局或组变量中。
为 PostgreSQL 18 及以上版本显式指定组列表或预设时，请去掉 `pg_parameters` 中的 `ssl_groups` 和 `ssl_ecdh_curve`。
使用 `auto` 或 `default` 时可以在实例层覆盖。

`pg_users` 中的用户名须匹配 `^[a-z_][a-z0-9_@.-]{0,62}$`。用户和数据库的 `state` 可取 `create` 或 `absent`，数据库还支持 `recreate`。
对于 `login: false` 或 `state: absent` 的用户，PIG 会跳过缺少密码的警告。
PIG 检查数据库的克隆策略、本地化提供者和相关选项类型，具体功能还需在目标 PostgreSQL 版本上核对。
`pg_databases` 中的 `schemas` 和 `extensions` 都接受名称或含 `name` 的映射，例如模式 `{name: app, owner: dbuser_mimus}`
和扩展 `{name: vector, schema: public}`。可选的 `state` 取值为 `create` 或 `absent`。

`root` 是 etcd 管理员的保留名，不能用作 `pg_cluster` 或 `pg_shard`。填写 `pg_group` 时请使用非负整数。
`pg_etcd_password` 用空字符串表示采用默认值，不能写成 `null` 或含空白字符的字符串。`pg_services` 中的端口范围为 1 到 65535。

PostgreSQL 集群成员可以从所在组、最近声明该字段的上级组或 `all.vars` 继承 `pg_cluster`、`pg_seq` 和 `pg_role`。主机显式声明的值优先。同一集群内的序号必须唯一，不同集群可以各自使用 `pg_seq: 1`。如需查看主机最终生效的所有变量，可使用 `ansible-inventory`。

校验完整清单时，同一 `pg_cluster` 的成员合计必须恰有一个 `primary`，即使成员分布在多个组里。父组可以只包含子组，叶子组仍须声明主机。PIG 会解析 `pg_cluster` 和 `pg_role` 中直接指向普通字符串的 YAML 别名。如果无法确定归属的成员可能是主库，PIG 会报告 `UNVERIFIABLE`，暂不判定集群缺少主库。已经确认有两个主库时仍会报错。请在渲染后的清单中核对未确定的成员。

### 部署前检查 {#inv-check}

用 [`pig sty check`](/zh/sty/#sty-check) 检查控制节点和可选的目标主机。它已包含 `pig inv validate` 的默认校验。

## inv diff {#inv-diff}

`pig inv diff FILE`（简写 `pig inv df FILE`）将当前配置清单与另一个文件对比。
用 `-i` 可以指定第一份文件。输出按路径和取值类型列出新增、删除和变更的声明，不打印任何取值。

```bash
pig inv diff other.yml
pig inv df -i current.yml other.yml -o json
```

文本输出分别统计新增、删除和修改，声明相同时显示 `0 changes`。
映射键按 YAML 类型比较，列表中的映射也遵循这条规则。把整数键 `6379` 改为字符串键 `"6379"` 会显示差异。
不带引号的 `no` 和 `false` 都解析为布尔假，二者等价。

## inv cmdb（实验性） {#inv-cmdb}

Pigsty 可以把配置清单存进 PostgreSQL 而不是 `pigsty.yml`：使用 `files/cmdb.sql` 定义的 `pigsty` 与
`pglog` 模式，由 `inventory.sh` 作为 Ansible 的配置清单脚本。`pig inv cmdb` 负责在文件和数据库之间搬运
配置清单。这组命令的接口可能还会变化。

| 子命令 | 作用 |
|:---|:---|
| `check [FILE]` / `ck` | 只读核对 CMDB 投影。给出文件时再对比清单声明 |
| `init` | 执行 `files/cmdb.sql`，替换 `pigsty` 与 `pglog` 模式 |
| `load` | 在一个事务内，用静态配置清单替换 CMDB 中的全部声明 |
| `dump` | 把 CMDB 内容导出为静态配置清单文件 |
| `enable` | 把 `ansible.cfg` 指向 `inventory.sh`，让 Ansible 从 CMDB 读取 |
| `disable` | 把 `ansible.cfg` 指回 `pigsty.yml` |
{.full-width}

```bash
pig inv cmdb init --plan                 # 预览 init 会替换什么
pig inv cmdb init                        # 创建模式
pig inv cmdb load                        # 把 pigsty.yml 写入 CMDB
pig inv c ck ./pigsty.yml                # 将 CMDB 与指定文件对比
pig inv cmdb enable                      # 让 Ansible 改用 CMDB
pig inv cmdb dump -f pigsty.yml          # 把 CMDB 导出回文件
pig inv cmdb disable                     # 切回 pigsty.yml
```

> [!WARNING]
> `init` 会替换已有的 `pigsty` 与 `pglog` 模式，且不做备份；`load` 会替换 CMDB 中的全部声明行。
> 需要保留的数据请先备份。两者都可以用 `--plan` 预览，替换数据前会要求确认，脚本中需加 `--yes`，
> 见[计划与确认](/zh/cmd/#plan-and-confirm)。

`check FILE` 在 CMDB 健康检查通过时退出码为 0，文件声明仍可能与库中不同。脚本要判断两者一致，应同时检查执行成功和 JSON 或 YAML 中的 `data.equivalent == true`。
计划给出的命令用 `-H` 保留选定项目。显式传入 `-d` 时，请在原命令上沿用相同目标重试，提示中会省略连接信息。

`dump FILE` 会写本地文件，因此命令元数据把 `dump` 标为 `action`。即使使用 `--force`，遇到并发写入冲突也会停止替换。

`dump` 会把长的普通字符串完整写在一行，解析生成的 YAML，确认声明与 CMDB 等价后再写入文件。

PIG 在提交 `load` 前回读写入的声明，并核对动态清单中的组成员和主机变量表的主机集合。
回读失败会回滚本次替换，保留原有声明。新库可从只有全局变量、零台主机的清单开始使用。
如果旧库在首次导入时失败，或一个空组导致所有主机都读不出来，可给现有库单独迁移 `pigsty.inventory` 视图。
按配套 Pigsty 源码的 `files/migration/cmdb-inventory/README.md` 保存旧视图、执行迁移，再用 `pig inv cmdb check` 复核。在已有库上执行 `cmdb init` 会替换整个模式。只使用静态 YAML 的部署无需迁移。 [迁移脚本与回滚步骤](https://github.com/pgsty/pigsty/tree/c9f6bbfd613112f7ac14c3f46c7315ce520b6fbb/files/migration/cmdb-inventory)

目标数据库依次取 `-d, --database`（数据库名、URI 或 libpq 连接串）、环境变量 `METADB_URL`、`service=meta`。
目标文件已存在且内容不同时，`dump` 不会覆盖，除非加 `-f, --force`。`enable` 与 `disable` 也支持 `--plan`。

## 设计记录 {#design-records}

- [部署范围与验收](/zh/design/sty-deployment-flow/)
- [无损 Pigsty Inventory](/zh/design/lossless-inventory/)
- [复用 Pigsty 已经拥有的 CMDB](/zh/design/existing-cmdb-boundary/)
