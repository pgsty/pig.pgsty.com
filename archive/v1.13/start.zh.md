---
title: "快速上手"
linkTitle: "快速上手"
description: "用 pig 安装 PostgreSQL 18 与 pgvector，启动一个测试实例，跑通第一条向量查询"
weight: 10
icon: fas fa-rocket
categories: [教程]
tags: [install, repo, ext]
---

大约十分钟，你会装好 PostgreSQL 18 和 pgvector 扩展，在不影响主机上现有服务的前提下启动一个
测试实例，并跑通一条向量查询。整个过程会用到 PIG 的三项基本功：配置软件仓库、把扩展名翻译成
软件包、以正确的用户身份执行 PostgreSQL 工具。

准备一台[受支持的 Linux 主机](/zh/intro/#linux-compatibility)，能联网，装有 `curl`，并有 root
或 `sudo` 权限。最好是一台用完即弃的虚拟机。按顺序执行下面的命令。

## 安装 PIG {#installation}

```bash
curl -fsSL https://repo.pigsty.cc/pig | bash -s {{< param version >}}
pig version
```

中国大陆以外请使用 `https://repo.pigsty.io/pig`。脚本会安装与主机匹配的 RPM 或 DEB 包。
如果 `pig version` 显示 1.11，请继续阅读 [v1.11 快速上手](/v1.11/zh/start/)。其他安装方式见[安装](/zh/install/)。

## 检查主机 {#check-environment}

```bash
pig status
```

输出是 PIG 探测到的环境：操作系统代码（如 `el9`、`u24`）、CPU 架构、探测到的 PostgreSQL 安装，以及到 Pigsty 下载镜像的连通情况。下一步刷新元数据时，包管理器会访问实际配置的软件源。

## 添加仓库 {#add-repositories}

PostgreSQL 本身来自 PGDG 仓库，许多扩展来自 Pigsty 仓库。把两者都加上，并刷新软件包索引：

```bash
sudo pig repo add pgsql --update --mirror
```

`--mirror` 使用国内镜像，中国大陆以外去掉即可。`repo add pgsql` 写入 `pgsql` 模块文件；若该文件已存在，会覆盖原内容。其他仓库文件保留。见[仓库配置](/zh/repo/#trust-and-configuration-ownership)。

## 安装 PostgreSQL 与 pgvector {#install-pg}

先看看 PIG 打算装什么：

```bash
pig install -v 18 pg18 vector --plan
```

计划里列出的是真实包名：`pg18` 展开为 PostgreSQL 18 的服务端、客户端与 contrib 软件包；
`vector` 在 EL 上变成 `pgvector_18`，在 Debian 和 Ubuntu 上变成 `postgresql-18-pgvector`。
`-v 18` 告诉 PIG 扩展是给哪个 PostgreSQL 版本装的。确认无误后安装：

```bash
sudo pig install -v 18 pg18 vector
```

检查包管理器列出的变更并确认。然后确认 pgvector 的文件已经就位：

```bash
pig ext status -v 18
```

## 启动测试实例 {#start-a-test-instance}

在 Debian 和 Ubuntu 上，`postgresql-common` 可能已经在 `5432` 端口创建了 `main` 集群。
给测试实例选一个单独的空目录和未占用的端口。下文用 `/pg/data-demo` 和 `15432`；如果已有服务占用，请换一组，并在后续命令中使用相同的值。

```bash
sudo install -d -m 700 -o postgres -g postgres /pg/data-demo  # 属主为 postgres
sudo pig pg init -v 18 -D /pg/data-demo                       # initdb，开启校验和
sudo pig pg start -v 18 -D /pg/data-demo -O '-p 15432'        # -O：传给 postgres
sudo pig pg status -v 18 -D /pg/data-demo
```

这些命令以 root 执行，而 PostgreSQL 拒绝以 root 身份运行，所以 PIG 会自动切换到 `postgres`
用户。`pig pg status` 应当显示服务正在运行。

## 启用并测试 pgvector {#enable-and-test-pgvector}

连接测试实例：

```bash
sudo pig pg psql -v 18 -D /pg/data-demo
```

PIG 从数据目录里找到实例的端口和 socket，不用再写 `-p 15432`。在 `psql` 提示符下执行：

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,2,3]'::vector <-> '[4,5,6]'::vector AS distance;
```

第一个查询显示安装的 pgvector 版本，第二个返回约 `5.196` 的欧氏距离。输入 `\q` 退出 `psql`。

`CREATE EXTENSION` 只在当前数据库中启用扩展。其他需要 pgvector 的数据库，要分别再执行一次。

## 清理 {#clean-up}

用完后停止实例：

```bash
sudo pig pg stop -v 18 -D /pg/data-demo
```

再次执行启动命令即可复用 `/pg/data-demo` 中的数据。如果这个目录是专门为本教程创建的，停库后可以删除：

```bash
sudo rm -rf /pg/data-demo
```

## 查找更多扩展 {#list-extensions}

```bash
pig ext list             # 整个扩展目录
pig ext list duckdb      # 按名称和描述搜索
pig ext info pg_duckdb   # 它需要什么：预加载、依赖、各平台包名
pig ext avail pg_duckdb  # 哪些系统、架构和 PostgreSQL 版本有包
```

安装新扩展前先看 `pig ext info`。比如 pg_duckdb 必须加入 `shared_preload_libraries` 并重启，
`CREATE EXTENSION` 才能成功。

## 换一个 PostgreSQL 版本 {#alias-translation}

把上面所有命令中的 `18` 换成其他受支持的版本即可，比如 `17`：`pg17` 选择 PostgreSQL 17 的
软件包，`-v 17` 选择为它构建的扩展。其他包组别名（如只装客户端的 `pg18-client`）见
[安装扩展](/zh/ext/#ext-add)。

## 查看已安装的扩展 {#show-extensions}

`pig ext status -v 18` 列出文件已安装到 PostgreSQL 18 的扩展。要看某个数据库里启用了哪些，在
`psql` 中执行 `\dx`。扩展发布新版本后，用 [`pig ext update`](/zh/ext/#ext-update) 升级软件包，
再在每个数据库里执行 `ALTER EXTENSION ... UPDATE`。

接下来，可以读 [`pig pg`](/zh/pg/) 了解如何把 PostgreSQL 作为服务运行，或者回到[简介](/zh/intro/)
看看 PIG 还能做什么。
