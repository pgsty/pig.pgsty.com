---
title: "pig"
description: "根命令与全局选项、权限、输出、退出状态和辅助命令"
weight: 100
icon: "fas fa-terminal"
categories: ["参考"]
tags: ["cli"]
---

安装 PostgreSQL 软件包用 `pig install`，管理本机实例用 `pig pg`。检查或还原备份用 `pig pb`，恢复时需要协调服务用 `pig pitr`。准备和部署 Pigsty 用 `pig sty`。

## 命令总览 {#commands}

| 命令与别名 | 用途 |
|:---|:---|
| [`pig repo`](/zh/repo/) (`r`) | 配置软件仓库、刷新索引 |
| [`pig ext`](/zh/ext/) (`e`, `ex`, `pgext`, `extension`) | 查询扩展并安装对应的软件包 |
| [`pig install`](#pig-install) (`i`, `ins`) | 按别名或原生包名安装软件包 |
| [`pig build`](/zh/build/) (`b`) | 准备构建主机，从源码构建扩展包 |
| [`pig postgres`](/zh/pg/) (`pg`) | 初始化、启停、检查或连接本机实例 |
| [`pig pgbackrest`](/zh/pb/) (`pb`) | 备份，或将文件恢复到已停机的目标目录 |
| [`pig pitr`](/zh/pitr/) | 协调停服、恢复与启动 |
| [`pig pg_exporter`](/zh/pe/) (`pe`, `pgexp`, `pgexporter`) | 查询指标或重新加载配置 |
| [`pig patroni`](/zh/pt/) (`pt`) | 查看与管理 Patroni 集群 |
| [`pig sty`](/zh/sty/) (`s`, `pigsty`) | 获取 Pigsty，准备控制节点并部署 |
| [`pig do`](/zh/do/) (`d`) | 按配置清单运行 Pigsty 剧本 |
| [`pig inventory`](/zh/inventory/) (`inv`) | 查看、编辑和校验 Pigsty 配置清单 |
| [`pig context`](#pig-context) (`ctx`) | 收集主机、实例、集群、扩展及备份信息 |
| [`pig status`](#helper-commands) (`st`, `info`) | 查看主机和已装 PostgreSQL |
| [`pig version`](#helper-commands) (`v`) | 显示 PIG 版本与构建信息 |
| [`pig update`](#helper-commands) (`upd`, `u`) | 下载并安装 PIG 发行包 |
| [`pig help`](#discover-commands), [`pig completion`](#completion) | 查阅帮助或生成 shell 补全脚本 |
{.full-width}

## 查找命令 {#discover-commands}

```bash
pig --help  # 列出本版公开命令
pig help repo add  # 查看仓库选择与索引刷新选项
```

```bash
pig pitr -o json --help | jq -r '.schema.risk'  # 输出 critical
```

`pig -o json --help` 返回命令树。具体命令的帮助含选项、示例和操作属性。自动调用前请先核对该命令的执行条件。

## 全局选项 {#global-options}

| 选项 | 作用 |
|:---|:---|
| `-o, --output FORMAT` | 默认 `text`，也可选 `json`、`json-pretty` 或 `yaml`。详见[结构化输出](#structured-output)。 |
| `-H, --home PATH` | 指定 Pigsty 安装目录 |
| `-i, --inventory PATH` | 指定 Pigsty 配置清单 |
| `--log-level LEVEL` | `debug`、`info`（默认）、`warn`、`error`、`fatal` 或 `panic` |
| `--log-path PATH` | 日志写入指定文件，默认输出到标准错误。 |
| `--debug` | 开启调试日志 |
| `-h, --help` | 显示所选命令的帮助 |
{.full-width}

## 以数据库属主身份运行 {#run-as-dbsu}

PostgreSQL 工具应由数据目录的操作系统属主执行。`pig pg` 与 `pig pb` 先取 `--dbsu NAME`，其次取 `PIG_DBSU`，默认为 `postgres`。已是该用户时直接执行。root 通过 `su` 切换，其他用户通过 `sudo -H -u` 切换，需要相应的 sudo 权限。请使用属主可访问的绝对路径。

变更系统服务、安装系统软件包需要 root 或相应的 sudo 权限。查看主机环境或查询扩展目录可用普通账号。

## 预览和确认操作 {#plan-and-confirm}

```bash
pig pitr -d --plan  # 预览恢复到可用 WAL 末尾的步骤
pig pb restore -d --plan  # 预览向已停机的目标目录恢复文件
```

恢复需要配置 stanza，并备有可用的备份与 WAL。`pig pb restore` 写入恢复文件，目标实例保持停机。`pig pitr` 还负责协调服务，默认启动恢复后的实例。请在预览中核对目标目录、恢复目标与启动步骤。

> [!WARNING]
> 恢复可能覆盖目标数据目录。确认提示只接受 `y` 或 `yes`。直接回车或关闭标准输入会取消操作。这两个恢复命令在结构化模式下到达确认步骤时，缺少 `--yes` 就以 7 退出。核对恢复目标后再传 `--yes`。

## 脚本与退出状态 {#automation}

### 读取结构化输出 {#structured-output}

```bash
pig ext info vector -o json | jq -r '.data.name'  # 输出 vector
```

这条查询在标准输出写入一个 JSON 对象。`success` 表示成功与否，`code` 是结果码，`message` 给出说明，`data` 包含扩展记录。失败时可能有 `detail`，执行操作的结果还可能在 `next_actions` 中给出后续命令。

结果还包含 `api: 1`。诊断信息写入标准错误，包装命令的 `data` 中可能含截取的工具输出。读取时以该操作的输出格式为准。

[`pig inventory show`](/zh/inventory/) 可输出配置清单的原始 YAML，其中可能含凭据。转发给 [patronictl](/zh/pt/) 的命令使用原生输出选项。本地日志快照用 `-o json` 输出 JSON Lines，实时跟踪日志使用文本。

无人值守执行前先配置所需的 sudo 权限。设置 `PIG_NON_INTERACTIVE=1` 可让数据库用户切换使用非交互 sudo。

### 退出状态 {#exit-status}

```bash
pig ext info __entry_no_such_ext__ -o json  # 扩展不存在，结果码为 100501
echo $?  # 输出 6
```

| PIG 结果退出码 | 含义 |
|:---|:---|
| 0 | 成功 |
| 1 | 操作或内部错误 |
| 2 | 参数错误 |
| 3 | 权限不足 |
| 4 | 依赖缺失 |
| 5 | 网络错误 |
| 6 | 资源不存在 |
| 7 | 需要显式确认 |
| 8 | 配置错误 |
| 9 | 资源状态不符 |
{.full-width}

JSON 内的 `code` 与 shell 的 `$?` 含义不同。Cobra 遇到未知命令可直接以 1 退出，尚未生成结果对象。

## pig install {#pig-install}

在 `pig install`（别名 `i`、`ins`）后列出一个或多个包名。PIG 会展开 PostgreSQL 包组和扩展名，普通软件包名则交给系统包管理器。

```bash
pig install -v 18 pg18 vector --plan  # 预览包管理器操作
sudo pig install -v 18 pg18 vector  # 安装 PostgreSQL 包组与 pgvector
sudo pig install -n postgresql-18-pgvector  # Debian / Ubuntu 原生包名
```

预览的操作步骤列出翻译后的安装命令，命令摘要会省略 PostgreSQL 主版本和 pg_config 路径。正式执行时请沿用原命令中选定的版本或路径。

`-v 18` 指定 PostgreSQL 主版本。在 Debian 上也可用 `-p /usr/lib/postgresql/18/bin/pg_config` 选中一套具体安装。两项均省略时，PIG 先探测当前 PostgreSQL，再以 18 作为后备版本。

`-n` 按原生包名安装。`-y` 自动确认包管理器的安装操作。要指定软件包版本，使用 `name=VERSION`，版本必须在仓库中可用。装包后如何在数据库中启用扩展，见[快速上手](/zh/start/)。

## pig context {#pig-context}

排查陌生节点时，可用一条命令采集环境快照。`-m, --module` 可选 `host`、`postgres`、`patroni`、`pgbackrest` 和 `extensions`。默认包含主机信息，模块名前加 `!` 表示排除。

```bash
pig context -m host -o json | jq -r '.data.host.os'  # 输出本机操作系统
pig context -m 'postgres,!host'  # 仅查询 PostgreSQL，省略主机段
pig context -m invalid -o json  # 模块名无效，退出码为 2
```

## 查看主机和 PIG 程序信息 {#helper-commands}

```bash
pig status  # 查看操作系统、已装 PostgreSQL 及网络探测结果
pig version  # pig version 1.10.4 linux/arm64
```

一台主机上安装了多套 PostgreSQL 时，先在 `pig status` 中找到当前选中的安装，再决定扩展的目标主版本。

```bash
sudo pig update -v 1.10.4  # 在 Linux 主机上安装指定的 PIG 版本
```

`pig update`（别名 `u`、`upd`）省略 `-v` 时下载最新版安装包。`--region china` 选择国内镜像，也可简写为 `-m`。使用 tar 包安装时，请按[发行压缩包](/zh/install/#download-release-artifacts)的步骤替换文件。

### Shell 补全 {#completion}

```bash
pig help repo  # 查看仓库子命令
pig completion bash > pig-completion.bash  # 生成 Bash 补全定义
source ./pig-completion.bash  # 在当前 Bash 中加载补全
```

`pig completion --help` 列出 Bash、Zsh、Fish 和 PowerShell 的生成命令。选择与目标 shell 对应的格式。

## Pigsty 许可证 {#license}

`pig license` 是已注册的隐藏命令，可用 `pig license --help` 查看子命令。别名为 `lic`、`l`。

```bash
pig license status  # 检查已配置的许可证
pig license verify ./license.jwt  # 读取并验证指定的令牌文件
pig license add ./license.jwt  # 验证后将许可证存入 PIG 配置
pig license list  # 查看许可证类型与本地签发记录
```

`verify` 与 `add` 也接受令牌字符串。传文件可避免令牌留在 shell 历史中。新配置执行 `status` 提示 `No active license configured`，格式错误的令牌无法通过验证。`list` 从 `~/.pigsty_license.csv` 读取签发记录，新主机上可能只输出空行。

```bash
pig license issue tenant -k ./issuer.pem -m 12 -n 3  # 仅供签发方使用，有效期 12 个月，最多 3 个节点
```

`issue NAME` 需要签发方的签名私钥。`-b` 设置签发者（默认 `pigsty`），`-s` 设置起始日期（YYYY-MM-DD，默认当天），`-t` 设置许可证类型（默认 `pro`）。文本输出包含签发的令牌及解码字段。请按凭据保管输出和签发历史。

使用 `-o json` 时，许可证命令返回 PIG 结果对象。`issue` 成功后，`data` 中包含截获的签发详情。完整结果应按凭据保管。

## 配置文件 {#configuration-files}

PIG 的用户设置在 `~/.pig/config.yml` 中。Pigsty 配置清单是另一份 YAML 文件。用 `-i PATH` 指定部署所用的配置清单。

可通过 `PIGSTY_HOME` 和 `PIGSTY_INVENTORY` 指定默认目录与配置清单。现有配置不可读或格式错误时，命令可能在启动阶段退出。

`pig ext reload` 写入 `~/.pig/extension.csv`，`pig repo reload` 写入 `~/.pig/repo.yml`。查询时优先使用下载的副本。若要查看发行时随包附带的目录，请使用干净的用户目录。

## 常用操作 {#cheat-sheet}

### 配置软件仓库 {#pig-repo}

```bash
pig repo list  # 查看适用于本机的软件源
sudo pig repo add pgsql -u  # 写入软件源并刷新索引
```

### 查找与查看扩展 {#pig-ext}

```bash
pig ext list duckdb  # 搜索目录中的相关条目
pig ext info vector  # 查看 pgvector 元数据及包名
pig ext status -v 18  # 查看该 PostgreSQL 主版本的扩展文件
```

### 构建扩展软件包 {#pig-build}

```bash
pig build spec  # 获取打包配方
pig build pkg citus --pg 18  # 在准备好的构建机上为该主版本构建包
```

请使用可访问源码与软件源的专用构建机。准备依赖的步骤见[构建流程](/zh/build/)。

### 准备与部署 Pigsty {#pig-sty}

```bash
pig sty init -v 4.5.0  # 为控制节点获取 Pigsty 4.5.0
pig sty boot  # 准备控制节点依赖
pig sty conf  # 生成部署配置清单
pig sty deploy  # 核对清单后执行部署剧本
```

### 检查与校验配置清单 {#pig-inventory}

```bash
pig inventory list  # 列出拓扑与值类型
pig inventory validate  # 在部署前校验清单
```

可用 `-i PATH` 指定文件。要在编辑器中修改单个集群，见[编辑配置清单](/zh/inventory/)。

### 管理本机实例 {#pig-pg}

```bash
pig pg status -D /pg/data  # 检查这个数据目录对应的实例
pig pg psql postgres -c 'SELECT current_database()'  # 连接本机默认实例并查询数据库名
```

操作实例时请明确指定目标数据目录。使用私有套接字运行第二个实例见[快速上手](/zh/start/#start-a-test-instance)。

### 查看和还原 pgBackRest 备份 {#pig-pb}

```bash
pig pb info  # 查看配置的 stanza、备份与 WAL 归档范围
pig pb backup full  # 在已配置的仓库中创建全量备份
```

要将文件恢复到已停机的目标数据目录，使用 [`pig pb restore`](/zh/pb/)。恢复后由操作者启动 PostgreSQL。

### 执行时间点恢复 {#pig-pitr}

```bash
pig pitr --name before_change --plan  # 预览恢复到指定还原点的步骤
```

顶层 [`pig pitr`](/zh/pitr/) 协调本机服务、还原备份，默认会启动 PostgreSQL。需要先检查恢复结果时用 `--no-restart` 保持停机。将控制权交还 Patroni 前，请核对恢复数据与恢复状态。

### 读取 pg_exporter 指标 {#pig-pe}

```bash
pig pe list  # 列出本机 exporter 提供的指标类型
pig pe get  # 读取 PostgreSQL 指标
```

exporter 需要可访问，默认地址为 `127.0.0.1:9630`。详见 [pg_exporter](/zh/pe/)。

### 检查 Patroni 集群 {#pig-pt}

```bash
pig pt list pg-meta --format json  # 输出 patronictl 原生的成员数组
pig pt status -o json  # 输出 PIG 本地辅助命令的集群摘要
```

`set`、`status`、`service`、`start`、`stop`、`log` 是本地辅助命令。其他动词转给 patronictl，由它处理参数、交互、输出和退出状态。`pig -o json pt list pg-meta` 会在转发前被拒绝。原生选项应放在被转发的动词后。详见 [Patroni](/zh/pt/)。

### 运行 Pigsty 剧本 {#pig-do}

```bash
pig do pgsql-add pg-meta  # 部署配置清单中的 pg-meta 集群
```

请在已配置的 Pigsty 控制节点上执行，确保能通过 SSH 连接清单中的主机。PIG 将集群名作为主机筛选条件，调用 PostgreSQL 部署剧本。详见[剧本命令](/zh/do/)。

## 设计记录 {#design-records}

[共享设计记录](https://pig.pgsty.com/zh/design/)说明命令设计及其演进。本版可用的参数与操作结果请以本页链接的命令参考为准。

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/cmd.zh.md)
