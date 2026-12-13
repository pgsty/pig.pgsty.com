---
title: "pig do"
description: "按名称执行 Pigsty 的日常管理剧本，不必手工拼 ansible-playbook 命令"
weight: 156
icon: fas fa-list-check
categories: [参考]
tags: [sty, cli]
---

部署完成之后，Pigsty 的大部分管理操作都是带着特定主机范围、标签和额外变量去执行某个 Ansible 剧本。
比如添加一个从库，要先把 `pgsql.yml` 限定到新实例上执行，再到集群其他成员上刷新服务。`pig do` 给这些
操作起了名字，替你拼好剧本命令，在 Pigsty 目录下用当前的[配置清单](/zh/inventory/#source-selection)执行。

添加从库时，先在配置清单中声明新实例，再运行 `pgsql-add`。

```bash
pig inv edit pg-test                      # 1. 声明新从库 10.10.10.13
pig do pgsql-add pg-test 10.10.10.13      # 2. 创建它
```

删除之前先[预览范围](#removal-confirmation)。其他操作会直接启动 Ansible。
一个操作需要执行多个剧本时，按顺序执行，遇到失败即停止。

## 命令一览 {#command-overview}

| 命令 | 作用 | 实际执行 |
|:---|:---|:---|
| `pgsql-add CLS` | 初始化配置清单中声明的 PostgreSQL 集群 | `pgsql.yml -l CLS` |
| `pgsql-add CLS IP...` | 添加声明的实例，再刷新其他成员上的服务 | `pgsql.yml -l IP,&CLS`，然后 `pgsql.yml -l CLS,!IP -t pg_service` |
| `pgsql-rm CLS [IP...]` | 移除整个集群，或只移除指定实例 | `pgsql-rm.yml -l ... -e pg_rm_pkg=false` |
| `pgsql-db CLS DB` | 创建或更新 `pg_databases` 中声明的数据库 | `pgsql-db.yml -l CLS -e '{"dbname":"DB"}'` |
| `pgsql-user CLS USER` | 创建或更新 `pg_users` 中声明的用户 | `pgsql-user.yml -l CLS -e '{"username":"USER"}'` |
| `pgsql-ext SEL [EXT...]` | 安装扩展软件包；不写扩展名时安装 `pg_extensions` 中的扩展 | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | 重新生成并加载 PostgreSQL 与 Pgbouncer 的 HBA 规则 | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | 刷新集群的 HAProxy 服务 | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | 监控一个不是由 Pigsty 部署的远程 PostgreSQL | `pgsql-monitor.yml -e '{"clsname":"CLS"}'` |
| `pgmon-rm CLS` | 移除该监控目标 | 删除 `infra` 主机上的 `/infra/targets/pgrds/CLS.yml` |
| `node-add SEL...` | 将节点纳入 Pigsty 管理 | `node.yml -l SEL` |
| `node-rm SEL...` | 将节点移出 Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | 配置节点上的软件仓库 | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | 在节点上安装或更新软件包 | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | 重建 infra 节点上的本地仓库 | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT...]` | 创建 Redis 集群、节点或实例 | `redis.yml -l SEL` |
| `redis-rm SEL [PORT...]` | 移除 Redis 集群、节点或实例 | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` 是集群名。`SEL` 是 Ansible 主机模式，例如主机 IP、组名或 `pg-test:!192.0.2.9`。
删除命令请直接写出选择条件，不接受 `@文件` 或空的选择项。用 `pig do COMMAND --help` 查看简写别名。

## 预览与确认删除 {#removal-confirmation}

`pgsql-rm`（别名 `pg-rm`）、`node-rm`、`redis-rm` 和 `pgmon-rm` 需要确认。先检查范围。

```bash
pig do pgsql-rm pg-test 10.10.10.13 --plan
pig do node-rm pg-test --plan
pig do redis-rm 10.10.10.11 6379 6380 --plan
pig do pgmon-rm pg-test --plan
```

计划列出项目、清单和每条 Ansible 命令，保留限制条件、端口和包卸载选项。预览不会启动 Ansible。
最终目标和删除策略由 Ansible 在执行时解析。核对清单后去掉 `--plan`，在交互终端确认。
脚本、管道、`PIG_NON_INTERACTIVE` 及 JSON/YAML 输出需要显式传 `-y` 或 `--yes`，不能同时传 `--plan`。
`--uninstall` 只控制软件包移除，不能代替确认。

## PostgreSQL 操作 {#postgresql-operations}

```bash
pig do pgsql-add pg-meta                  # 创建整个集群
pig do pgsql-add pg-test 10.10.10.12      # 添加一个已声明的从库
pig do pgsql-rm pg-test 10.10.10.13       # 移除一个实例
pig do pgsql-db pg-meta meta              # 创建或更新数据库 meta
pig do pgsql-db pg-meta meta -- --check   # 把检查模式传给 ansible-playbook
pig do pgsql-user pg-meta dbuser_view     # 创建或更新用户 dbuser_view
pig do pgsql-ext pg-meta postgis vector   # 安装扩展软件包
pig do pgsql-hba pg-meta                  # 应用修改后的 pg_hba_rules
pig do pgsql-svc pg-meta                  # 应用修改后的 pg_services
```

`pgsql-db` 和 `pgsql-user` 只应用配置清单里已有的声明，不会替你添加声明。先把数据库加进 `pg_databases`、
把用户加进 `pg_users`，再执行命令。

向 `pgsql-db` 或 `pgsql-user` 转发额外参数时，JSON 和 YAML 结果只保留 PIG 的两个位置参数，省略 Ansible 输出。
文本模式会直接显示 Ansible 的输出，其中可能含有剧本中的变量值。

`pgsql-ext` 只安装软件包，还需要在各数据库中执行 `CREATE EXTENSION` 才能启用。

> [!WARNING]
> `pgsql-rm` 会从选中的主机上移除 PostgreSQL。按 Pigsty 的默认值，它还会删除数据目录（`pg_rm_data: true`），
> 移除主库时还会删除该集群的 pgBackRest 备份（`pg_rm_backup: true`）。对需要保留的集群执行前，先在配置清单中
> 把这两项设为 `false`，或者设置 `pg_safeguard: true` 阻止移除。

`pgsql-rm` 默认保留 PostgreSQL 软件包，加 `-u, --uninstall` 才会卸载。这一选择会覆盖配置清单中的 `pg_rm_pkg`，
无论后者是 `true` 还是 `false`。

### 命名规则 {#name-rules}

PIG 在调用 Ansible 之前先检查名称：

| 对象 | 允许的名称 |
|:---|:---|
| 集群 | 字母、数字和连字符，以字母或数字开头；不能是 `root`、`all`、`ungrouped` |
| 用户 | 最长 63 个字符：小写字母、数字、`_`、`@`、`.`、`-`，以小写字母或 `_` 开头；不能是 `postgres` |
| 数据库 | 最长 63 个字符：字母、数字、`_`、`@`、`.`、`-`，以字母或 `_` 开头 |
{.full-width}

## 节点与仓库操作 {#node-and-repository-operations}

```bash
pig do node-add pg-test                    # 某个集群的节点
pig do node-rm 10.10.10.13                 # 单个节点
pig do node-repo pg-meta node,infra        # 配置这些仓库模块
pig do node-pkg pg-meta openssh restic     # 安装或更新软件包
pig do repo-build                          # 重建 infra 仓库
```

不指定选择器时，`node-repo` 作用于 `node.yml` 覆盖的所有主机；不指定模块时，使用配置清单中的 `node_repo_modules`。
模块名取决于所安装的 Pigsty 版本，如 `local`、`infra`、`pgsql`、`node`、`extra`。用 `node-pkg` 安装软件包之前，
确认目标节点能访问这些仓库。

## Redis 操作 {#redis-operations}

```bash
pig do redis-add redis-meta                # 创建已声明的 Redis 集群
pig do redis-add 10.10.10.11 6379 6380     # 在一个节点上创建两个实例
pig do redis-rm 10.10.10.11 6379           # 移除一个实例
pig do redis-rm redis-test --uninstall     # 移除集群并卸载软件包
```

要操作指定的 Redis 实例，写节点 IPv4 地址，再跟 1024–65535 范围内的端口号。`redis-rm` 默认会删除实例的数据目录（`redis_rm_data: true`）。
`-u, --uninstall` 额外卸载 Redis 软件包，只在移除整个节点或集群时可用，不适用于单个实例。

## 配置与输出 {#configuration-and-output}

`pig do` 使用以下全局参数：

| 参数 | 用途 |
|:---|:---|
| `-H, --home` | 执行剧本所在的 Pigsty 目录 |
| `-i, --inventory` | 传给 Ansible 的配置清单，见[来源选择](/zh/inventory/#source-selection) |
| `-o, --output` | 以 JSON 或 YAML 包装结果 |
| `--log-level`、`--log-path` | PIG 自身的诊断日志 |
{.full-width}

`pig do` 还接受目录或可执行脚本形式的清单，并交给 Ansible 解析。JSON/YAML 结果标明请求的操作。
四个删除命令的结构化结果省略 Ansible 原文，其他操作可能包含原文。详见[脚本与 Agent](/zh/cmd/#automation)。

剧本变量与操作流程见 [Pigsty 文档](https://pigsty.cc/docs/)。
