---
title: "pig inventory"
description: "查看、编辑和校验 Pigsty 配置清单（pigsty.yml），不破坏格式，也不泄露密码"
weight: 155
icon: fas fa-list-check
categories: [参考]
tags: [inventory, sty]
---

`pigsty.yml` 声明了 Pigsty 要部署的每台主机、每个集群和每项参数，密码也都写在里面。手工修改很容易出错：
缩进错一格、多一个重复的键，下一次部署就可能失败；想看一眼集群结构而 `cat` 整个文件，又会把所有密码一起打印出来。

`pig inventory`（别名 `pig inv`）为这个文件提供了更稳妥的工具：只列结构不显示取值；只编辑其中一个片段，
文件其余部分连同注释和格式保持原样；部署前按 Pigsty 的规则校验；对比两份配置清单而不暴露取值。实验性的 `cmdb`
子命令负责在配置清单和 Pigsty 的 PostgreSQL CMDB 之间导入导出。

| 命令 | 别名 | 用途 |
|:---|:---|:---|
| [`inv status`](#inv-status-list-show) | `st` | 查看当前使用的是哪一份配置清单 |
| [`inv summary [MODULE]`](#inv-summary) | `su` | 按节点查看实例，或按集群查看指定模块的详情 |
| [`inv list`](#inv-status-list-show) | `ls` | 列出分组、主机和键及其取值类型，不显示取值 |
| [`inv show`](#inv-status-list-show) | | 原样打印 YAML，包括密码 |
| [`inv edit`](#inv-edit) | `e` | 在 `$EDITOR` 中编辑整个文件或其中一个片段 |
| [`inv validate`](#inv-validate) | `v` | 按 Pigsty 的规则校验文件 |
| [`inv check`](#inv-check) | `ck` | 检查控制节点（以及可选的目标主机）是否具备部署条件 |
| [`inv diff`](#inv-diff) | | 与另一份配置清单对比声明差异，不输出取值 |
| [`inv cmdb`](#inv-cmdb) | | 与 PostgreSQL CMDB 交换配置清单（实验性） |
{.full-width}

## 快速上手 {#quick-start}

```bash
pig inv st                               # 当前用的是哪个文件？
pig inv su                               # 每台主机上有哪些实例？
pig inv su PGSQL                         # 每个 PostgreSQL 集群有哪些实例？
pig inv ls --depth 2                     # 声明了哪些分组和主机？
pig inv edit pg-meta                     # 只编辑 pg-meta 集群
pig inv validate                         # 部署前先校验
pig inv check -p ssh --sudo              # 控制节点能否登录各主机并使用 sudo？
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

`pig inv status` 能识别动态来源，查看和编辑内容需要静态 YAML 文件。
[`pig do`](/zh/do/) 也能把目录或脚本交给 Ansible。[`pig sty deploy`](/zh/sty/#sty-deploy) 要求来源是普通文件。

## inv summary {#inv-summary}

```bash
pig inv summary
pig inv su PGSQL
pig inv summary redis
pig inv summary -H /srv/pigsty -i /srv/pigsty/candidate.yml -o json
```

每个 IPv4 地址占一行，同一节点属于多个组时仍然只列一次。前五列固定为 `NODE`、`PGSQL`、`INFRA`、`ETCD` 和 `MINIO`。
清单中声明了 `VAULT`、`REDIS`、`KAFKA`、`MYSQL`、`JUICE`、`MONGO` 或 `APP` 时，表格会追加对应的列。
例如 `pg-meta-1` 是 `pg-meta` 集群的 1 号实例。`-` 表示没有可确定的实例名，`?` 表示声明冲突。
终端宽度不够时，表格分段显示，每段都保留 `NODE` 列。

PostgreSQL 主库显示为橙色，从库显示为绿色。设置 `NO_COLOR=1` 或重定向输出时，角色写在实例名后面，例如 `pg-meta-1 (primary)`。
角色来自静态清单。PIG 不运行 Ansible，也不连接主机。检查部署就绪状态用 [`pig inv check`](#inv-check)。

**模块详情**　传入任一列名即可查看详情，大小写不限，例如 `pig inv su MinIO`。
首行给出集群数和实例总数。每个集群先列出显式配置的参数，再逐行显示实例名、地址和实例变量。未声明的模块返回 0 个集群、0 个实例。

PIG 从 `all.vars` 中选出属于该模块的参数，再依次应用父组和子组的 `vars`。同名参数只显示覆盖后的值，列表和映射也按整个参数替换。
例如，全局设置了 `pg_version: 17` 和 `pg_conf: oltp.yml`，集群只改了 `pg_version: 18`，就会沿用全局调优模板。
如果单独给某个从库改了端口，这个端口只出现在该实例所在行。

```text
pg-sales · 2 instances
│  ID         pg_cluster=pg-sales
│  INSTALL    pg_version=18
│  BOOTSTRAP  pg_conf=oltp.yml
├─ pg-sales-1  192.0.2.1  pg_seq=1  pg_role=primary
╰─ pg-sales-2  192.0.2.2  pg_seq=2  pg_role=replica  pg_port=5433
```

参数按内置的 Pigsty CMDB 目录归类、分区。例如 `patroni_port`、`pgbouncer_enabled` 和 `pgbackrest_method` 都属于 `PGSQL`。
省略未显式设置的默认值和无法识别的全局变量。凭据、连接串和无法安全展示的标量显示为 `<hidden>`，映射和列表只显示元素个数。

- `NODE` 按 `node_cluster` 分组，默认组名为 `nodes`，每台主机只出现一次。
- `REDIS` 在总览中用 `redis_cluster` 和 `redis_node` 组成节点名。详情按 `redis_instances` 中的端口逐个统计实例，例如 `redis-ms-1-6379`。
- `JUICE` 按 `juice_instances` 中的文件系统名归组，列出各主机上的挂载实例。

**结构化输出**　指定模块时，`-o json` 和 `-o yaml` 返回 `data.kind=pig.inventory.module/v1`、
`module`、`cluster_count`、`instance_count` 和 `clusters`。各集群包含实例数与成员列表。
结果保留来源组、主机地址、已知的 PostgreSQL 角色和变量名，省略变量值以及从变量值生成的显示名称。

不指定模块时，用 `-o json` 或 `-o yaml` 查看完整的 `hosts`、`groups`、各组直接成员、计数、`draft` 和 `review`，结果类型为 `data.kind=pig.inventory.summary/v1`。
没有声明 IPv4 主机、主机键无法解析为 IPv4、仍有已知样例地址或样例密码时，`data.draft` 为 `true`。
实验室实际使用的地址也可能命中样例规则，例如 `10.10.10.10`。用 `data.review` 核对原因，按需用 [`pig inv edit`](#inv-edit) 修改。

## inv status / list / show {#inv-status-list-show}

```bash
pig inv status                          # 当前路径与来源类型
pig inv list                            # 完整拓扑及取值类型
pig inv list pg-meta --depth 1          # 单个集群，只看一层
pig inv show pg-meta                    # 该集群的原始 YAML
```

`status` 显示路径和来源，不执行动态清单。可读的静态 YAML 来源会在 `static_commands` 中列出 `summary` 等可用操作。
`list` 展示结构，即分组、主机、
键，以及每个值是字符串、数字还是列表等类型。输出中仍含组名、主机名和 IP 地址。

`show` 原样打印 YAML，密码也在其中。对待它的输出要像对待文件本身一样，避免写入日志。指定 `-o json` 或 `-o yaml` 时，命令在读取文件前便返回参数错误。

## 选择器 {#selectors}

`list`、`show`、`edit` 可以带一个选择器，定位到某个片段：

```bash
pig inv e                                # 整个配置清单
pig inv e vars                           # 全局参数（all.vars）
pig inv e pg-meta                        # 一个集群分组
pig inv e pg-meta.vars.pg_databases      # 一个嵌套键
pig inv e 'pg-meta.hosts["10.10.10.10"]' # 含点号的键（如 IP 地址）用带引号的方括号
```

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

文件以原子方式替换，属主是执行命令的用户，权限只对属主开放（`0600`）。所以请用运行 Ansible 的账号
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

## inv check {#inv-check}

校验回答「文件写得对不对」，`check` 回答「环境能不能用它部署」。默认只做本地检查：配置清单校验、
Pigsty 目录结构，以及控制节点上必需的工具。用 profile 追加更多检查：

```bash
pig inv check                            # 只做本地检查
pig inv ck -p ansible                    # 追加 ansible-inventory 解析
pig inv ck -p network                    # 追加目标主机网络连通性探测
pig inv ck -p ssh --user admin           # 追加到各主机的 SSH 登录探测
pig inv ck -p ssh --sudo                 # SSH 探测，并在各主机上执行 sudo -n true
```

| 参数 | 简写 | 说明 |
|:---|:---|:---|
| `--profile` | `-p` | 追加检查：`ansible`、`network`、`ssh`，可用逗号组合 |
| `--user` | | SSH 用户（默认为执行命令的用户） |
| `--port` | | 探测的 SSH/TCP 端口（默认 `22`） |
| `--sudo` | | 配合 `ssh`，额外执行 `sudo -n true` |
{.full-width}

SSH 探测在每台主机上只执行 `true`（加 `--sudo` 时再执行 `sudo -n true`）。但登录失败仍会记入目标主机的
认证日志，并计入登录锁定次数。`--user` 和 `--port` 只取命令行的值，不会从配置清单的 `ansible_user`、
`ansible_port` 推断。

[草稿](#inv-summary) 会让 `check` 返回非零状态和 `ready=false`，即使静态校验已通过。
本地工具和所选的 Ansible 解析仍会检查，网络、SSH 和 sudo 探测跳过。部署后检查服务用 [`pig sty verify`](/zh/sty/#sty-verify)。

## inv diff {#inv-diff}

将当前配置清单与另一个文件对比，按路径和取值类型列出新增、删除和变更的声明，不打印任何取值。替换文件之前，
可以先用它审一遍改动。

```bash
pig inv diff other.yml
pig inv diff other.yml -o json
```

## inv cmdb（实验性） {#inv-cmdb}

Pigsty 可以把配置清单存进 PostgreSQL 而不是 `pigsty.yml`：使用 `files/cmdb.sql` 定义的 `pigsty` 与
`pglog` 模式，由 `inventory.sh` 作为 Ansible 的配置清单脚本。`pig inv cmdb` 负责在文件和数据库之间搬运
配置清单。这组命令的接口可能还会变化。

| 子命令 | 作用 |
|:---|:---|
| `check` | 只读：检查 CMDB 内容，可选与静态配置清单比对 |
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
pig inv cmdb check                       # 确认 CMDB 与文件一致
pig inv cmdb enable                      # 让 Ansible 改用 CMDB
pig inv cmdb dump -f pigsty.yml          # 把 CMDB 导出回文件
pig inv cmdb disable                     # 切回 pigsty.yml
```

> [!WARNING]
> `init` 会替换已有的 `pigsty` 与 `pglog` 模式，且不做备份；`load` 会替换 CMDB 中的全部声明行。
> 需要保留的数据请先备份。两者都可以用 `--plan` 预览，替换数据前会要求确认，脚本中需加 `--yes`，
> 见[计划与确认](/zh/cmd/#plan-and-confirm)。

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
