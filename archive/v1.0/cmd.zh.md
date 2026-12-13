---
title: "pig"
description: "根命令与全局选项、权限、输出、退出状态和辅助命令"
weight: 100
icon: "fas fa-terminal"
categories: ["参考"]
tags: ["cli"]
---

安装 PostgreSQL 软件包用 `pig install`，管理本机已有实例用 `pig pg`。查看、创建或还原备份用 `pig pb`。恢复过程中还要启停 PostgreSQL 时，用 `pig pitr`。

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

## 全局选项 {#global-options}

| 选项 | 作用 |
|:---|:---|
| `-H, --home PATH` | 指定 Pigsty 安装目录 |
| `-i, --inventory PATH` | 指定 Pigsty 配置清单 |
| `--log-level LEVEL` | `debug`、`info`（默认）、`warn`、`error`、`fatal` 或 `panic` |
| `--log-path PATH` | 日志写入指定文件，默认输出到标准错误。 |
| `--debug` | 开启调试日志 |
| `-h, --help` | 显示所选命令的帮助 |
{.full-width}

根帮助还列出 `-t, --toggle`。这是根命令的局部选项，未绑定实际操作。

## 以数据库属主身份运行 {#run-as-dbsu}

PostgreSQL 工具应由数据目录的操作系统属主执行。`pig pg` 与 `pig pb` 先取 `--dbsu NAME`，其次取 `PIG_DBSU`，默认为 `postgres`。已是该用户时直接执行。root 通过 `su` 切换，其他用户通过 `sudo -inu` 切换，需要相应的 sudo 权限。请使用属主可访问的绝对路径。

变更系统服务、安装系统软件包需要 root 或相应的 sudo 权限。查看主机环境或查询扩展目录可用普通账号。

## 脚本与退出状态 {#automation}

### 命令输出 {#structured-output}

配置了 stanza 后，用 `pig pb info --raw -o json` 获取 pgBackRest 原生 JSON。这里的 `-o` 是子命令选项。根级 `pig -o json --help` 会被拒绝。

### 退出状态 {#exit-status}

```bash
pig no-such-command  # 未知命令
echo $?  # 输出 1
```

不带包名调用 `pig install` 时，日志会报 `no package names provided`，退出码仍为 0。装包后请用 `dpkg-query` 或 `rpm -q` 确认结果，再执行依赖它的步骤。

## pig install {#pig-install}

在 `pig install`（别名 `i`、`ins`）后列出一个或多个包名。PIG 会展开 PostgreSQL 包组和扩展名，普通软件包名则交给系统包管理器。

```bash
sudo pig install -v 18 pg18 vector  # 安装 PostgreSQL 包组与 pgvector
sudo pig install -n postgresql-18-pgvector  # Debian / Ubuntu 原生包名
```

`-v 18` 指定 PostgreSQL 主版本。在 Debian 上也可用 `-p /usr/lib/postgresql/18/bin/pg_config` 选中一套具体安装。两项均省略时，PIG 先探测当前 PostgreSQL，再以 18 作为后备版本。

`-n` 按原生包名安装。`-y` 自动确认包管理器的安装操作。要指定软件包版本，使用 `name=VERSION`，版本必须在仓库中可用。装包后如何在数据库中启用扩展，见[快速上手](/zh/start/)。

## 查看主机和 PIG 程序信息 {#helper-commands}

```bash
pig status  # 查看操作系统、已装 PostgreSQL 及网络探测结果
pig version  # pig version 1.0.0 linux/arm64
```

一台主机上安装了多套 PostgreSQL 时，先在 `pig status` 中找到当前选中的安装，再决定扩展的目标主版本。

```bash
sudo pig update -v 1.0.0  # 在 Linux 主机上安装指定的 PIG 版本
```

`pig update`（别名 `u`、`upd`）省略 `-v` 时下载最新版安装包。`--region china` 选择国内镜像。使用 tar 包安装时，请按[发行压缩包](/zh/install/#download-release-artifacts)的步骤替换文件。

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

## 配置文件 {#configuration-files}

PIG 的用户设置在 `~/.pig/config.yml` 中。Pigsty 配置清单是另一份 YAML 文件。用 `-i PATH` 指定部署所用的配置清单。

`-H PATH` 指定 Pigsty 安装目录。可用 `pig status` 核对选择的路径。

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
pig sty init -v 4.0.0  # 为控制节点获取 Pigsty 4.0.0
pig sty boot  # 准备控制节点依赖
pig sty conf  # 生成部署配置清单
pig sty deploy  # 核对清单后执行部署剧本
```

`pig sty deploy` 在已配置的 Pigsty 目录中执行 `deploy.yml`。目录里只有 `install.yml` 时会改用它。`pig sty install` 是同一命令的别名。

## 管理本地实例 {#pig-pg}

```bash
pig pg status -D /pg/data     # 查看该数据目录的实例和相关服务
```

默认数据目录为 `/pg/data`。要单独启动测试实例，见[私有套接字和端口示例](/zh/start/#start-a-test-instance)。

## 查看或还原备份 {#pig-pb}

```bash
pig pb info              # 查看备份集和 WAL 归档范围
pig pb restore           # 显示可选的恢复目标
```

先配置好 pgBackRest 和 stanza。`pig pb restore -d` 为已停机的目标还原备份，恢复目标为可用 WAL 的末尾。用 `-D PATH` 指定目标目录。还原后由操作者启动 PostgreSQL。`pig pb pitr` 是这个 restore 子命令的别名。详见 [pgBackRest](/zh/pb/)。

## 协调恢复和服务启停 {#pig-pitr}

```bash
pig pitr -d --dry-run -D /pg/data   # 显示本机状态、恢复目标和服务操作计划
```

目标数据目录须已初始化。实际恢复还需要可用备份和覆盖恢复目标的 WAL。顶层命令 `pig pitr` 会停止正在运行的 Patroni，确保 PostgreSQL 已停机，再调用 pgBackRest 还原，随后默认启动 PostgreSQL。`--skip-patroni` 跳过 Patroni，`--no-restart` 让 PostgreSQL 保持停止。核对恢复的数据后，再把实例交回 Patroni。详见[时间点恢复](/zh/pitr/)。

### 预览与倒计时 {#plan-and-confirm}

> [!WARNING]
> 恢复可能覆盖目标目录。要预览服务启停和恢复步骤，给 `pig pitr` 指定恢复目标并加 `--dry-run`。要查看底层还原命令的参数，用 `pig pb restore --help`。指定目标后，两种恢复命令默认都会在五秒倒计时后继续，即使标准输入已关闭。要取消，在倒计时中按 Ctrl+C。`-y` 会跳过倒计时。

### pg_exporter {#pig-pe}

```bash
pig pe list    # 列出本地 exporter 的指标类型
```

默认访问 `127.0.0.1:9630` 上的 exporter。

## Patroni {#pig-pt}

`pig pt list` 列出集群成员。运行 `pig pt --help` 查看内置的集群、服务和日志命令。详见 [Patroni](/zh/pt/)。

## 执行 Pigsty 剧本 {#pig-do}

在已配置的管理节点上，`pig do pgsql-add pg-meta` 用 Ansible 和选定的配置清单执行 `pgsql.yml -l pg-meta`，部署清单中声明的集群。

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [同期手册](https://github.com/pgsty/pigsty.cc/blob/e5ed3e870e5392619273ab6ac693838e3e656184/content/docs/pig/cmd.md)
