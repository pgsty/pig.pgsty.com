---
title: "快速上手"
description: "安装 PostgreSQL 18 与 pgvector，启动独立测试实例并执行向量查询"
weight: 10
icon: "fas fa-rocket"
categories: ["教程"]
tags: ["install", "repo", "ext"]
---

准备一台可联网的 Debian 13 测试机（amd64 或 arm64），装好 `curl` 并取得 `sudo` 权限。下面将安装 PostgreSQL 18 和 pgvector，在私有 Unix 套接字上启动实例，再运行向量查询。请在同一个 shell 里依次执行，后续命令要用到新建的测试目录。

## 安装 PIG {#installation}

```bash
deb="pig_1.10.4-1_$(dpkg --print-architecture).deb"
curl -fLO "https://github.com/pgsty/pig/releases/download/v1.10.4/$deb"
sudo dpkg -i "./$deb"
pig version  # arm64 显示 pig version 1.10.4 linux/arm64
```

其他系统请按架构选择[本版发行文件](/zh/download/)，再参照[安装说明](/zh/install/)。

## 检查主机 {#check-environment}

```bash
pig status      # 查看系统、CPU 架构、已装 PostgreSQL 和网络探测结果
```

在操作系统一栏核对 `d13` 和本机架构。

## 添加仓库 {#add-repositories}

```bash
sudo pig repo add pgsql --update  # 添加 PGDG 与 Pigsty 软件源，刷新 APT 索引
```

使用国内镜像时加 `--mirror`。等 APT 成功读取新软件源的索引后再安装。详见[仓库管理](/zh/repo/)。

## 安装 PostgreSQL 与 pgvector {#install-pg}

```bash
pig install -v 18 pg18 vector --plan  # 预览翻译后的包管理器操作
```

```bash
sudo pig install -v 18 pg18 vector  # 核对 APT 的软件包清单后确认
pig ext status -v 18  # 查看已安装的扩展文件，找到 vector
```

`pg18` 选择 PostgreSQL 18 包组，`-v 18` 让 PIG 把 `vector` 翻译成 Debian 包 `postgresql-18-pgvector`。

## 启动测试实例 {#start-a-test-instance}

给测试实例分配新的数据目录和私有 Unix 套接字。实例只监听这个套接字，端口号为 `15432`。

```bash
demo=$(sudo -u postgres mktemp -d /var/tmp/pig-demo.XXXXXX)
sudo pig pg init -v 18 -D "$demo/data"           # 默认开启数据校验和
sudo pig pg start -v 18 -D "$demo/data" -l "$demo/postgres.log" -O "-p 15432 -k $demo -c listen_addresses="
sudo pig pg status -v 18 -D "$demo/data"         # pg_ctl: server is running
```

## 启用并测试 pgvector {#enable-and-test-pgvector}

```bash
sudo pig pg psql -v 18 -D "$demo/data" postgres  # 从 postmaster.pid 读取套接字和端口，连接测试库
```

在 `psql` 中为当前数据库启用扩展，再查询两个向量之间的距离。

```sql
CREATE EXTENSION vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT '[1,2,3]'::vector <-> '[4,5,6]'::vector AS distance;
```

第一条查询返回启用的扩展版本，第二条返回距离 `5.196152422706632`。输入 `\q` 退出 `psql`。

## 清理 {#clean-up}

```bash
sudo pig pg stop -v 18 -D "$demo/data"  # 停止测试实例
```

数据保留在 `$demo/data`，再次执行前面的启动命令即可继续使用。

## 查找其他扩展 {#list-extensions}

```bash
pig ext list duckdb  # 检索目录
pig ext info pg_duckdb  # 查看包名与预加载要求
pig ext avail pg_duckdb  # 按操作系统、架构和 PG 主版本查看包的可用性
```

启用扩展前先查看运行要求。例如 pg_duckdb 需要加入 `shared_preload_libraries` 并重启 PostgreSQL。

## 选择其他 PostgreSQL 主版本 {#alias-translation}

要改用 PostgreSQL 17，请同时换用 `pg17` 和 `-v 17`。只需客户端可选 `pg17-client`。请为该主版本新建数据目录，使用与它匹配的可执行文件。

## 查看已安装的扩展 {#show-extensions}

```bash
pig ext scan -v 18  # 扫描该 PostgreSQL 安装中的扩展文件
```

在 `psql` 中输入 `\dx` 可列出当前数据库启用的扩展。升级 pgvector 时先更新软件包，再到每个启用了它的数据库执行 `ALTER EXTENSION vector UPDATE;`。详见[扩展管理](/zh/ext/)。

本机实例运维见 [`pig pg`](/zh/pg/)，检查备份见 [`pig pb`](/zh/pb/)，需要协调启停服务的恢复操作见 [`pig pitr`](/zh/pitr/)。

---

[PIG v1.10.4](https://github.com/pgsty/pig/tree/0ec41af14a79bd03d9ffa0d4f7225fd692c6a23f) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/7aa36483d1233cea7b55829aa528a06a2cb750bc/content/start.zh.md)
