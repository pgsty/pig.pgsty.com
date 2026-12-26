---
title: "pig v1.15.0"
linkTitle: "v1.15.0"
date: 2026-12-26T16:59:41+08:00
description: "新装主机默认选择 PostgreSQL 19。升级前请核对内核别名、Pigsty 模板和更新至 638 条记录的扩展目录。"
tags: [catalog, ext, postgres, sty]
weight: -8
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.15.0
---

PIG v1.15.0 将新装主机的默认 PostgreSQL 大版本从 **18 调整为 19**。要继续安装 PG 18，请给 `pig install` 加上 `-v 18`，生成 Pigsty 清单时使用 `--pg 18`。升级 PIG 不会升级已有的 PostgreSQL 实例。[查看自 v1.14.1 以来的变更](https://github.com/pgsty/pig/compare/v1.14.1...v1.15.0)

## 默认使用 PostgreSQL 19 {#postgresql-19}

[选择软件包版本](/zh/ext/#select-a-postgresql-installation)时，PIG 优先采用 `-v` 或 `-p` 指定的目标。省略这两个选项时，PIG 依次检查 `PATH` 中的 `pg_config`、`/usr/pgsql` 链接和已安装的版本。新装主机上的通用软件包、分类别名和 PGTDE 默认使用 PG 19。支持范围仍为 PG 15–19。

在 EL 8 上或安装 Babelfish 时，即使当前使用的是 PG 19，自动选择的大版本也不超过 18。EL 8 没有 PGDG 19 软件包。Babelfish 19 仍处于 alpha 阶段，需在支持的平台上显式选择。带数字的别名只固定自身的大版本，同一条命令中的其他软件包可以用 `-v` 指定版本。

```bash
pig install pgsql-main timescaledb --plan  # 新装的 Debian 13 主机默认使用 PG 19
pig install pg18 age -v 18 --plan           # 服务端和 Apache AGE 都选 PG 18
pig ext add babelfish --plan                # 新装主机默认使用 PG 18
pig ext add babelfish -v 19 --plan          # 显式选择 PG 19 alpha
```

## 内核软件包与构建 {#kernels}

升级前，请替换脚本中已停用的[内核别名](/zh/ext/#package-aliases)。

| 旧写法 | 新写法 |
|:---|:---|
| `ivorysql18`、`ivorysql5`、`ivorysql-5` | `ivorysql -v 18` |
| `ivorysql19` | `ivorysql -v 19` |
| `openhalo19`、`openhalo-19` | `openhalo` |

IvorySQL 19 现在和 18 一样，会一并安装独立的 contrib 包。EL 8 上的 IvorySQL 19 只提供内核包。新装主机上的 AgensGraph 和 OrioleDB 默认选 PG 18，PolarDB 默认选 PG 17。探测到或指定的大版本超过相应上限时，PIG 会在安装前停止。

[构建配方](/zh/build/#versioned-kernels)新增 `ivorysql-18-contrib` 和 `ivorysql-19-contrib`。Babelfish 的源码下载、依赖安装和 Make 构建目标都从默认使用 17 改为 18。

## 扩展目录 {#catalog}

[内嵌目录](/zh/ext/#catalog-count)从 637 条增至 **638 条记录**。新增的 `kyber` 0.3.0 可以流式推送查询结果的变化。PostGIS 更新至 3.7.1，pgRouting 更新至 4.1.0，`pg_strom` 更新至 6.2。共有 565 条记录声明支持 PG 19，各平台的实际可用情况可用 `pig ext avail` 查询。

如果默认缓存与 v1.11.0 至 v1.14.1 之间的某份官方快照完全相同，PIG 会改读内嵌目录，保留磁盘上的原文件。自定义目录仍优先使用。[`pig ext reload`](/zh/ext/#ext-reload) 会拒绝这些旧快照、空文件和只有表头的响应。两个镜像都未通过校验时，原缓存保持不变。

## 软件包与备份检查 {#safety}

- 如果 EL 8 或 Babelfish 的版本上限会改变探测到的大版本，[`pig ext rm`](/zh/ext/#ext-rm) 和 `pig ext update` 会停止执行。请用 `-v` 或 `-p` 明确指定目标。
- 按扩展名选择软件包时，PIG 会核对目录为 RPM 或 DEB 声明的大版本。即使扩展在目标大版本上没有对应软件包，卸载保护仍会检查它所属的内核。`pig install -n` 仍原样传递系统包名。
- [`pig pgsql del-cls` 或 `del-ins`](/zh/ops/#pgsql) 删除本地备份时，PIG 会按清单中的 `pg_version` 核对备份路径。清单未指定时，使用项目中 `pg_remove` 角色的默认值。无法确定有效大版本时，预检会停止。
- 更新了内嵌的 [Kubernetes 仓库签名密钥](/zh/repo/#repo-key)。

## Pigsty 4.7.1 模板 {#sty}

PIG 适配 Pigsty v4.7.1。`meta`、`rich` 和 `ha/citus` 模板默认使用 PG 19。目标主机为 EL 8 时，请使用 `pig sty setup --pg 18`。`sty setup` 的 `-v` 用于选择 Pigsty 版本。已有的 `pigsty.yml` 会保留。

[`pig sty conf`](/zh/sty/#structural-mutations) 改写包别名时会保留集群和主机单独指定的大版本。`vibe`、`app/insforge` 和 `app/keycloak` 支持 PG 15–18，`app/discourse` 只支持 18，Babelfish 支持 17 和 18。[`pig sty template`](/zh/sty/#sty-template) 会显示实际生效的大版本和模板警告。

## 硬件探测 {#pg-tune}

[`pig pg tune`](/zh/pg/#pg-tune) 在 Linux 上通过 `/proc/meminfo` 读取内存，在 macOS 上通过 `hw.memsize` 读取。磁盘容量取自数据目录所在的文件系统。目录尚未创建时，PIG 会查找最近的已有父目录。调优优先使用探测到的 PostgreSQL 大版本，未探测到时默认使用 19，EL 8 上使用 18。

内存探测失败时，PIG 按每个 CPU 核心 2 GiB 估算。磁盘探测失败时，按 40 GiB 估算。小于 1 GiB 的文件系统按 1 GiB 计算。可用 `--mem` 和 `--disk` 手动指定容量。

## 升级 {#upgrade}

在通过 RPM 或 DEB 安装的 Linux 主机上[升级 PIG](/zh/install/#update)，再核对版本。

```bash
sudo pig update -v 1.15.0
pig version
```

`pig ext reload` 成功后会覆盖本地目录修改。请先备份自定义内容，再用日常运行 PIG 的账号刷新目录。

## SHA-256 校验和 {#checksums}

```checksums
1a3f963c7e3497ba8161ba183c854fd5dad05f49657fad901f74b826c7fad235  pig-1.15.0-1.aarch64.rpm
51de7055dfa6d5c72c424cf2f506c780a1f1bc36b64d28edd303cb4cae86e7ff  pig-1.15.0-1.x86_64.rpm
1f2327f396f4d75a0cd4fdba0b6d6c4bc5e597466d4ae024993f58a44be82ebe  pig-v1.15.0.darwin-amd64.tar.gz
64a83b03baf8170779dfd6744c6eb64ff1ebfe7b9adfc150aeae68efda00f148  pig-v1.15.0.darwin-arm64.tar.gz
4096c2a582b16e6890c8258bec9eaff788851bcc71b6a0b2756d2f627ec56ae7  pig-v1.15.0.linux-amd64.tar.gz
ad5bb50801ecbcc816aba2fbb6193cc722dab179f7bc1f38cc8a8f90f120f3c8  pig-v1.15.0.linux-arm64.tar.gz
78184cdd272f79f6f34c4d8718dd103fc7749515c16f916185b007d7730b8c9b  pig_1.15.0-1_amd64.deb
f926e944ef1b532f04ced791041ae96f16e147dc53bf8d15e9755f435da39a92  pig_1.15.0-1_arm64.deb
```

[下载 SHA-256 清单](https://github.com/pgsty/pig/releases/download/v1.15.0/checksums.txt)

{{< release-card >}}
