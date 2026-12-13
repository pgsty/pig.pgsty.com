---
title: "pig sty"
description: "在控制节点上安装 Pigsty：下载、准备 Ansible、生成配置并执行部署"
weight: 150
icon: fas fa-server
categories: [参考]
tags: [sty]
---

在控制节点上运行 `pig sty`，也可简写为 `pig s`，或写作 `pig pigsty`。先准备 Pigsty 发行包和 Ansible 环境，再生成配置清单 `pigsty.yml`，最后向清单中声明的主机部署。

部署完成后，可用 `sty grafana` 导入或导出监控仪表盘。

## 安装 Pigsty {#quick-start}

使用日后运行 Ansible 的管理账号。本版 PIG 配套 Pigsty 4.5.0。下面安装的是 Pigsty 发行包，PIG 自身的安装见[安装说明](/zh/install/)。

```bash
pig sty init -v v4.5.0  # 将 Pigsty 4.5.0 解包到 ~/pigsty
pig sty boot            # 在控制节点上准备 Ansible
pig sty conf -g         # 生成 pigsty.yml 并替换示例密码
pig inventory edit      # 检查主机地址、凭据和部署范围
pig inventory validate  # 校验配置清单
```

核对清单后，在控制节点执行 `pig sty deploy`。剧本会立即修改目标主机。

## sty init {#sty-init}

下载 Pigsty 源码包并解压。不指定版本时，`init` 会查询仓库中最新的 Pigsty 发行版。

```bash
pig sty init -v v4.5.0                          # 固定 Pigsty 版本
pig sty init -v v4.5.0 -p ~/pigsty-lab -d /tmp  # 分别指定安装目录和下载目录
```

版本可以写成一个位置参数，也可以用 `-v, --version` 指定，两者互斥。`--path` 指定安装目录，`--dir` 指定下载目录。`-f, --force` 先在暂存副本上覆盖发行包中的文件，再替换目录；已有的 `pigsty.yml`、`files/pki/` 及包外文件会保留。安装 Pigsty Pro 须同意许可协议，无人值守时用 `--accept-eula`。

`-m, --mirror` 选择 pigsty.cc 下载镜像。

## sty boot {#sty-boot}

一台新的控制节点通常还跑不了 Pigsty 剧本：没装 Ansible，软件仓库可能连不上，离线软件包也还是个压缩包。
boot 一步把这些处理好。

```bash
pig sty boot                         # 在线模式，自动判断区域
pig sty boot -m                      # 使用中国区镜像（等同 -r china）
pig sty boot -p /path/to/pkg.tgz     # 使用离线软件包
pig sty boot -p https://host/pkg.tgz # 先下载离线软件包再使用
pig sty boot -k                      # 保留现有仓库配置
```

| 参数 | 说明 |
|:---|:---|
| `-r`, `--region` | 仓库区域，如 `default`、`china`、`europe` |
| `-m`, `--mirror` | 等同 `--region china`，不能与 `--region` 同时使用 |
| `-p`, `--path` | 离线软件包，本地文件或 HTTP(S) 地址 |
| `-k`, `--keep` | 保留现有仓库配置，不做替换 |
{.full-width}

不必用 `sudo` 执行 boot。某一步需要 root 时，PIG 会通过 `sudo` 重新执行自身一次；设置
`PIG_NO_SUDO=1` 可以关掉这一行为。

### boot 做了什么 {#bootstrap-stages}

1. 在 Debian 12/13 上检查并尝试修复 `en_US.UTF-8` locale，缺了它 Ansible 无法启动。
1. 检查 Ansible 能否运行，以及其 Python 环境是否具备 `yaml`、`jmespath` 和 `cryptography`（或 `OpenSSL`）。
1. 如果指定或发现了离线软件包，准备好离线仓库。Ansible 不可用时，从离线仓库或在线仓库安装它。
1. 为当前用户配置到 `127.0.0.1` 的免密 SSH；`~/pigsty` 不存在时顺带初始化。

Ansible 装不上或无法运行时命令失败。最后一步（SSH、locale、`~/pigsty`）出问题只给出警告，留给你手工处理。

### 在线与离线 {#source-selection-and-modes}

未指定 `--path` 时，boot 查找 `/tmp/pkg.tgz`。自动发现的包必须是普通文件，属主为 root 或发起 sudo 的用户，组和其他用户均不可写。遇到不安全的候选包会给出警告。显式指定的路径或 URL 无效则执行失败。

`/www/pigsty` 已有完整仓库时直接复用，不重复解包。即使控制节点已经能运行 Ansible，boot 也会准备选中的离线仓库。离线安装使用 `pigsty-local`，在线安装配置 `node` 和 `pigsty` 仓库模块。

在线配置时会准备 Pigsty 签名密钥。隐式选择的密钥准备失败会给出警告，显式配置的签名密钥则必须可用。

### 仓库替换与回滚 {#repository-replacement-and-recovery}

boot 默认先备份控制节点上的仓库配置，再写入新配置。仓库配置或软件包安装失败时，会恢复备份并报告恢复结果。
如果现有仓库由其他工具管理、不能改动，使用 `-k`。

### 查看引导结果 {#boot-structured-output}

`pig sty boot -o json` 返回 `pig.sty.boot/v2`，包含 Ansible、仓库、SSH 与 Pigsty 目录的处理结果。`ready` 表示 Ansible 已可用且没有离线来源，`offline` 表示使用本地仓库，`online` 表示配置了区域仓库，`existing` 表示 `--keep` 模式回退到了原有仓库。

## sty conf {#sty-conf}

从 Pigsty 目录的模板生成静态配置清单，默认模板是 `conf/meta.yml`。`-g` 将已知的示例密码替换为随机凭据。请使用部署账号执行，以便 Ansible 随后能读取生成文件。

```bash
pig sty conf -g                        # 生成含随机密码的 pigsty.yml
pig sty conf rich -g -v 17 -O lab.yml  # 为 PostgreSQL 17 单独生成配置清单
```

### 选择模板和输出文件 {#template-and-output-paths}

模板名作为一个位置参数传入，也可用 `-c, --conf MODE`。子目录内的模板须给出相对 `conf/` 的路径，例如 `ha/full` 对应 `conf/ha/full.yml`。请按实际安装的 Pigsty 发行包选择模板。

`-O, --output-file` 指定输出文件，可用相对于 Pigsty 目录的路径或绝对路径，默认写入 `pigsty.yml`。小写 `-o` 用于选择命令输出格式。

### 设置地址、密码与 PostgreSQL 主版本 {#structural-mutations}

```bash
pig sty conf ha/trio --ip 10.0.0.10,10.0.0.11,10.0.0.12 -g  # 按顺序替换模板中的三个地址
pig sty conf --domain infra.example.com -g                  # 替换模板中的域名
```

`--ip` 接受最多十个互不相同的 IPv4 地址，按顺序替换 `10.10.10.10` 至 `10.10.10.19`。`--domain` 替换模板中的 `i.pigsty` 域名。构建模板跳过 IP 替换和控制节点 SSH/sudo 检查。

`-v, --version` 可选 PostgreSQL 14–18，也可显式指定 19 测试版。通用模板按指定主版本生成；固定内核或版本的模板可能保留原版本。`-p, --port` 指定 SSH 预检端口，`-x, --proxy` 将环境中的代理写入配置。

通用模板显式选择 PostgreSQL 19 时，PIG 会在支持的仓库列表中为 `pgsql` 加入 `beta` 模块。

`-r, --region` 选择仓库区域，`-m, --mirror` 等同于 `--region china`。 模板中已有区域设置时，请检查生成文件中的 `all.vars.region`。

`-s, --skip` 保留占位 IP 并跳过管理员 SSH/sudo 预检，与 `--ip` 互斥。`-n, --non-interactive` 要求本机候选地址明确，或用 `--ip` 直接给出。

### 预检与校验 {#preflight-and-validation}

部署前请查看操作系统、软件包、Ansible、SSH、sudo 和控制节点资源相关的预检警告。

生成的完整清单须通过 Pigsty 校验；若装有 `ansible-inventory`，还会调用它解析。校验成功后原子写入文件，权限为 `0600`。

### 查看配置结果 {#conf-structured-output}

`pig sty conf -g -o json` 会实际生成清单，并返回 `pig.sty.configure/v1`，其中包含模板、输出路径和警告。`-g` 生成的密码保存在清单文件中。

## sty deploy {#sty-deploy}

```bash
pig sty deploy  # 执行部署剧本
```

以 Pigsty 管理用户执行。该账号须能通过 SSH 登录目标主机，并具备剧本所需的 sudo 权限。PIG 会先检查 `ansible-playbook` 和配置清单。

优先执行 Pigsty 目录下的 `deploy.yml`。旧发行包只有 `install.yml` 时执行后者。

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
pig sty get v4.5.0 -d /tmp  # 下载到 /tmp/pigsty-v4.5.0.tgz
```

`get` 只下载，不解压，适合把发行包转移到另一台控制节点。也可用 `-v, --version` 指定版本，默认下载目录是 `/tmp`。

`get` 和 `list` 均可加 `-m` 选择国内镜像。

## sty grafana {#sty-grafana}

Pigsty 的监控仪表盘是 `~/pigsty/files/grafana` 下的 JSON 文件。`sty grafana`（别名 `gf`）通过 HTTP API
在这个目录和运行中的 Grafana 之间同步：新装好或改了文件之后导入，在界面上改了仪表盘之后导出。

```bash
pig sty grafana info             # 检查健康状态和凭据
pig sty grafana init             # 导入全部仪表盘，再设置 Pigsty 首页
pig sty grafana load pgsql       # 导入一个目录（或一个 JSON 文件）
pig sty grafana dump             # 把远端仪表盘全部导出到本地文件
pig sty grafana list             # 列出远端仪表盘
pig sty grafana clean --dry-run  # 预览 clean 会删除哪些仪表盘
pig sty grafana lang zh-Hans     # 设置组织与当前用户的界面语言
pig sty grafana style dark       # dark、light 或 auto
```

### 子命令 {#select-the-operation-scope}

可选的 `PATH` 可以是整个仪表盘目录、其中一个子目录，或者一个 JSON 文件，默认是 `<PIGSTY_HOME>/files/grafana`。

| 命令 | 作用 |
|:---|:---|
| `info` | 检查 Grafana 健康状态；有凭据时，还会报告组织、仪表盘数量与偏好设置 |
| `list` | 列出当前组织的所有仪表盘 |
| `load [PATH]` | 按本地文件创建或更新仪表盘，远端其他仪表盘保持不变 |
| `boot` | 把组织改名为 Pigsty，收藏 `pigsty` 仪表盘并设为首页 |
| `init [PATH]` | 对整个目录执行 `load`，再执行 `boot`；有任何导入失败就跳过 boot |
| `dump [PATH]` | 把远端仪表盘导出到本地文件；`-d DIR` 把全部仪表盘导出到别的目录。不会删除本地文件 |
| `clean [PATH]` | 删除本地文件中声明的那些远端仪表盘 |
| `lang LANG` / `style MODE` | 为组织和当前用户设置界面语言或主题 |
{.full-width}

> [!WARNING]
> `clean` 会删除 Grafana 里的仪表盘。默认只删除所选本地文件中出现的 UID；`clean --all` 会删除组织内的
> 全部仪表盘和目录，包括你手工创建的。先用 `--dry-run` 看清范围；执行时会要求确认，脚本中用 `--yes`。

`init` 只接受仪表盘根目录，单个目录或文件用 `load`。`dump` 的 `-d, --dir DIR` 与位置路径互斥。`clean` 的预览与执行分两次运行。

```bash
pig sty grafana boot                   # 将已有的 pigsty 仪表盘设为首页
pig sty grafana clean pgsql --dry-run  # 按本地 pgsql 目录预览将被删除的 UID
```

### 连接与凭据 {#grafana-credentials}

每一项取第一个有值的来源：

| 设置 | 参数 | 环境变量 | 配置清单（`all.vars`） | 默认值 |
|:---|:---|:---|:---|:---|
| 地址 | `--endpoint` | `GRAFANA_ENDPOINT` | `grafana_endpoint` | `http://i.pigsty/ui` |
| 用户 | `--username` | `GRAFANA_USERNAME` | `grafana_admin_username` | `admin` |
| 密码 | `--password-file` 或 `--password` | `GRAFANA_PASSWORD` | `grafana_admin_password` | 无 |
{.full-width .wide .expand}

在 Pigsty 控制节点上通常什么参数都不用加，密码直接取自 `pigsty.yml`。需要显式传密码时优先用
`--password-file`，该文件必须只有属主可读。`--password` 传入的值会出现在进程列表中，其他用户可见，
还会留在 shell 历史里。

客户端会校验 TLS 证书，不跟随重定向，并限制请求时长和响应大小。

### 仪表盘格式 {#legacy-dashboards-and-schema-v2-resources}

`load` 同时接受经典仪表盘 JSON 和 Grafana schema v2 资源（`apiVersion: dashboard.grafana.app/v2`）。
两种格式下，文件名去掉 `.json` 都必须等于仪表盘 UID（经典格式取 `uid`，v2 取 `metadata.name`）；
仪表盘最多放在一层子目录里，目录名即 Grafana 目录的 UID。

`dump` 默认写出经典 JSON；本地已有同名的 v2 格式文件时，导出 v2 资源。不支持其他
`dashboard.grafana.app` 版本。

## 设计记录 {#design-records}

- [原生 sty boot](/zh/design/native-sty-boot/)
- [原生 sty conf](/zh/design/native-sty-conf/)
- [原生 Grafana 管理](/zh/design/native-grafana-management/)
- [复用 Pigsty 已经拥有的 CMDB](/zh/design/existing-cmdb-boundary/)

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [同期手册](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/sty.zh.md)

已对照本版控制节点引导、生成配置清单和执行部署剧本的实现修订。
