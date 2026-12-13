---
title: "pig"
description: "命令全景、全局选项，以及所有 pig 命令共用的约定：以哪个用户执行、如何预览与确认危险操作、脚本和 Agent 怎么读结果"
weight: 100
icon: fas fa-terminal
categories: [参考]
tags: [cli]
---

`pig` 的命令分三组：软件包管理、本机 PostgreSQL 运维、Pigsty 管理。本页先给出命令全景，
再说明它们共同遵守的规则：PostgreSQL 工具以哪个用户执行，危险操作如何预览和确认，脚本与
Agent 如何读取结果。`pig install`、`pig context` 这类没有独立页面的命令也写在这里。

`pig help COMMAND` 或 `pig COMMAND --help` 显示当前所装版本的实际选项。

## 命令一览 {#commands}

| 分组 | 命令 | 用途 |
|:---|:---|:---|
| 软件包 | [`pig repo`](/zh/repo/) | 添加 PGDG 与 Pigsty 仓库，或制作离线仓库 |
| | [`pig ext`](/zh/ext/) | 检索扩展目录，安装、升级、卸载扩展包 |
| | [`pig install`](#pig-install) | 按别名（`pg18`、`vector`）或原生包名安装软件包 |
| | [`pig build`](/zh/build/) | 从源码构建扩展的 RPM/DEB 包 |
| 本机 PostgreSQL | [`pig pg`](/zh/pg/) | 初始化、启停、连接和维护本地实例 |
| | [`pig pt`](/zh/pt/) | 对 Patroni 集群执行 patronictl，附带本地服务与日志命令 |
| | [`pig pb`](/zh/pb/) | 创建、查看、清理 pgBackRest 备份 |
| | [`pig pitr`](/zh/pitr/) | 把实例恢复到指定时间点，自动处理服务启停 |
| | [`pig pe`](/zh/pe/) | 读取 pg_exporter 指标、重载其配置 |
| Pigsty | [`pig sty`](/zh/sty/) | 安装 Pigsty、生成配置、执行部署、管理 Grafana 仪表盘 |
| | [`pig inventory`](/zh/inventory/) | 查看、编辑、校验 Pigsty 配置清单，不破坏原有格式 |
| | [`pig do`](/zh/do/) | 执行 Pigsty 管理剧本：创建集群、数据库、用户 |
| Pigsty 模块运维 | [`pig pgsql`, `node`, `infra`, `etcd`, `redis`](/zh/ops/) | 按清单选择模块对象、检查现状并预览或应用变更 |
| 辅助 | [`pig status`](#helper-commands) | 查看操作系统、已装的 PostgreSQL 和到 Pigsty 下载镜像的连通性 |
| | [`pig context`](#pig-context) | 一次输出本机全貌，用于排障或交给 Agent |
| | [`pig update`](#helper-commands)、[`pig version`](#helper-commands) | 升级 pig；查看版本 |
{.full-width .wide .expand}

## 全局选项 {#global-options}

| 选项 | 用途 |
|:---|:---|
| `-o, --output FORMAT` | `text`（默认）、`json`、`yaml` 或 `json-pretty`，见[脚本与 Agent](#automation) |
| `-H, --home PATH` | 选择 Pigsty 项目目录。`sty init` 和 `sty setup` 也接受 `-p`，同时指定时须指向同一目录 |
| `-i, --inventory PATH` | Pigsty 配置清单文件，见[配置源选择](/zh/inventory/#source-selection) |
| `--log-level LEVEL` | `debug`、`info`（默认）、`warn`、`error`、`fatal` 或 `panic` |
| `--log-path PATH` | 日志写入文件而不是终端 |
| `--debug` | 等同于调试级别日志 |
| `-h, --help` | 显示帮助；配合 `-o json` 输出机器可读的命令树 |
{.full-width}

## 以数据库用户执行 {#run-as-dbsu}

PostgreSQL 工具必须以数据目录属主的身份运行，也就是数据库超级用户（dbsu）。`pig pg`、
`pig pb`、`pig pitr`、`pig pt` 会自动切换用户，你用自己的账号或 root 直接执行即可：

- dbsu 依次取 `--dbsu NAME`、`$PIG_DBSU`，默认为 `postgres`。
- 当前就是该用户时直接执行；root 用 `su` 切换；其他账号用 `sudo -H -u postgres`，需要相应的
  sudo 权限。
- 你传入的相对路径（如 `-D ./data`、`-f script.sql`）在切换用户之前按当前目录解析。
- 服务管理命令（`pig pg svc`、`pig pt svc`）和软件包命令需要 root 或 sudo。

## 预览与确认 {#plan-and-confirm}

`pig pitr`、`pig pb restore` 和 `pig pg promote` 都支持用 `--plan` 预览，并在执行前要求确认。
原地恢复到已有数据目录时，预览和执行要传相同的 pgBackRest 参数。

```bash
pig pitr -t "2026-11-27 09:30:00+08" --plan -- --delta  # 预览
pig pitr -t "2026-11-27 09:30:00+08" -- --delta         # 交互确认
pig pitr -t "2026-11-27 09:30:00+08" --yes -- --delta   # 在脚本中确认
```

- `--plan` 列出准备执行的动作。请查看计划中各项前置条件的状态，部分检查要到执行时才会进行。
- 在文本模式下，这三个命令等待输入 `y` 或 `yes`。输入其他内容或标准输入已关闭时，操作会取消。
- 在 JSON 或 YAML 模式下，这三个命令执行时若需要确认，缺少 `--yes` 会返回退出码 `7`。
  查看结果中的 `next_actions`。如果敏感参数已隐去，请在原命令上加 `--yes` 再执行。

预览选项取决于命令。[`pig pg init --force`](/zh/pg/#pg-init) 覆盖已有数据目录前要求确认，但没有 `--plan` 选项。
[`pig sty grafana clean`](/zh/sty/#sty-grafana) 用 `--dry-run` 预览将要删除的仪表盘。

Pigsty 各阶段的确认方式取决于操作的影响范围。`--plan` 和 `--yes` 不能同时使用。

| 操作 | 预览 | 非交互执行 |
|:---|:---|:---|
| [`sty setup`](/zh/sty/#sty-setup) | `--plan` | `--yes` 确认准备项目和控制端 |
| [`sty conf`](/zh/sty/#sty-conf) | 用 `-O` 写入另一个文件，再运行 `inv diff` | 替换已存在的文件须用 `--force` |
| [`sty deploy`](/zh/sty/#sty-deploy) | `--plan` | 去掉 `--plan` 即执行，无需 `--yes` |
| [`do` 的四个删除命令](/zh/do/#removal-confirmation) | `--plan` | `--yes` 确认删除 |

## 脚本与 Agent {#automation}

### 结构化输出 {#structured-output}

PIG 将单个 JSON 或 YAML 值写到 stdout，诊断信息写到 stderr。有些命令会在 `data` 中返回捕获的底层工具输出。下面从扩展查询结果中提取四个字段。

```bash
pig ext info vector -o json | jq '{api, success, code, extension: .data.name}'
```

```json
{"api": 1, "success": true, "code": 0, "extension": "vector"}
```

普通结果包含 `success`、`code` 和 `message`，`data` 的内容因命令而异。失败时可能带有 `detail`，有后续操作时可能带有 `next_actions`。`pig pitr -d --plan -o json` 成功时直接返回计划，`command` 和 `actions` 位于顶层。

结构化模式同时是非交互模式：PIG 不提任何问题，调用 `sudo -n`，需要密码时直接失败而不是等待
输入。文本模式下设置 `PIG_NON_INTERACTIVE=1` 可以得到同样的 sudo 行为。

在脚本里使用以下命令时，请按命令选择输出格式。

- `pig pt` 转发的命令使用 patronictl 自身的输出选项，例如 `pig pt list --format json`。指定 PIG 的结构化模式会报错。
- `pig inventory show` 只在文本模式下打印原始 YAML，其中可能含有密码。请求结构化输出时，PIG 会在读取文件前报错。
- `pg`、`pb`、`pt` 的 `log` 和 `log show` 支持文本快照以及 `-o json` 的 JSON Lines，每条日志一行。`-o json-pretty` 或 `-o yaml` 以 2 退出。持续跟踪（`log tail`、`log -f`）只支持文本。
- [`pig pb info --raw`](/zh/pb/#pb-info) 直接输出 pgBackRest 的原生文本或 JSON。

### 退出码 {#exit-status}

单独运行 `pig ext` 这类命令组会显示帮助并以 0 退出。子命令拼错（如 `pig ext typo`）、
同时使用互斥选项，或指定的日志行数小于 1，都会以 2 退出。

| 退出码 | 含义 | 通常的处理 |
|:---|:---|:---|
| `0` | 成功 | |
| `1` | 操作失败 | 查看 `detail` 和相应工具的日志 |
| `2` | 参数错误 | 修正命令，原样重试没有意义 |
| `3` | 权限不足 | 用 root、sudo 或正确的用户执行 |
| `4` | 缺少依赖 | 安装所需的工具或软件包 |
| `5` | 网络错误 | 检查网络或改用镜像 |
| `6` | 资源不存在 | 检查名称、路径或备份标签 |
| `7` | 需要确认 | 核对范围，按[该命令的确认方式](#plan-and-confirm)重跑 |
| `8` | 配置错误 | 修正配置文件 |
| `9` | 状态不对 | 例如要求实例停止时它还在运行 |
{.full-width}

部署脚本应分别判断每一步的结果。`sty setup` 成功后还要检查 `data.local_ready`。
[`sty check`](/zh/sty/#sty-check) 遇到草稿返回 `8`。[`sty status`](/zh/sty/#sty-status)（别名 `sty verify`）允许清单沿用样例地址和样例凭据，
但清单没有主机或主机键无法解析时仍返回 `8`。
`sty status` 有失败项返回 `1`。没有失败项但仍有未知项，或没有适用的检查时，返回 `9`。
`sty deploy` 收到零主机的完整汇总时返回 `1`。部署后的服务检查单独写入 `data.services`，不改变部署退出码。

成功时 `code` 为 `0`。PIG 错误码有六位（`MMCCNN`），中间两位标识错误类别。
例如，`100101` 属于参数错误（`01`），对应进程退出码 `2`。`-o xml` 等不支持的输出格式会在生成结构化结果前以 1 退出。转发给 patronictl 的命令使用其原生退出码。

PIG 自身的配置初始化失败时，机器结果返回 `990701`，进程以 8 退出。[模块命令](/zh/ops/) 也遵循这条规则。
文本模式下，[实例控制](/zh/pg/#service-control-commands) 和 [物理备份](/zh/pb/#pb-backup) 在调用原生工具后传回子进程的退出码。
结构化输出可能还要核实操作结果。`pb backup` 返回 `140802` 时，先检查 `data.backup_completed` 再决定是否重试。

### 发现命令 {#discover-commands}

`pig -o json --help` 输出 PIG 的可见命令树，`pig COMMAND -o json --help` 输出单个命令，包括选项、
示例，以及描述其副作用的 schema：

```bash
pig pitr -o json --help | jq '.schema | {name, type, risk, confirm, os_user, idempotent}'
```

```json
{"name": "pig pitr", "type": "action", "risk": "critical", "confirm": "required", "os_user": "root", "idempotent": false}
```

在 JSON 和 YAML 帮助中，`args[].variadic` 表示该参数可重复。`after_dash: true` 表示原生选项必须放在 `--` 后，例如 `pig pb restore -d -- --delta`。`required_unless` 给出可替代位置参数的选项，例如 `pig pg fork --list` 省略副本名。

| 字段 | 取值 |
|:---|:---|
| `type` | `query` 只读；`action` 会改变状态 |
| `risk` | `safe`、`low`、`medium`、`high` 或 `critical`（可能丢数据） |
| `confirm` | `none`、`recommended` 或 `required`，确认执行所用的选项见各命令说明 |
| `os_user` | `current`、`root` 或 `dbsu` |
| `idempotent` | 重复执行对状态的影响是否与执行一次相同 |
{.full-width}

先根据 schema 选择命令，再从该命令的选项中查看可用的预览方式。

## pig install {#pig-install}

用系统包管理器安装软件包，并顺带翻译 PostgreSQL 别名。`pig install` 接受与
[`pig ext add`](/zh/ext/#ext-add) 相同的扩展名和包组别名，其他名字原样交给 `dnf` 或
`apt-get`，因此一条命令里可以混装 PostgreSQL 和普通软件包：

```bash
pig install -v 18 pg18 vector nginx  # PostgreSQL 18、对应 PG 18 的 pgvector，以及 nginx
pig install pg_duckdb -v 17      # 按 PostgreSQL 17 翻译包名
pig install pg18 --plan          # 只打印翻译后的包名，不安装
pig install mimus mimus-extra    # Mimus 19 内核、contrib 和全部 17 个 Mimus 扩展包
pig install vector=VERSION -y    # 安装仓库中的指定版本，不询问
pig install postgresql18 -n      # -n：不翻译，按原名安装
```

| 选项 | 说明 |
|:---|:---|
| `-v, --version` | 翻译包名所用的 PostgreSQL 大版本，默认为探测到的安装 |
| `-p, --path` | 按 `pg_config` 路径选择 PostgreSQL 安装 |
| `-n, --no-translation` | 跳过别名与 `$v` 翻译并保留各参数边界（仍会裁剪首尾空白并解析 `=VERSION`） |
| `--plan` | 打印包管理器命令，不执行也不写入 `~/.pig/config.yml` |
| `-y, --yes` | 自动回答包管理器的确认 |
{.full-width}

`node`、`infra` 等 Pigsty 模块别名会展开为 Pigsty 在这类节点上安装的软件包列表。

当前平台没有受支持的包管理器时，安装计划会以非零状态退出。

保存安装计划时，`command` 字段会保留你指定的 `-v`、`-p`、`-n` 和 `-y`。安装动作列出这次请求传给系统包管理器的参数。
执行和 `--plan` 都会校验请求中的包名和展开后传给包管理器的参数。包名不能以 `-` 开头。Debian 上，包名末尾的 `-` 表示卸载，因此会被拒绝。版本前缀可以以 `-` 结尾，例如 `bash=5.2.15-` 会作为单个参数 `bash=5.2.15-*` 传给 APT。使用 `-n` 时，每个参数保留原有边界，`$v` 按字面保留。

若 PIG 识别了目标，却无法为所选系统和大版本解析出包名，整批请求以退出码 6 结束。例如，在 EL 8 或 Debian 11 上运行 `pig install -v 19 pg19-server htop`，预览与执行都会在调用包管理器前报出不可用的目标。解析成功时，`--plan` 展示 APT 或 DNF 将要请求的包名。用 `pig ext avail NAME` 可查看目录快照中的可用性，实际可安装的包取决于本机启用的仓库。

## pig context {#pig-context}

一次输出本机全貌：操作系统与内核，PostgreSQL 实例的版本、端口与角色，Patroni 集群，
pgBackRest 备份，以及已安装的扩展。不存在的模块自动跳过。接手一台陌生节点时，无论是你还是
Agent，第一条命令都可以是它。

```bash
pig context                      # 文本摘要
pig context -o json              # 一个 JSON 对象，交给 Agent
pig context -m postgres,patroni  # 只看这些模块（默认包含 host）
pig context -m postgres,!host    # 用 ! 排除模块
```

模块：`host`、`postgres`、`patroni`、`pgbackrest`、`extensions`。

需要检查 PostgreSQL 安装时，选择 `postgres` 或 `extensions`。若只想了解操作系统和内核，`pig context -m host` 会跳过 PostgreSQL 安装探测。

## pig license {#license}

管理 Pigsty 商业许可证。`status` 和 `verify` 检查已安装或指定的许可证；`add` 把许可证写入
Pigsty 配置。`issue` 用签发方的签名密钥签发新许可证，无论哪种输出格式，输出内容都是许可证
令牌本身，请按凭据妥善保存。

```bash
pig license status
pig license verify ./license.jwt
```

## 辅助命令 {#helper-commands}

```bash
pig status            # 操作系统、架构、已装的 PostgreSQL、到 Pigsty 下载镜像的连通性
pig version           # pig 版本与构建信息
pig update            # 下载、校验并安装最新的 PIG 软件包
pig update -v {{< param version >}}  # 安装指定版本
pig update -m         # 从 pigsty.cc 镜像下载
```

`pig update` 适用于以 RPM 或 DEB 安装 pig 的 Linux 主机。用压缩包安装或在 macOS 上，请按
[安装](/zh/install/#update)一节替换可执行文件。

## 配置文件 {#configuration-files}

PIG 的状态保存在 `~/.pig/`：

| 文件 | 内容 |
|:---|:---|
| `config.yml` | 可选默认值，如 `inventory`、`home`；环境变量 `PIGSTY_INVENTORY`、`PIGSTY_HOME` 优先 |
| `extension.csv` | 可定制的扩展目录。升级时会[识别 v1.11.0 的默认缓存](/zh/ext/#ext-reload) |
| `repo.yml` | `pig repo reload` 下载的仓库目录，取代内置副本 |
{.full-width}

`PIGSTY_CONFIG` 指定额外的配置文件，文件名必须以 `.yml` 结尾，其中的同名配置项会覆盖 `~/.pig/config.yml` 中的值。`pig license add` 写入当前用户的 `~/.pig/config.yml`。需要配置的命令若无法加载配置文件，以退出码 8 结束。

## 速查 {#cheat-sheet}

每组命令里最常用的几条，细节见各自页面。

### pig repo {#pig-repo}

```bash
pig repo add pgsql -u            # 添加 PGDG 与 Pigsty 的 PostgreSQL 仓库并刷新缓存
pig repo set                     # 备份并替换全部仓库为 node+infra+pgsql
pig repo list                    # 本系统可用的仓库模块
```

### pig ext {#pig-ext}

```bash
pig ext list duck                # 检索扩展目录
pig ext info pg_duckdb           # 启用要求：预加载、依赖
pig ext avail pg_duckdb          # 哪些系统 / 架构 / PG 版本组合有包
pig ext add pg_duckdb -v 18      # 安装 PostgreSQL 18 对应的包
pig ext status                   # 当前 PostgreSQL 已安装的扩展
```

### pig build {#pig-build}

```bash
pig build tool                   # 安装编译工具与 PostgreSQL 开发包
pig build spec                   # 获取构建配方
pig build pkg citus --pg 18      # 下载源码、安装依赖、构建软件包
```

### pig pg {#pig-pg}

```bash
pig pg status                    # /pg/data 实例的状态
pig pg psql mydb                 # 以数据库超级用户连接
pig pg restart                   # 用 pg_ctl 重启
pig pg fork dev --start          # 复制一份实例用于测试，并在空闲端口上启动
```

### pig pt {#pig-pt}

```bash
pig pt list pg-meta              # 集群成员（原生 patronictl）
pig pt switchover pg-meta        # 计划内主从切换（原生 patronictl）
pig pt set max_connections=200   # 通过 Patroni 修改参数
```

### pig pb {#pig-pb}

```bash
pig pb info                      # 备份集与 WAL 归档范围
pig pb backup full               # 全量备份
pig pb expire --plan             # 预览按保留策略的清理
```

### pig pitr {#pig-pitr}

```bash
pig pitr -s pg-meta -r 1 -t "2026-11-27 09:30:00+08" --plan -- --delta
pig pitr -s pg-meta -r 1 -t "2026-11-27 09:30:00+08" -- --delta
```

### pig pe {#pig-pe}

```bash
pig pe get                       # 本机 exporter 的 pg_* 指标
pig pe reload                    # 重载 exporter 配置
```

### pig sty {#pig-sty}

```bash
pig sty template meta            # 查看单节点模板的地址数量和 PG 版本
pig sty setup                    # 默认准备单节点项目
pig inv desc                     # 核对部署目标
pig sty check                    # 检查清单和本地部署条件
pig sty deploy --plan            # 查看剧本与范围
pig sty deploy                   # 立即执行
pig sty status                   # 从控制端复查服务
```

### pig inventory {#pig-inventory}

```bash
pig inventory info               # 查看清单来源和路径
pig inv d PGSQL                  # 查看 PostgreSQL 模块下的集群
pig inv de pg-meta               # 查看 pg-meta 集群的成员和参数
pig inventory list               # 查看 YAML 路径和值类型
pig inventory edit pg-meta       # 在 $EDITOR 中只编辑一个集群，其余保持原样
pig inventory validate           # 部署前检查整个文件
pig inv df candidate.yml         # 对比当前清单和候选文件
```

### pig do {#pig-do}

```bash
pig do pgsql-add pg-test               # 创建配置清单中声明的集群
pig do pgsql-db pg-meta app            # 创建或更新声明的数据库
pig do pgsql-user pg-meta dbuser_app   # 创建或更新声明的用户
pig do pgsql-rm pg-test --plan         # 只预览删除范围
```

## 设计记录 {#design-records}

- [从面向人类到 Agent-Native](/zh/design/agent-native-cli/)：结果、计划和上下文快照为什么是现在这样。
- [PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)：危险操作的确认与计划规则。
- [为什么 PIG 保持扁平的 Cobra 命令层](/zh/design/flat-cobra-command-layer/)
