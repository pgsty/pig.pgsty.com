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
| [`inv status`](#inv-status-list-show) | | 查看当前使用的是哪一份配置清单 |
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
pig inv status                           # 当前用的是哪个文件？
pig inv list --depth 2                   # 声明了哪些集群和主机？
pig inv edit pg-meta                     # 只编辑 pg-meta 集群
pig inv validate                         # 部署前先校验
pig inv check -p ssh --sudo              # 控制节点能否登录各主机并使用 sudo？
```

需要不含配置值的结果时用 `list` 或 `status`。`show` 输出原始 YAML；`edit` 的结构化输出须配合 `--from`；`cmdb dump` 的结构化输出须指定目标文件。

## 来源选择 {#source-selection}

`pig inventory status` 按下列顺序报告第一个已配置的来源。切换不同的 Pigsty 目录时，推荐用 `-i` 指定绝对路径。

| 优先级 | 来源 | 相对路径的基准 |
|:---|:---|:---|
| 1 | `-i, --inventory PATH` | 调用时的当前目录 |
| 2 | `PIGSTY_INVENTORY` | 调用时的当前目录 |
| 3 | `~/.pig/config.yml` 中的 `inventory` | Pigsty 目录 |
| 4 | `ansible.cfg` 的 `[defaults] inventory` | `ansible.cfg` 所在目录 |
| 5 | `pigsty.yml` | Pigsty 目录 |

用 `-H, --home` 指定 Pigsty 目录。未指定时，PIG 依次检查配置项 `home`、`~/pigsty` 中是否有 `ansible.cfg`。已选来源无效时会报告在该项上遇到的问题。`status` 可以识别缺失、静态或动态来源，无需执行清单脚本。

配置来源时尽量使用绝对路径。`sty deploy` 会检查清单文件，调用 Ansible 时却不传 `-i`；`do` 会传显式指定的 `-i`。部署或运维前还须核对 Ansible 在 Pigsty 目录中实际选择的清单。

## inv status / list / show {#inv-status-list-show}

```bash
pig inv status                          # 当前路径与来源类型
pig inv list                            # 完整拓扑及取值类型
pig inv list pg-meta --depth 1          # 单个集群，只看一层
pig inv show pg-meta                    # 该集群的原始 YAML
```

`status` 报告选中的路径以及它是怎么被选中的，不会执行动态配置清单。`list` 展示结构，即分组、主机、
键，以及每个值是字符串、数字还是列表等类型。它不含取值，可以放心贴进工单，或交给 Agent 分析。

`show` 原样打印 YAML，密码也在其中。对待它的输出要像对待文件本身一样，不要贴进日志。加 `-o json`
也不会改变这一输出。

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

在 `$VISUAL / $EDITOR` 中打开选中的片段，保存后写回文件。文件其余部分，包括注释、键的顺序和格式，都保持原样。

```bash
pig inv edit                             # 整个文件
pig inv e pg-meta                        # 一个集群
pig inv e vars --from vars.yml           # 用文件内容替换片段，不打开编辑器
cat vars.yml | pig inv e vars --from -   # 同上，从标准输入读取
```

`--from FILE` 从文件读取替换片段，`--from -` 从标准输入读取，两种方式均不打开编辑器。交互编辑优先使用 `VISUAL`，其次 `EDITOR`。保存前会校验修改结果，并复核原文件是否已被改动。编辑无效或发生冲突时，PIG 会报告保留的私有临时副本。写回时去掉组和其他用户的权限，保留更严格的属主权限，通常为 `0600`。请以实际运行 Ansible 的账号编辑，以便该账号拥有新文件。

## inv validate {#inv-validate}

按 Pigsty 的规则校验一份完整的静态配置清单：YAML 本身合法（单个文档、无重复键），符合 Ansible 的分组与主机约定，
并满足 Pigsty 的要求，如 `admin_ip`、`infra` 分组、以 IPv4 地址作为主机键。错误信息不会打印配置取值。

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

校验只看声明本身，不会推算 Ansible 在每台主机上最终生效的变量值。

用本版校验时，`pg_users[].roles` 应使用普通角色名。保留原文件；导出的清单还要交给其他 YAML 解析器时，请核对可能被解释成其他类型的标量。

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

## inv diff {#inv-diff}

将当前配置清单与另一个文件对比，按路径和取值类型列出新增、删除和变更的声明，不打印任何取值。替换文件之前，
可以先用它审一遍改动。

```bash
pig inv diff other.yml
pig inv diff other.yml -o json
```

## inv cmdb（实验性） {#inv-cmdb}

Pigsty 可从 PostgreSQL 为 Ansible 提供配置清单。实验性的 `pig inv cmdb` 使用 Pigsty 目录下 `files/cmdb.sql` 定义的 `pigsty`、`pglog` 模式。请按操作选择数据库账号：读取投影、写入声明行、创建或替换模式需要不同的数据库权限。

`-d, --database` 接受数据库名、URI 或 libpq 连接串；未指定时依次使用 `METADB_URL` 和 `service=meta`。凭据宜放在该账号的 PostgreSQL 客户端配置中。运行 Ansible 的账号必须能使用生成的 `inventory.sh`。

### 初始化并导入 CMDB {#cmdb-init-load}

```bash
pig inv cmdb init --plan  # 检查目标库和 SQL 将替换的范围
pig inv cmdb init         # 在核对过的数据库中初始化模式
```

全新初始化的空库需要先导入主机声明。主机数为零时，动态清单为 NULL，原生 load 及其预览均报 `CMDB_INVENTORY_FAILED`，加 `--yes` 也无效。请在配套 Pigsty 发行包目录使用 `bin/inventory_load`，该脚本依赖 PyYAML 和 psycopg2，会直接替换声明，务必先确认目标为空库。示例中的 `service=meta` 必须指向刚才初始化的同一数据库。

```bash
cd ~/pigsty                                         # 进入配套 Pigsty 发行包目录
bin/inventory_load -p pigsty.yml -d 'service=meta'  # 仅在确认空库时进行首次导入
pig inv cmdb check ./pigsty.yml                     # 验证投影并核对清单声明
```

CMDB 已有主机声明后，日常更新使用原生 load。先核对目标数据库和预览结果，再执行。

```bash
pig inv cmdb load ./pigsty.yml --plan  # 校验修改后的清单并比较声明
pig inv cmdb load ./pigsty.yml --yes   # 执行已核对的替换操作
```

> [!WARNING]
> `init` 会替换已有的 `pigsty`、`pglog` 模式，请事先备份。两个模式都不存在时无需确认。源文件与 CMDB 不同时，`load` 在事务中替换全部声明行；声明相同时不写入。交互文本模式下，PIG 会在替换前要求确认。无人值守时先审核 `--plan`，另行执行时再加 `--yes`。

`load` 省略文件时读取当前静态 YAML 清单。当前来源为动态脚本时须显式传入静态文件。`--strict` 将校验警告按失败处理。`init`、`load` 的 `--plan` 与 `--yes` 均互斥。

### 检查、导出与切换配置来源 {#cmdb-check-dump-switch}

```bash
pig inv cmdb check                   # 检查库内对象和配置清单投影
pig inv cmdb check ./pigsty.yml      # 同时比对该文件中的声明
pig inv cmdb enable --plan           # 预览切换到 inventory.sh 的操作
pig inv cmdb enable                  # 将 Ansible 切换到读取数据库的脚本
pig inv cmdb dump ./cmdb-export.yml  # 导出一份单独的静态 YAML 文件
pig inv cmdb disable --plan          # 预览恢复静态清单的操作
pig inv cmdb disable                 # 将 ansible.cfg 改回 pigsty.yml
```

不传文件时，`check` 检查 CMDB 本身；传入文件后还会比较声明，相同则报告等价，有差异则给出警告。`dump` 导出的 YAML 含有凭据。文本模式下省略目标文件会将原始 YAML 写到标准输出；JSON/YAML 结果模式必须给出目标文件。`-f, --force` 只适用于文件，允许覆盖内容不同的目标。导出恢复的是声明，请保留原始 YAML 中的注释和排版。

`enable` 检查 CMDB，安装或更新受管理的 `inventory.sh`，再切换 `ansible.cfg` 里唯一的 `[defaults] inventory` 指令。已有自定义指令或无法识别的脚本时会拒绝覆盖。`disable` 要求有属主可控的静态 `pigsty.yml`，并将 Ansible 切回该文件。若要保留 CMDB 中的改动，请先审核导出内容并更新该文件。切换来源本身不会复制声明。

## 设计记录 {#design-records}

- [无损 Pigsty Inventory](/zh/design/lossless-inventory/)
- [复用 Pigsty 已经拥有的 CMDB](/zh/design/existing-cmdb-boundary/)

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/inventory.zh.md)

已按本版实现核对静态配置清单编辑、导出与 CMDB 确认条件。
