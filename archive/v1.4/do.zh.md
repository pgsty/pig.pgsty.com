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
vi ~/pigsty/pigsty.yml        # 声明新从库及其主机变量
pig do pgsql-add 10.10.10.13  # 初始化该从库
```

PIG 记录 Ansible 命令后立即执行，移除操作前务必核对主机范围。剧本失败时操作停止，此前已执行的任务可能已经修改了主机。

## 命令一览 {#command-overview}

| 命令 | 作用 | 实际执行 |
|:---|:---|:---|
| `pgsql-add SEL` | 初始化配置清单中声明的 PostgreSQL 集群 | `pgsql.yml -l SEL` |
| `pgsql-rm SEL` | 按一个主机模式移除实例 | `pgsql-rm.yml -l SEL` |
| `pgsql-db CLS DB` | 创建或更新 `pg_databases` 中声明的数据库 | `pgsql-db.yml -l CLS -e dbname=DB` |
| `pgsql-user CLS USER` | 创建或更新 `pg_users` 中声明的用户 | `pgsql-user.yml -l CLS -e username=USER` |
| `pgsql-ext SEL [EXT...]` | 安装扩展软件包；不写扩展名时安装 `pg_extensions` 中的扩展 | `pgsql.yml -l SEL -t pg_extension` |
| `pgsql-hba SEL` | 重新生成并加载 PostgreSQL 与 Pgbouncer 的 HBA 规则 | `pgsql.yml -l SEL -t pg_hba,pg_reload,pgbouncer_hba,pgbouncer_reload` |
| `pgsql-svc SEL` | 刷新集群的 HAProxy 服务 | `pgsql.yml -l SEL -t pg_service` |
| `pgmon-add CLS` | 监控一个不是由 Pigsty 部署的远程 PostgreSQL | `pgsql-monitor.yml -e clsname=CLS` |
| `pgmon-rm CLS` | 移除该监控目标 | 删除 `infra` 主机上的 `/etc/prometheus/targets/pgrds/CLS.yml` |
| `node-add SEL` | 将节点纳入 Pigsty 管理 | `node.yml -l SEL` |
| `node-rm SEL` | 将节点移出 Pigsty | `node-rm.yml -l SEL` |
| `node-repo [SEL] [MODULES]` | 配置节点上的软件仓库 | `node.yml -t node_repo` |
| `node-pkg SEL [PKG...]` | 在节点上安装或更新软件包 | `node.yml -l SEL -t node_pkg_extra` |
| `repo-build` | 重建 infra 节点上的本地仓库 | `infra.yml -l infra -t repo_build` |
| `redis-add SEL [PORT]` | 创建 Redis 集群、节点或实例 | `redis.yml -l SEL` |
| `redis-rm SEL [PORT]` | 移除 Redis 集群、节点或实例 | `redis-rm.yml -l SEL` |
{.full-width .wide .expand}

`CLS` 是集群名；`SEL` 是配置清单能识别的任意 Ansible 主机模式，如集群名、主机 IP 或分组。各命令的简写别名见
`pig do COMMAND --help`。

## PostgreSQL 操作 {#postgresql-operations}

```bash
pig do pgsql-add pg-meta               # 初始化清单中的整个集群
pig do pgsql-rm 10.10.10.13            # 仅移除该实例
pig do pgsql-db pg-meta meta           # 应用 meta 数据库声明
pig do pgsql-user pg-meta dbuser_view  # 应用该用户的声明
pig do pgsql-ext pg-meta postgis       # 安装扩展软件包
pig do pgsql-hba pg-meta               # 重新生成并加载访问规则
pig do pgsql-svc pg-meta               # 刷新 HAProxy 服务
```

先在清单的 `pg_databases`、`pg_users` 中声明数据库和用户。`pgsql-db` 和 `pgsql-user` 会把两个名称之后的参数转交给 Ansible；例如，在命令末尾加 `-- --list-hosts` 可查看剧本选中的主机。`pgsql-ext` 安装的是操作系统软件包，还须在需要扩展的数据库里执行 `CREATE EXTENSION`。

`pgsql-add` 只接受一个选择器；要初始化两台主机，可将两个地址逗号连接成一个主机模式。`pgsql-rm` 只取第一个选择器，会忽略后续参数。只移除某个从库时，请单独传该从库的地址。

> [!WARNING]
> 配套 Pigsty 4.3.0 默认以 `pg_rm_data: true` 删除选中主机上的 PostgreSQL 数据，以 `pg_rm_backup: true` 启用备份清理。若选中的主库有 `/etc/pgbackrest/pgbackrest.conf`，剧本会尝试删除该集群的 pgBackRest stanza。在每台使用 `pgbackrest_method: local` 的选中主机上，还会删除`pg_fs_backup` 下的 `<pg_cluster>-<pg_version>` 目录。PIG 执行前不会询问。请先核对目标主机，并为需要保留的备份另存一份独立副本。角色默认 `pg_safeguard: false`，在清单中将它设为 `true` 可阻止移除。

角色还默认设置 `pg_rm_pkg: true`，即使省略 `-u, --uninstall` 也会卸载软件包。该选项传入旧变量 `pg_uninstall=true`，软件包任务不读取它。要保留软件包，请在清单中设 `pg_rm_pkg: false`。

```bash
pig do pgmon-add pg-foo  # 接入已声明的远程 PostgreSQL 监控目标
pig do pgmon-rm pg-foo   # 删除 infra 节点上的该目标文件
```

`pgmon-rm` 用 Ansible 的 `file` 模块提权执行（`-b`），将目标文件设为 `state=absent`。移除监控后，远程数据库仍继续运行。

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

`node-add` 和 `node-rm` 只接受一个主机模式。`node-repo` 仅取前两个参数，多给第三个会打印帮助，但仍按前两个参数执行。多个模块请用逗号连成一个参数。

`pgsql-svc`、`pgsql-hba`、`pgmon-add` 和 `pgmon-rm` 只处理第一个目标。`repo-build` 的目标固定为 `infra`，多给位置参数也不会缩小范围。

## Redis 操作 {#redis-operations}

```bash
pig do redis-add redis-meta        # 初始化集群中声明的全部实例
pig do redis-add 10.10.10.11 6380  # 在一台节点上初始化所选端口
pig do redis-rm 10.10.10.11 6379   # 移除监听 6379 的实例
```

`redis-rm` 执行移除剧本，可能删除实例数据目录。请先核对移除设置并备份数据。

每次只传一个端口。给多个端口时，两个命令都在处理第一个后返回。`redis-rm` 虽注册了 `-u, --uninstall`，却不会向剧本传递卸载软件包的变量。

## 配置与输出 {#configuration-and-output}

`-H, --home` 选择 Pigsty 目录。如需指定其他清单，建议用 `-i, --inventory` 传绝对路径。未显式给 `-i` 时，PIG 在 Pigsty 目录调用 Ansible 而不传清单参数，请核对 `ansible.cfg` 中的默认来源。

`-o json` 或 `-o yaml` 会封装操作结果与捕获的 Ansible 输出，剧本仍然会执行。若输出含有主机或应用信息，请妥善保管。

---

[PIG v1.4.2](https://github.com/pgsty/pig/tree/1fb1aa33e45e7baa00791197115513c5fd5cb36e) · [发行标签中的命令实现](https://github.com/pgsty/pig/blob/1fb1aa33e45e7baa00791197115513c5fd5cb36e/cmd/do.go) · [同期发行记录](https://github.com/pgsty/pigsty.cc/blob/63e2bd95844854d8e60ba5e065c8cba6458ecfe2/content/docs/pig/release.md)

剧本操作步骤据本版命令注册和实际传给 Ansible 的参数重建。
