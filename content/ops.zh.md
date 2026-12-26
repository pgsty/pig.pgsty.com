---
title: "Pigsty 模块运维命令"
linkTitle: "模块运维"
description: "在控制端选择已声明的主机和进程，预览并执行 PostgreSQL、节点、基础设施、etcd 和 Redis 操作。"
weight: 157
icon: fas fa-network-wired
categories: [Reference]
tags: [cli, inventory, sty, postgres]
---

在控制端选择一份静态 Pigsty 清单，就可以按名称定位对象、检查实时状态或执行指定范围的剧本。
管理本地 PostgreSQL 请用 [pig pg](/zh/pg/)，首次安装请用 [pig sty deploy](/zh/sty/)。
本文对应 PIG v{{< param source_version >}}。升级控制端前，先用 `pig version` 查看本机版本并检查[项目兼容性](#compatibility)。

```bash
# 在 Pigsty 项目中显式指定清单
pig pgsql list pg-test -H . -i lab.yml --explain
pig pgsql status pg-test -H . -i lab.yml --timeout 10s -o json
pig pgsql add-ins pg-test-3 -H . -i lab.yml --plan
pig node list 'redis.ins=redis-test-1-*' -i lab.yml --explain
pig redis set-conf 'redis-test-1-6379,redis-test-2-6380' -H . -i lab.yml --plan
```

## 范围与执行 {#scope}

沿用[清单选择规则](/zh/inventory/#source-selection)。相对 `-i` 路径从调用目录解析。
清单必须是不可执行的普通 YAML 文件，变更使用 IP 主机键。
在线操作需要配套的 Pigsty 项目、Ansible、SSH、提权权限及目标端 Python 3。
请把有效变量放在同一份清单中，外部主机或分组变量目录可能改变范围。

请使用可信的 Pigsty 项目。模块命令可直接使用原生任务，也能识别 PostgreSQL 角色、PgBouncer、Grafana 数据源和 etcd 认证的部分旧版任务。
需要适配时，PIG 会为当前步骤准备私有的临时剧本和任务文件，因此 `-v` 可能显示临时路径。项目中的剧本和角色文件保持原样。
这项适配仅适用于模块命令。`pig sty deploy` 仍按项目自带的部署剧本运行。

`--plan` 会将兼容性检查标为待执行。在线执行时，PIG 先核对任务结构和 Ansible 主机范围，再保存声明。
遇到无法识别的任务，请检查错误中列出的文件，确认剧本、角色和辅助脚本来自同一套项目。`-y` 不能跳过这项检查。

- `SEL` 可以写成一个位置参数或一个 `-l EXPR`。只有查询可以省略范围。
  裸名有歧义时用 `cls=`、`ins=`、`group=`、`host=`、`node=` 或 `ip=` 限定身份。
- 可以使用带引号的通配符 `'pg-test-[23]'`，或独立正则 `'ins=~^pg-test-[23]$'`。
  用逗号合并正向匹配，再用 `&` 求交、`!` 排除。变更时每个条件都要命中。
  例如 `'pg-test,&role=replica,!pg-test-3'` 选出排除第三个实例后剩余的声明副本。
- `CLS` 要求精确的逻辑集群名或 `cls=NAME`。`INS` 要求精确实例名或唯一端点。
  Redis 进程可用实例名或 IPv4:端口选择。Redis 节点用 `redis.node=NAME`。
- 所有 `list` 支持 `--explain`，所有 `status` 支持正时长 `--timeout`，默认每个目标 10 秒。
  文本表格省略空列和重复的身份列。`Declared` 是清单角色，`Live` 是实际角色。
  同一秒的观测时间和来源统一列在表尾，时间不同则逐行显示 UTC 时间。
  非零退出时也请检查逐项观测，不可达目标仍在结果中。
- 所有变更支持 `--plan`、`-y`、`-f N`、`--progress`、`-q` 和 `-v`。预览与确认互斥，静默与详细输出互斥。
  并发数必须为正，串行操作最多为 1，离线编辑省略此选项。
  参见[确认机制](/zh/cmd/#plan-and-confirm)和[结构化输出](/zh/cmd/#automation)。
  预览不会访问主机或读取密码来源。执行时重新解析范围。

显式指定 `--log-path` 时，请确保父目录已存在且日志文件可写。即使只列出目标或查看计划，PIG 也会打开该文件。打开失败时，命令以 1 退出，清单保持原样。

用 `pig pgsql add-ins --help -o json` 查看参数。变更命令的位置范围可用 `--limit` 替代，帮助中的 `required_unless` 会标明这一点。
用户和数据库命令必须同时给出对象名和 `-l CLS`。`node add-pkg` 必须用 `-l` 选择主机，包名可以省略。

机器帮助中的 `schema.confirm` 表示最低确认要求。所有删除操作，以及 `etcd set-conf`、`etcd set-cert`、
`node set-ntp`、`node set-repo`、`node set-tune`、`redis set-conf` 和 `redis set-sentinel` 都需要确认。
声明的权限和运行时检查可能增加确认要求。

> [!WARNING]
> 确认前请检查直接主机、委派目标、软件包和数据保留策略。删除操作可能停服并永久清除数据。
> 拓扑操作保留原清单。退役后请先更新声明，再刷新服务和监控。
> 遇到部分完成或状态未知时，先核对实际状态再重试。

## 阅读任务进度 {#progress}

在 `pig --help` 的 **Pigsty Module Admin Commands** 分组中可以找到这五个模块。
49 条变更命令使用与 [`pig sty deploy`](/zh/sty/#deploy-verbosity) 相同的面板布局和详略开关。
`list` 和 `status` 保留各自的查询结果。

```bash
# 预览每一步的标签和命令。不会读取密码、连接主机或启动 Ansible
pig pgsql add-ins pg-test-3 -H . -i lab.yml --plan -v
pig pgsql set-svc pg-test -H . -i lab.yml --plan -vv
```

用 `--plan` 查看所有剧本、直接主机、委派目标、风险和核验要求。
实际执行直接进入当前步骤的进度表。标题显示操作、对象和步骤编号，`Direct` 标出直接主机，
`Delegate` 列出委派目标。Redis 进程保留主机和端口配对。需要确认时，提示会单独列明完整范围和风险。
输入确认或密码期间面板暂停刷新。仅编辑清单的 `--no-apply` 没有剧本进度表。

表格按顶层标签分行，右侧列出子标签。下方显示当前任务、耗时、等待中的主机数和各主机的结果。
例如，刷新服务时，配置已经分发，正在重载 HAProxy，面板可能显示如下两行。

```text
01 ✓ id                 ✓ node-id  ✓ pg-id
02 ▶ pg_service         ✓ pg_service_config  ▶ pg_service_reload
```

`·` 表示尚未观察到该标签。`▶` 标出当前任务，`✓` 表示观察到成功执行，`–` 表示只观察到跳过，
`!` 表示有异常，`?` 表示事件不完整或步骤中断。同一标签后续可能再次亮起。
进度条以当前剧本的顶层标签和最后的独立核验为单位。动态任务数和主机数另计。
事件缺失时隐藏百分比。只有回执通过检查且独立核验成功，面板才会显示 100%。
配置检查和服务重载可能共享一个标签。例如，`pg_service_reload` 下的语法检查通过后，
若应执行的 HAProxy 重载缺失，PIG 会报告对应主机和标签。若已明确配置 `pg_reload: false`，
则只核验分发，并在回执中注明。

多步操作分别核验。默认实时面板把已完成的中间步骤收成一行，最后一张表保留在终端中。
例如，PG 扩容分为新成员初始化和原成员服务刷新。第二步失败时先核对现场，再按提示只重试 `set-svc`。
如果启用 `--with-node`，第一步是纳管节点。

剧本已完成但核验进程没有返回可用证据时，该步标记为 `unknown`。若核验读到了仍未清理的连接池条目，
该步标记为 `failed`。两种情况都返回非零。先检查现场，保留清单中的 `absent`，用原删除命令重试。

| 选项 | 文本输出 |
|:---|:---|
| `-qqq` / `-qq` / `-q` | 依次为成功时静默、仅汇总、显示主要步骤。密码风险警告仍会显示。 |
| 默认 | 实时显示标签表、当前任务和主机状态，最后给出核验结果。逐行模式只记录范围、预检、主要阶段、异常和核验。 |
| `-v` | 增加变更命令和主机事件。预览显示原清单路径，执行时显示临时清单副本的路径。 |
| `-vv` | 增加有效清单、范围检查与独立核验的命令，事件中显示任务序号、标签和模块。 |
| `-vvv` | 切换到逐行事件，显示事件序号、循环计数和任务耗时。 |
| `-vvvv` | 增加工作目录、时间戳和等待中的主机数。 |

`--progress=auto` 在交互终端刷新面板，管道和 CI 默认逐行输出。
`--progress=plain` 固定逐行输出，`--progress=tui` 请求实时刷新，标准错误被重定向或 `TERM=dumb` 时退回逐行输出。
`NO_COLOR=1` 关闭颜色。不能混用 `-q` 和 `-v`。

模块命令的详略开关只控制 PIG 展示。所有档位都保留核验，禁止 `--progress=raw`，
不会把详细开关传给 Ansible，也不输出任务原文、循环值、密码或子进程输出。
进度写到标准错误。选择 JSON 或 YAML 后关闭面板，标准输出只包含一份计划或结果。

## PostgreSQL {#pgsql}

```bash
# 先在一次性项目中预览
pig pgsql add-user alice -l pg-test --roles dbrole_readwrite -p -i lab.yml --plan
pig pgsql add-db app -l pg-test --owner alice -i lab.yml --plan

# 保存声明供审核，之后应用同一份声明
pig pgsql add-user alice -l pg-test -p --no-apply -i lab.yml
pig pgsql set-user alice -l pg-test -H . -i lab.yml
```

| pig pgsql | 操作 |
|:---|:---|
| `list [SEL]` | 查看声明的集群、实例、机器、IP 和角色 |
| `status [SEL]` | 检查恢复状态、可写性、复制及主库漂移 |
| `add-cls CLS [--with-node]` | 初始化空集群，可先纳管机器 |
| `add-ins SEL [--with-node]` | 初始化同一集群的新副本，刷新已有成员的服务 |
| `del-cls CLS` | 删除整簇及策略允许删除的备份 |
| `del-ins SEL` | 逐个复查角色并移除部分非主成员 |
| `add-user USER -l CLS` | 唯一追加用户声明，再创建或更新角色 |
| `set-user USER -l CLS` | 应用已有用户声明 |
| `del-user USER -l CLS` | 标记 absent，删除角色并核验连接池清理 |
| `add-db DB -l CLS` | 唯一追加数据库声明，再创建或更新数据库 |
| `set-db DB -l CLS` | 应用已有数据库声明，保留原库 |
| `del-db DB -l CLS` | 标记 absent，删除数据库并核验连接池和数据源 |
| `set-hba SEL [--only postgres\|pgbouncer]` | 分发两端或指定一端的认证规则，跳过禁用组件 |
| `set-svc SEL` | 刷新 HAProxy。远端代理要求选中整簇 |
| `set-ssh CLS` | 在启用交换的成员间分发 DBSU 公钥 |
| `set-conf SEL` | 分发 Patroni 配置。动态 DCS 配置用 [pig pt](/zh/pt/) |
| `set-cert SEL` | 签发并分发服务端证书，随后单独加载 |

两条拓扑删除命令均支持 `--keep-data`、`--keep-backup` 和 `--uninstall`。
默认保留软件包，按清单策略处理数据和备份。`pg_reload=false` 时，分发完成后需自行加载。

`del-cls` 或 `del-ins` 删除本地备份时，PIG 会检查 `<pg_fs_backup>/<pg_cluster>-<pg_version>` 是否已移除。
优先使用清单中的 `pg_version`，省略时取所选项目 `pg_remove` 角色的默认值。若预检无法确定数字大版本，请在清单中指定 `pg_version` 后重试。`--keep-backup` 会保留备份并跳过这项检查。

### 业务声明 {#objects}

只有 `add-user`、`add-db`、`del-user`、`del-db` 支持 `--no-apply`。
请将待编辑的列表放在集群专属组内。PIG 保存后会重新读取声明。
失败时检查 `data.inventory.state`、`data.runtime`、`data.steps` 和 `next_actions`。
新增落盘后用 `set` 恢复，已标记 absent 的条目用原 `del` 恢复。
重试命令保留所选清单、项目和显式输出格式。请先复查范围，按需重新确认。
即使角色已经删除，重放 `del-user` 仍可清理该用户残留的 PgBouncer 记录。
PIG 保护管理账号和默认业务角色。在线应用角色成员关系或开启权限时需要确认。
删除数据库可能终止会话。absent 条目保留凭据等原字段，再次使用同名对象前请先审核。
常规创建或更新拒绝重建、嵌套删除、撤权和基线 SQL。

| 选项 | 规则 |
|:---|:---|
| 两条新增命令 | `--comment TEXT`、`--connlimit N`（至少为 −1）、`--pgbouncer[=false]`。只保存显式字段 |
| 用户 | `--roles LIST`、`--login`、`--createdb`、`--createrole`、`--inherit`。布尔值可用 `=false` |
| 用户有效期 | `--expire-at YYYY-MM-DD` 或 `--expire-in DAYS`，天数为正。重放相对有效期可能延长权限 |
| 数据库 | `--owner ROLE`、`--extensions LIST`、`--encoding NAME`、`--locale NAME`、`--template DB`。请先安装扩展包 |

列表用逗号分隔，名称不可重复。`add-user` 省略密码选项时不写密码字段，新角色无密码，重放保留已有密码。
在用户名之后使用 `-p` 或 `--password` 可隐藏输入两次。若紧跟非选项参数，该参数会作为明文。
建议使用提示输入，命令行参数可能出现在进程列表和历史记录中。
在用户名之前或值以短横线开头时，请使用 `-p=VALUE` 或 `--password=VALUE`。
也可单独使用 `--password-env NAME`、`--password-file PATH`（私有普通文件）或 `--password-stdin`。
文件和标准输入接受一行并保留空格。密码来自标准输入且操作需要确认时使用 `-y`。
默认保存 SCRAM-SHA-256 校验串。显式 `--scram` 和经确认的 `--plaintext` 互斥，都需要密码来源。
已有校验串请放入经审核的声明。Citus 的密码分发需单独处理。PIG 会拒绝带密码的 Citus 用户新增、更新，以及使用含密码用户清单的初始化和扩容。SCRAM 校验串同样受限。

带密码的角色 SQL 通过标准输入送给 `psql`。若旧版连接池脚本只支持添加用户，删除时会精确匹配带引号的用户名，移除对应记录后重载连接池。
若拆分版剧本显式调用 `pgb-user --remove`，仍需配套的脚本。删除已注册的数据库时，PIG 会在每台基础设施节点上核对 Grafana 接口和生成的数据源文件。

## 机器节点 {#node}

```bash
pig node add-pkg jq htop -l pg-test -i lab.yml --plan
pig node set-repo pg-test --modules node,pgsql -i lab.yml --plan
```

| pig node | 操作 |
|:---|:---|
| `list [SEL]` | 每台机器一行，允许用 `pgsql.ins=pg-test-2` 等模块身份选择 |
| `status [SEL]` | 检查管理通道及已启用的代理 |
| `add SEL` | 纳管已有机器 |
| `del SEL` | 退役空闲节点，注销监控，清理代理、日志、负载均衡与 VIP 配置 |
| `add-pkg [PKG...] -l SEL` | 安装指定包，省略包名时使用声明的 `node_packages` |
| `set-hosts SEL` | 更新受管 hosts 条目 |
| `set-dns SEL` | 更新客户端解析配置 |
| `set-ntp SEL` | 更新并重启 chrony |
| `set-repo SEL [--modules LIST]` | 配置上游软件源 |
| `set-tune SEL` | 应用 tuned 配置 |
| `set-cert SEL` | 分发信任的 CA |

## 基础设施 {#infra}

```bash
pig infra set-env infra-2 --only etcd -i lab.yml --plan
pig infra set-repo infra-1 --modules node,pgsql -i lab.yml --plan
```

| pig infra | 操作 |
|:---|:---|
| `list [SEL]` | 列出 infra 组成员 |
| `status [SEL]` | 检查已启用的代理、监控、日志和仪表盘服务 |
| `add SEL` | 复用控制端 CA 和已运行的基础设施新增成员 |
| `del INS` | 退役单个成员，在各成员注销并清除本地软件包、仓库、监控及 Grafana 数据 |
| `set-repo SEL [--modules LIST]` | 在已启用的成员上构建本地软件仓库 |
| `set-nginx SEL` | 配置并重载 Nginx |
| `set-portal SEL` | 渲染门户首页 |
| `set-dns SEL` | 刷新服务端 DNS 记录 |
| `set-cert SEL` | 签发并分发基础设施证书 |
| `set-env SEL [--only patroni\|etcd]` | 刷新所有管理环境或指定其中之一 |
| `set-dashboard SEL` | 配置 Grafana 仪表盘 |

重新加入已退役的成员时，软件包可能以 root 身份重建 `/var/lib/grafana`。
若项目只准备了插件子目录，`infra add` 会在启动前将父目录交给 Grafana 用户。此步骤不会递归修改目录内容，`set-dashboard` 也不会运行它。

## etcd {#etcd}

```bash
pig etcd status etcd -H . -i lab.yml
pig etcd set-cert etcd -H . -i lab.yml --plan
```

| pig etcd | 操作 |
|:---|:---|
| `list [SEL]` | 列出声明的投票者与 learner |
| `status [SEL]` | 查看集群 ID、成员 ID、领导者与健康票数 |
| `add-cls CLS` | 初始化全新集群并核验认证、成员身份和健康票数 |
| `del-cls CLS` | 检查依赖和快照后停用全体成员 |
| `add-ins INS` | 使用已有集群初始化语义加入单个投票者或 learner |
| `del-ins INS` | 核实该 ID 已离群后再清理 |
| `set-conf SEL` | 逐个配置并重启成员 |
| `set-cert SEL` | 串行更换证书并复查多数派 |

learner 不计票。离线的投票成员仍计入计算多数派所需的总票数。若重启后健康票不足，命令在变更服务前停止。当前成员恢复后才能继续。请单独刷新客户端。
对 learner，PIG 先在声明的投票节点上认证，再通过 TLS 查询 learner 的维护接口，核对集群 ID、成员 ID、领导者和已应用的 Raft 日志索引。
整簇退役前请迁移所有使用方，移除清单中的 PostgreSQL 依赖。
将 `PIG_ETCD_SNAPSHOT` 指向能用 `etcdutl snapshot status` 读取的本地恢复快照。先核对集群来源并做隔离恢复演练。

## Redis {#redis}

```bash
pig redis list 'redis-test-1,!redis-test-1-6379' --as node -i lab.yml
pig redis del-ins 10.10.10.12:6380 --keep-data -i lab.yml --plan
```

| pig redis | 操作 |
|:---|:---|
| `list [SEL] [--as ins\|node\|cls]` | 先选进程再分组显示。用 `port=6380` 指定端口 |
| `status [SEL]` | 查看逐端口角色、复制及模式就绪状态 |
| `add-cls CLS` | 创建整簇，复查原生槽位覆盖或 Sentinel 监控 |
| `del-cls CLS` | 退役整个集群 |
| `add-node RNode` | 安装单个节点及其全部端口 |
| `del-node RNode` | 退役单个节点，保留其他节点 |
| `add-ins INS` | 在已有进程旁增加一个端口 |
| `del-ins INS` | 移除单个端口，保留同机进程、共享包和 exporter |
| `set-conf SEL` | 按选定的主机端口配对依次重启 |
| `set-exporter SEL` | 按完整节点刷新 exporter |
| `set-monitor SEL` | 按完整节点注册监控和日志 |
| `set-sentinel CLS` | 为完整 Sentinel 集群应用监控定义 |

`RNode` 可以是 Redis 节点名、`redis.node=NAME` 或唯一 IP。
删除支持 `--keep-data`。只有整簇和节点删除支持 `--uninstall`。
原生 Cluster 已有集群的加入、迁槽与退群请另行处理。
新增进程、执行 `set-conf` 或 `set-sentinel` 后，每个进程最多等待 30 秒，复查复制、仲裁或槽位覆盖。仅在进程已存在但尚未就绪时重复只读探测，探测出错即停止。
退役后，`/etc/redis/` 下可能保留实例配置。复用端口前先检查旧配置。即使端口空闲，已有配置也会阻止创建。

## 项目兼容性 {#compatibility}

新建项目时，用 [`pig sty init -v {{< param pigsty_version >}}`](/zh/sty/#sty-init) 选择与 PIG 配套的 Pigsty 版本。

如果仍使用 [Pigsty v4.7.0](https://repo.pigsty.cc/src/pigsty-v4.7.0.tgz)，请在执行模块命令前核对源码包。
[v4.7.0 正式发布清单](https://github.com/pgsty/pigsty/releases/download/v4.7.0/SHA256SUMS) 中的源码包 SHA-256 为 `afee6726fc67b4e6bebce0af56e1f017b9868ca060468653ec1ce2b27fe00943`。
可用 `shasum -a 256 pigsty-v4.7.0.tgz` 核对本地副本。

较早的同名包缺少禁用 PgBouncer 时的判断和受保护的 Grafana 仪表盘任务。
PIG 遇到这类任务结构，会在应用 `pgsql add-db`、`set-db`、`del-db`、`infra add` 或 `infra set-dashboard` 前停止。
v4.6.0 等旧版本还有其他限制。请在新目录准备项目，核对清单和本地定制后再切换 `-H`。
单独下载新包不会更新已有项目。验证范围见[设计记录](/zh/design/module-operations/#verification)。

即使没有 `infra` 组，`redis del-ins` 也会先核对停服和数据删除是否仅作用于所选进程。
对于可识别的旧监控模板，PIG 在临时副本中按数值比较端口，兼容带引号和不带引号的键。
退役后先核对剩余端口，再更新清单，避免下次注册时把已退役的端口加回监控。
