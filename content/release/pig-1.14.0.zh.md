---
title: "pig v1.14.0"
linkTitle: "v1.14.0"
date: 2026-12-14T09:07:31+08:00
description: "从一份清单管理五个 Pigsty 模块，跟踪部署进度，并在变更后复查实际服务。"
tags: [cli, sty, inventory, postgres]
weight: -6
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.14.0
---

PIG v1.14.0 为 PostgreSQL 集群、机器节点、基础设施、etcd 和 Redis 新增 59 条命令。可以直接使用清单里的名称选择目标，先预览范围，执行时跟踪任务，完成后核对服务状态。[查看自 v1.13.0 以来的变更](https://github.com/pgsty/pig/compare/v1.13.0...v1.14.0)

## 管理 Pigsty 集群 {#modules}

每个[模块](/zh/ops/)都可以用 `list` 查看声明，用 `status` 检查实时状态。49 条变更均支持纯静态 `--plan`。直接目标用位置参数或 `-l` 二选一。操作数据库或用户时，在命令后写对象名，用 `-l` 指定集群。

```bash
pig pgsql list pg-test -H . -i lab.yml --explain
pig pgsql status pg-test -H . -i lab.yml -o json
pig pgsql add-db app -l pg-test -H . -i lab.yml --plan
pig redis del-ins redis-ms-1-6380 -H . -i lab.yml --plan
```

新增用户或数据库默认先保存声明，再读取并应用。已保存的声明可用 `set-user` 或 `set-db` 重放。确认删除后，清单保留 `state: absent` 标记。删除失败用原来的 `del` 命令重试。只有写入声明的四条新增和删除命令支持 `--no-apply`。设置密码时推荐使用 `--password-stdin` 或单独传 `-p` 隐藏输入。默认保存 SCRAM 校验串。Citus 的密码分发需单独处理。

加入 PostgreSQL 副本后会刷新已有成员的服务定义，移除副本前会复核实际主库。etcd 变更会核对健康票数。Redis 单实例操作保留主机和端口的对应关系。退役进程后请先修改清单，再重新注册节点。原生 Redis Cluster 的槽位迁移仍需单独进行。

## 准备、部署与核验 {#deployment}

用 [`pig sty template`](/zh/sty/) 挑选配置，用 [`pig sty setup`](/zh/sty/#sty-setup) 准备控制端和清单，再用 `pig sty check` 检查部署条件。[`pig inv desc`](/zh/inventory/) 可以查看候选清单中每台机器及其模块。

```bash
pig sty setup full 10.10.10.10 10.10.10.11 10.10.10.12 10.10.10.13 --plan
pig sty check -H . -i lab.yml
pig sty deploy -H . -i lab.yml --plan
pig sty status -H . -i lab.yml
```

第一条命令只预览准备步骤。后三条命令假定已有项目和清单。执行时，[任务进度表](/zh/ops/#progress)显示阶段、当前任务和涉及的主机。用 `-v`、`-vv`、`-vvv` 逐级增加细节。[部署](/zh/sty/#sty-deploy)完成后会检查实际服务，也可以用 `pig sty status` 单独复查。

## 其他变化 {#other-changes}

- [PostgreSQL](/zh/pg/) 维护和停机操作在预览与执行时使用同一实例。[pgBackRest](/zh/pb/) 会先确认备份完成，再返回元数据。[PITR](/zh/pitr/) 按选定的恢复目标执行。
- [Exporter](/zh/pe/) 在各种输出格式中保留完整结果。[自动化工具](/zh/cmd/#automation)可以从结构化帮助读取必填选项。命令用法错误返回退出码 2。
- [扩展目录](/zh/ext/)从 632 条增至 636 条，新增 `aiven_extras`、`bm25_native`、`pg_lake_spatial` 和 `pg_lock_tree`。准备 PostgreSQL 19 项目时保留 TimescaleDB 和 Citus 配置。

## 升级注意事项 {#upgrade}

在通过 RPM 或 DEB 安装 PIG 的 Linux 主机上，运行 `sudo pig update -v 1.14.0`，再用 `pig version` 确认版本。[安装指南](/zh/install/)

1. 检查控制端的 [Pigsty 项目](/zh/ops/#compatibility)。早期同名 v4.7.0 包缺少三条数据库操作、基础设施扩容和仪表盘刷新所需的任务。请整套更新项目。静态计划会把兼容性检查标为待执行。
2. [`pig do`](/zh/do/) 的 `pgsql-rm`、`pgmon-rm`、`node-rm` 和 `redis-rm` 现在必须确认。自动化脚本应单独执行 `--plan`，审核范围后再用 `-y` 执行。管理本地 PostgreSQL 继续用 `pig pg`，操作 Patroni 继续用 `pig pt`。
3. 新脚本请使用 `pig inv info` 和 `pig sty check`。旧的 `inv status`/`st` 与 `inv check`/`ck` 仍可调用，帮助和补全中已隐藏。结构化帮助将 `pg tune` 标为当前用户可执行的安全查询。
4. 已有扩展缓存可能仍显示 632 条。刷新前请备份本地修改，再以实际使用 PIG 的账号运行 `pig ext reload`。

## SHA-256 校验和 {#checksums}

```checksums
c1efcc9b96e052d797321430835feafaf7fca421be49a26780ace3d126dfd70e  pig-1.14.0-1.aarch64.rpm
c3d728f67eec2c9f5a0abe513eefe1110659e469d1874c4d9e344ac4df2721ae  pig-1.14.0-1.x86_64.rpm
bbb898dc7572518ddeebac05fa8bd04370733b0503d24cbf30d6d46192eea232  pig-v1.14.0.darwin-amd64.tar.gz
281f64f66faaf10b59483b72bfb712285d6b1331815a91f33e1a32539b7fbc16  pig-v1.14.0.darwin-arm64.tar.gz
c3ea2b3a1451c8218e08690b56c6b50a499196bdaf1becb7ffa7ab44ca251db5  pig-v1.14.0.linux-amd64.tar.gz
0f3f785963028ec0000eb440960c8fa60bbe179ab1bef7d708a0e104d4826b80  pig-v1.14.0.linux-arm64.tar.gz
8cd65634354f389d1858be5d997cf60bc083e2a3d1d23f797367bf7f20a672c2  pig_1.14.0-1_amd64.deb
839debf768424d3074fec0e6f02a1874f717bac4ced3c5015a17934bfa38ce16  pig_1.14.0-1_arm64.deb
```

[下载 SHA-256 校验清单](https://github.com/pgsty/pig/releases/download/v1.14.0/checksums.txt)

{{< release-card >}}
