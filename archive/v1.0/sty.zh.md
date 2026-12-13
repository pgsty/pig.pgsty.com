---
title: "pig sty"
description: "在控制节点上安装 Pigsty：下载、准备 Ansible、生成配置并执行部署"
weight: 150
icon: fas fa-server
categories: [参考]
tags: [sty]
---

在控制节点上运行 `pig sty`，也可简写为 `pig s`，或写作 `pig pigsty`。先准备 Pigsty 发行包和 Ansible 环境，再生成配置清单 `pigsty.yml`，最后向清单中声明的主机部署。

## 安装 Pigsty {#quick-start}

使用日后运行 Ansible 的管理账号。本版 PIG 配套 Pigsty 4.0.0。下面安装的是 Pigsty 发行包，PIG 自身的安装见[安装说明](/zh/install/)。

```bash
pig sty init -v v4.0.0  # 将 Pigsty 4.0.0 解包到 ~/pigsty
pig sty boot            # 在控制节点上准备 Ansible
pig sty conf -g         # 生成 pigsty.yml 并替换示例密码
vi ~/pigsty/pigsty.yml  # 核对目标主机，检查并替换示例密码
```

核对清单后，在控制节点执行 `pig sty deploy`。剧本会立即修改目标主机。

## sty init {#sty-init}

下载 Pigsty 源码包并解压。不指定版本时，`init` 会查询仓库中最新的 Pigsty 发行版。

```bash
pig sty init -v v4.0.0                          # 固定 Pigsty 版本
pig sty init -v v4.0.0 -p ~/pigsty-lab -d /tmp  # 分别指定安装目录和下载目录
```

安装目录已存在时，`-f, --force` 允许覆盖包中同名文件，已有的 `pigsty.yml` 和 `files/pki/` 中的证书、密钥受保护。检测到有效的 Pro 许可证时，需要交互确认许可协议。

也可以直接把版本写在 `init` 后面。

## sty boot {#sty-boot}

在 Pigsty 目录中执行随发行包提供的 `bootstrap` 脚本，由它准备控制节点的 Ansible 环境。请使用能通过 sudo 配置系统软件包和仓库的管理账号。

```bash
pig sty boot -r china                # 选择中国区上游仓库
pig sty boot -k -p /var/tmp/pkg.tgz  # 指定离线包并保留现有仓库配置
```

`-r, --region`、`-p, --path`、`-k, --keep` 分别传为脚本的 `-r`、`-p`、`-k`。命令不接受位置参数。安装哪些软件包、如何展开离线仓库由该 Pigsty 发行包的脚本决定。脚本完成后，可用 `ansible-playbook --version` 检查控制节点。

## sty conf {#sty-conf}

PIG 在 Pigsty 目录执行随发行包安装的 `configure` 脚本，从 `conf/` 中的模板生成 `pigsty.yml`。部署前请核对生成文件里的目标地址和凭据。

```bash
pig sty conf -c meta --ip 10.10.10.10  # 选择 meta 模板并指定控制节点地址
pig sty conf -c full -v 16             # 使用 full 模板并指定 PostgreSQL 16
```

`-c, --conf` 选择模板；`--ip` 传给脚本的 `-i`；`-v, --version` 指定 PostgreSQL 主版本；`-r, --region` 选择仓库区域；`-s, --skip` 跳过 IP 探测。额外的位置参数附在这些选项后，一并传给脚本。

```bash
pig sty conf -c meta -g -o lab.yml  # 生成随机密码并写入独立清单
```

`-x, --proxy` 读取代理设置，`-p, --port` 指定 SSH 端口，`-n, --non-interactive` 将 `-n` 传给脚本。`-g, --generate` 生成随机密码。指定输出文件用 `-o`，PIG 将它转为脚本的 `-o`。

## sty deploy {#sty-deploy}

```bash
pig sty deploy  # 执行部署剧本
```

以 Pigsty 管理用户执行。该账号须能通过 SSH 登录目标主机，并具备剧本所需的 sudo 权限。PIG 会先检查 `ansible-playbook` 和配置清单。

优先执行 Pigsty 目录下的 `deploy.yml`。旧发行包只有 `install.yml` 时执行后者。

`sty install` 和 `sty ins` 也是 `sty deploy` 的别名。

实际在 Pigsty 目录中运行 `ansible-playbook deploy.yml`（或回退剧本），不会传 `-i`。Ansible 按自己的配置选择清单。如果生成了其他文件，请在 `ansible.cfg` 中指定它，或手动执行剧本并用 `-i` 传入其绝对路径。

> [!WARNING]
> PIG 不会在部署前要求确认。执行前请核对 Ansible 实际读取的清单，确认其中的主机、网络配置和密码。

## sty list {#sty-list}

```bash
pig sty list      # 列出 v3.0.0 以来的 Pigsty 版本
pig sty list all  # 从 v1.0.0 开始列出版本
```

也可以直接指定起始版本。

## sty get {#sty-get}

```bash
pig sty get v4.0.0 -d /tmp  # 下载到 /tmp/pigsty-v4.0.0.tgz
```

`get` 只下载，不解压，适合把发行包转移到另一台控制节点。也可用 `-v, --version` 指定版本，默认下载目录是 `/tmp`。

---

[PIG v1.0.0](https://github.com/pgsty/pig/tree/dc8f34366373bd913182ecb71c6eee09ed589e92) · [同期手册](https://github.com/pgsty/pigsty.cc/blob/e5ed3e870e5392619273ab6ac693838e3e656184/content/docs/pig/sty.md)

已对照本版控制节点引导、生成配置清单和执行部署剧本的实现修订。
