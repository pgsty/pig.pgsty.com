---
title: "pig do"
description: "按名称执行 Pigsty 的日常管理剧本，不必手工拼 ansible-playbook 命令"
weight: 156
icon: fas fa-list-check
categories: [参考]
tags: [sty, cli]
---

`pig do`（别名 `pig d`）在 Pigsty 目录中用 Ansible 执行日常运维。先在配置清单中声明变更，再执行对应的命令。请使用 Pigsty 管理账号，确认它可以 SSH 登录目标主机，并具备剧本要求的 sudo 权限。

```bash
pig inv edit pg-test                  # 声明新从库及其主机变量
pig do pgsql-add pg-test 10.10.10.13  # 初始化该从库
```

PIG 记录 Ansible 命令后立即执行，移除操作前务必核对主机范围。剧本失败时操作停止，此前已执行的任务可能已经修改了主机。

## 命令一览 {#command-overview}

| 命令 | 作用 | 实际执行 |
|:---|:---|:---|
| `pgsql-add CLS` | 初始化配置清单中声明的 PostgreSQL 集群 | `pgsql.yml -l CLS` |
| `pgsql-add CLS IP...` | 添加声明的实例，再刷新其他成员上的服务 | `pgsql.yml -l IP,&CLS`，然后 `pgsql.yml -l CLS,!IP -t pg_service` |
| `pgsql-rm CLS [IP...]` | 移除整个集群，或只移除指定实例 | `pgsql-rm.yml -l ...` |
| `pgsql-db CLS DB` | 创建或更新 `pg_databases` 中声明的数据库 | `pgsql-db.yml -l CLS -e '{"dbname":"DB"}'` |
| `pgsql-user CLS USER` | 创建或更新 `pg_users` 中声明的用户 | `pgsql-user.yml -l CLS -e '{"username":"USER"}'` |
| `pgsql-ext SEL [EXT...]` | 安装扩展软件包；不写扩展名时安装 `pg_extensions` 中的扩展 | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | 重新生成并加载 PostgreSQL 与 Pgbouncer 的 HBA 规则 | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | 刷新集群的 HAProxy 服务 | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | 监控一个不是由 Pigsty 部署的远程 PostgreSQL | `pgsql-monitor.yml -e '{"clsname":"CLS"}'` |
| `pgmon-rm CLS` | 移除该监控目标 | 删除 `infra` 主机上的 `/etc/prometheus/targets/pgrds/CLS.yml` |
| `node-add SEL...` | 将节点纳入 Pigsty 管理 | `node.yml -l SEL` |
| `node-rm SEL...` | 将节点移出 Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | 配置节点上的软件仓库 | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | 在节点上安装或更新软件包 | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | 重建 infra 节点上的本地仓库 | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT...]` | 创建 Redis 集群、节点或实例 | `redis.yml -l SEL` |
| `redis-rm SEL [PORT...]` | 移除 Redis 集群、节点或实例 | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` 是集群名；`SEL` 是配置清单能识别的任意 Ansible 主机模式，如集群名、主机 IP 或分组。各命令的简写别名见
`pig do COMMAND --help`。

## PostgreSQL 操作 {#postgresql-operations}

```bash
pig do pgsql-add pg-meta               # 初始化清单中的整个集群
pig do pgsql-rm pg-test 10.10.10.13    # 仅移除该实例
pig do pgsql-db pg-meta meta           # 应用 meta 数据库声明
pig do pgsql-user pg-meta dbuser_view  # 应用该用户的声明
pig do pgsql-ext pg-meta postgis       # 安装扩展软件包
pig do pgsql-hba pg-meta               # 重新生成并加载访问规则
pig do pgsql-svc pg-meta               # 刷新 HAProxy 服务
```

先在清单的 `pg_databases`、`pg_users` 中声明数据库和用户。`pgsql-db` 和 `pgsql-user` 会把两个名称之后的参数转交给 Ansible；例如，在命令末尾加 `-- --list-hosts` 可查看剧本选中的主机。`pgsql-ext` 安装的是操作系统软件包，还须在需要扩展的数据库里执行 `CREATE EXTENSION`。

`pgsql-add CLS IP...` 先在指定 IPv4 地址与集群的交集上部署，再对其他成员运行 `pg_service`。`pgsql-rm CLS IP...` 只移除这个交集内的实例；仅给集群名时移除整个集群。

> [!WARNING]
> 配套 Pigsty 4.5.0 默认以 `pg_rm_data: true` 删除选中主机上的 PostgreSQL 数据，以 `pg_rm_backup: true` 启用备份清理。若选中的主库有 `/etc/pgbackrest/pgbackrest.conf`，剧本会尝试删除该集群的 pgBackRest stanza。在每台使用 `pgbackrest_method: local` 的选中主机上，还会删除`pg_fs_backup` 下的 `<pg_cluster>-<pg_version>` 目录。PIG 执行前不会询问。请先核对目标主机，并为需要保留的备份另存一份独立副本。角色默认 `pg_safeguard: false`，在清单中将它设为 `true` 可阻止移除。

角色默认 `pg_rm_pkg: true`，沿用默认清单也会卸载软件包。要保留软件包，请在清单中设 `pg_rm_pkg: false` 并省略 `-u, --uninstall`。显式使用该选项会传入 `pg_rm_pkg=true`，覆盖清单设置。

```bash
pig do pgmon-add pg-foo  # 接入已声明的远程 PostgreSQL 监控目标
pig do pgmon-rm pg-foo   # 删除 infra 节点上的该目标文件
```

`pgmon-rm` 用 Ansible 的 `file` 模块提权执行（`-b`），将目标文件设为 `state=absent`。移除监控后，远程数据库仍继续运行。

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

`node-add` 和 `node-rm` 会把多个选择器合成一个逗号分隔的主机范围。`node-repo` 最多接受一个选择器和一个逗号分隔的模块列表。

`pgsql-svc`、`pgsql-hba`、`pgmon-add` 和 `pgmon-rm` 各要求且只接受一个选择器或集群名。`repo-build` 不接受位置参数。

## Redis 操作 {#redis-operations}

```bash
pig do redis-add redis-meta             # 初始化集群中声明的全部实例
pig do redis-add 10.10.10.11 6379 6380  # 在一台节点上初始化所选端口
pig do redis-rm 10.10.10.11 6379        # 移除监听 6379 的实例
```

`redis-rm` 执行移除剧本，可能删除实例数据目录。请先核对移除设置并备份数据。

指定端口时，选择器必须为节点 IPv4 地址。每个端口（1024–65535）按顺序执行一次剧本。`redis-rm SEL --uninstall` 对整个节点或集群传入 `redis_rm_pkg=true`；按端口移除实例时不允许卸载软件包。

## 配置与输出 {#configuration-and-output}

`-H, --home` 选择 Pigsty 目录。如需指定其他清单，建议用 `-i, --inventory` 传绝对路径。未显式给 `-i` 时，PIG 在 Pigsty 目录调用 Ansible 而不传清单参数，请核对 `ansible.cfg` 中的默认来源。

`-o json` 或 `-o yaml` 会封装操作结果与捕获的 Ansible 输出，剧本仍然会执行。若输出含有主机或应用信息，请妥善保管。

---

[PIG v1.8.1](https://github.com/pgsty/pig/tree/1c6f52401accc8ad6d7e8ab51248895632d7629b) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/75050c0c7e94499191856b359fa17caccf5e3a58/content/do.zh.md)

已按本版实现核对剧本名称、参数个数和移除范围。
