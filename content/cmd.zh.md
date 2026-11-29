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
| 辅助 | [`pig status`](#helper-commands) | 查看操作系统、已装的 PostgreSQL 和仓库连通性 |
| | [`pig context`](#pig-context) | 一次输出本机全貌，用于排障或交给 Agent |
| | [`pig update`](#helper-commands)、[`pig version`](#helper-commands) | 升级 pig；查看版本 |
{.full-width .wide .expand}

## 全局选项 {#global-options}

| 选项 | 用途 |
|:---|:---|
| `-o, --output FORMAT` | `text`（默认）、`json`、`yaml` 或 `json-pretty`，见[脚本与 Agent](#automation) |
| `-H, --home PATH` | Pigsty 安装目录，`sty`、`inventory`、`do` 会用到 |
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

可能丢数据或中断服务的命令，比如 `pig pitr`、`pig pb restore`、`pig pg init --force`、
`pig pg promote`，都遵循同一套用法：

```bash
pig pitr -t "2026-11-27 09:30:00+08" --plan   # 只看计划，不改动
pig pitr -t "2026-11-27 09:30:00+08"          # 说明操作后询问 y/N
pig pitr -t "2026-11-27 09:30:00+08" --yes    # 不询问（脚本用）
```

- `--plan` 检查前置条件，列出动作、受影响的资源和风险，但不执行。计划描述的就是实际会执行的命令。
- 在终端里，PIG 打印警告并等待输入 `y` 或 `yes`。输入其他内容，或者 stdin 已关闭（比如在 cron
  中运行），操作都会取消。
- 使用 `-o json` 或 `-o yaml` 时从不询问。没有 `--yes` 的命令会在改动任何东西之前停下，以退出码
  `7` 返回，结果中的 `next_actions` 给出加上 `--yes` 后应重跑的完整命令。

各命令页会标出哪些子命令需要确认。

## 脚本与 Agent {#automation}

### 结构化输出 {#structured-output}

使用 `-o json` 或 `-o yaml` 时，命令在 stdout 上只输出一个结果对象。进度、警告和被调用工具的
输出都走 stderr，所以 stdout 可以直接交给 `jq`：

```bash
pig ext info vector -o json | jq '.data'
```

```json
{
  "api": 1,
  "success": true,
  "code": 0,
  "message": "...",
  "data": {},
  "next_actions": [{"command": "...", "reason": "...", "required": false}]
}
```

`data` 的内容因命令而异；`detail` 说明失败原因；`next_actions` 给出后续命令，例如恢复之后的
验证步骤。

结构化模式同时是非交互模式：PIG 不提任何问题，调用 `sudo -n`，需要密码时直接失败而不是等待
输入。文本模式下设置 `PIG_NON_INTERACTIVE=1` 可以得到同样的 sudo 行为。

以下命令保留原生输出，因为输出内容不归 PIG 所有：

- `pig pt` 转发给 patronictl 的原生命令（用它们自己的 `--format json`）；
- `pig inventory show`，原样打印配置清单 YAML，包括其中的密码；
- 持续跟踪日志（`log tail`、`log -f`）。日志快照（如 `pig pg log -o json`）输出 JSON Lines。

### 退出码 {#exit-status}

| 退出码 | 含义 | 通常的处理 |
|:---|:---|:---|
| `0` | 成功 | |
| `1` | 操作失败 | 查看 `detail` 和相应工具的日志 |
| `2` | 参数错误 | 修正命令，原样重试没有意义 |
| `3` | 权限不足 | 用 root、sudo 或正确的用户执行 |
| `4` | 缺少依赖 | 安装所需的工具或软件包 |
| `5` | 网络错误 | 检查网络或改用镜像 |
| `6` | 资源不存在 | 检查名称、路径或备份标签 |
| `7` | 需要确认 | 查看计划后加 `--yes` 重跑 |
| `8` | 配置错误 | 修正配置文件 |
| `9` | 状态不对 | 例如要求实例停止时它还在运行 |
{.full-width}

结果中的 `code` 是六位状态码，中间两位就是上表对应的类别。

### 发现命令 {#discover-commands}

`pig -o json --help` 输出完整的命令树，`pig COMMAND -o json --help` 输出单个命令，包括选项、
示例，以及描述其副作用的 schema：

```bash
pig pitr -o json --help | jq '.schema'
```

```json
{"name": "pig pitr", "type": "action", "risk": "critical", "confirm": "required", "os_user": "root", "idempotent": false}
```

| 字段 | 取值 |
|:---|:---|
| `type` | `query` 只读；`action` 会改变状态 |
| `risk` | `safe`、`low`、`medium`、`high` 或 `critical`（可能丢数据） |
| `confirm` | `none`、`recommended` 或 `required`（结构化模式下需要 `--yes`） |
| `os_user` | `current`、`root` 或 `dbsu` |
| `idempotent` | 重复执行是否安全 |
{.full-width}

Agent 可以先读一遍命令树：`query` 类命令放心用，对支持 `--plan` 且 `confirm` 不是 `none` 的命令先跑 `--plan`。

## pig install {#pig-install}

用系统包管理器安装软件包，并顺带翻译 PostgreSQL 别名。`pig install` 接受与
[`pig ext add`](/zh/ext/#ext-add) 相同的扩展名和包组别名，其他名字原样交给 `dnf` 或
`apt-get`，因此一条命令里可以混装 PostgreSQL 和普通软件包：

```bash
pig install pg18 vector nginx    # PostgreSQL 18、对应 PG 18 的 pgvector，以及 nginx
pig install pg_duckdb -v 17      # 按 PostgreSQL 17 翻译包名
pig install pg18 --plan          # 只打印翻译后的包名，不安装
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

保存安装计划时，`command` 字段会保留你指定的 `-v`、`-p`、`-n` 和 `-y`。安装动作列出这次请求传给系统包管理器的参数。
执行和 `--plan` 都会校验请求中的包名和展开后传给包管理器的参数。包名不能以 `-` 开头。Debian 上，包名末尾的 `-` 表示卸载，因此会被拒绝。版本前缀可以以 `-` 结尾，例如 `bash=5.2.15-` 会作为单个参数 `bash=5.2.15-*` 传给 APT。使用 `-n` 时，每个参数保留原有边界，`$v` 按字面保留。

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
pig status            # 操作系统、架构、已装的 PostgreSQL、仓库连通性
pig version           # pig 版本与构建信息
pig update            # 通过系统包管理器升级 pig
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
| `extension.csv` | `pig ext reload` 下载的扩展目录，取代内置副本 |
| `repo.yml` | `pig repo reload` 下载的仓库目录，取代内置副本 |
{.full-width}

`config.yml` 有语法错误时，所有读取配置的命令都会失败。修正或删除该文件即可。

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
pig pitr -t "2026-11-27 09:30:00+08" --plan   # 预览时间点恢复
pig pitr -d                                   # 恢复到最新可用的 WAL
```

### pig pe {#pig-pe}

```bash
pig pe get                       # 本机 exporter 的 pg_* 指标
pig pe reload                    # 重载 exporter 配置
```

### pig sty {#pig-sty}

```bash
pig sty init                     # 下载 Pigsty 到 ~/pigsty
pig sty boot                     # 安装 Ansible，准备控制节点
pig sty conf -g                  # 生成带随机密码的 pigsty.yml
pig sty deploy                   # 执行部署剧本
```

### pig inventory {#pig-inventory}

```bash
pig inventory list               # 拓扑与值类型，不显示密码
pig inventory edit pg-meta       # 在 $EDITOR 中只编辑一个集群，其余保持原样
pig inventory validate           # 部署前检查整个文件
```

### pig do {#pig-do}

```bash
pig do pgsql-add pg-test               # 创建配置清单中声明的集群
pig do pgsql-db pg-meta app            # 创建或更新声明的数据库
pig do pgsql-user pg-meta dbuser_app   # 创建或更新声明的用户
```

## 设计记录 {#design-records}

- [从面向人类到 Agent-Native](/zh/design/agent-native-cli/)：结果、计划和上下文快照为什么是现在这样。
- [PIG 运维 CLI 安全契约](/zh/design/ops-cli-safety/)：危险操作的确认与计划规则。
- [为什么 PIG 保持扁平的 Cobra 命令层](/zh/design/flat-cobra-command-layer/)
