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

使用日后运行 Ansible 的管理账号。本版 PIG 配套 Pigsty 4.4.0。下面安装的是 Pigsty 发行包，PIG 自身的安装见[安装说明](/zh/install/)。

```bash
pig sty init -v v4.4.0  # 将 Pigsty 4.4.0 解包到 ~/pigsty
pig sty boot            # 在控制节点上准备 Ansible
pig sty conf -g         # 生成 pigsty.yml 并替换示例密码
vi ~/pigsty/pigsty.yml  # 核对目标主机，检查并替换示例密码
```

核对清单后，在控制节点执行 `pig sty deploy`。剧本会立即修改目标主机。

## sty init {#sty-init}

下载 Pigsty 源码包并解压。不指定版本时，`init` 会查询仓库中最新的 Pigsty 发行版。

```bash
pig sty init -v v4.4.0                          # 固定 Pigsty 版本
pig sty init -v v4.4.0 -p ~/pigsty-lab -d /tmp  # 分别指定安装目录和下载目录
```

安装目录已存在时，`-f, --force` 允许覆盖包中同名文件，已有的 `pigsty.yml` 和 `files/pki/` 中的证书、密钥受保护。检测到有效的 Pro 许可证时，需要交互确认许可协议。

也可以直接把版本写在 `init` 后面。

`-m, --mirror` 选择 pigsty.cc 下载镜像。

## sty boot {#sty-boot}

在 Pigsty 目录中执行随发行包提供的 `bootstrap` 脚本，由它准备控制节点的 Ansible 环境。请使用能通过 sudo 配置系统软件包和仓库的管理账号。

```bash
pig sty boot -r china                # 选择中国区上游仓库
pig sty boot -k -p /var/tmp/pkg.tgz  # 指定离线包并保留现有仓库配置
```

`-r, --region`、`-p, --path`、`-k, --keep` 分别传为脚本的 `-r`、`-p`、`-k`。命令不接受位置参数。安装哪些软件包、如何展开离线仓库由该 Pigsty 发行包的脚本决定。脚本完成后，可用 `ansible-playbook --version` 检查控制节点。

`-m, --mirror` 选择 `china` 区域，与 `--region` 二选一。

## sty conf {#sty-conf}

从 Pigsty 目录的模板生成静态配置清单，默认模板是 `conf/meta.yml`。`-g` 将已知的示例密码替换为随机凭据。请使用部署账号执行，以便 Ansible 随后能读取生成文件。

```bash
pig sty conf -g                           # 生成含随机密码的 pigsty.yml
pig sty conf -c rich -g -v 17 -O lab.yml  # 为 PostgreSQL 17 单独生成配置清单
```

### 选择模板和输出文件 {#template-and-output-paths}

用 `-c, --conf MODE` 选择模板，原生配置不接受位置参数。模板名相对于 `conf/`，省略 `.yml`。需要使用发行包自带的 `configure` 脚本时加 `--raw`，行为由该脚本决定。

`-O, --output-file` 指定输出文件，可用相对于 Pigsty 目录的路径或绝对路径，默认写入 `pigsty.yml`。小写 `-o` 用于选择命令输出格式。

### 设置地址、密码与 PostgreSQL 主版本 {#structural-mutations}

```bash
pig sty conf -c meta --ip 10.0.0.10 -g  # 替换模板中的主 IP
```

`--ip` 接受一个 IPv4 地址，用来替换占位地址 `10.10.10.10`。要保留占位地址，用 `-s, --skip`。本机有多个候选地址时，`-n, --non-interactive` 会报错，需明确选定地址。

`-v, --version` 可选 PostgreSQL 14–18，也可显式指定 19 测试版。通用模板按指定主版本生成；固定内核或版本的模板可能保留原版本。`-p, --port` 指定 SSH 预检端口，`-x, --proxy` 将环境中的代理写入配置。

通用模板显式选择 PostgreSQL 19 时，PIG 会在支持的仓库列表中为 `pgsql` 加入 `beta` 模块。

`-r, --region` 选择仓库区域，`-m, --mirror` 等同于 `--region china`。 模板中已有区域设置时，请检查生成文件中的 `all.vars.region`。

### 预检与校验 {#preflight-and-validation}

部署前请查看操作系统、软件包、Ansible、SSH、sudo 和控制节点资源相关的预检警告。

PIG 在写入前解析渲染后的 YAML。文件内含生成的凭据，请检查并收紧文件权限。

### 查看配置结果 {#conf-structured-output}

`pig sty conf -g -o json` 会实际生成清单，并报告模板、输出路径和警告。`-g` 生成的密码保存在清单文件中。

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
pig sty get v4.4.0 -d /tmp  # 下载到 /tmp/pigsty-v4.4.0.tgz
```

`get` 只下载，不解压，适合把发行包转移到另一台控制节点。也可用 `-v, --version` 指定版本，默认下载目录是 `/tmp`。

`get` 和 `list` 均可加 `-m` 选择国内镜像。

## 设计记录 {#design-records}

- [原生 sty conf](/zh/design/native-sty-conf/)

---

[PIG v1.5.1](https://github.com/pgsty/pig/tree/aa98bcad69adfe670858772e0f1e60d869f4cd70) · [同期手册](https://github.com/pgsty/pigsty.cc/blob/33bf2befce88a042a4b0e34e56e9e71163c07c78/content/docs/pig/sty.md)

已对照本版控制节点引导、生成配置清单和执行部署剧本的实现修订。
