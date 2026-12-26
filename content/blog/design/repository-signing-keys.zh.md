---
title: "为仓库定义绑定发布方签名公钥"
linkTitle: "仓库签名公钥"
date: 2026-12-02
lastmod: 2026-12-26
description: "按发布方限定 APT 信任范围，启用 RPM 原生校验，并把经过复核的公钥随 PIG 一起交付。"
tags: [repo, catalog]
weight: 93
authors: [Vonng]
draft: false
---

> **决策日期：** 2026-12-02<br>
> **状态：** 已随 [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0) 发布。<br>
> **Kubernetes 证书续期** 已于 2026-12-26 随 [v1.15.0](/zh/release/pig-1.15.0/) 发布。<br>
> **当前参考：** [仓库签名密钥](/zh/repo/#repo-key)<br>
> **范围：** 在线仓库目录、公钥管理与已有仓库定义的迁移。

## 决策 {#decision}

目录里的每个签名仓库声明一个发布方公钥组。PIG 按主机平台选取公钥，准备好所需文件，再写入包管理器的校验配置。
所选仓库缺少公钥，或与已启用的 APT 源存在信任冲突时，PIG 在移动仓库文件前报错。用户沿用 `pig repo add pgsql -u`。

## 背景 {#context}

[此前的设计](/zh/design/automatic-pigsty-repo-key/)会准备 Pigsty 自己的公钥，安装失败时允许继续配置仓库。
[v1.11.0](/zh/release/pig-1.11.0/) 加入了 APT 源冲突处理，为相同 URI 和 suite 的条目沿用原有信任选项。
因此旧源里的 `trusted=yes` 也可能进入新配置。[已发布的实现](https://github.com/pgsty/pig/blob/v1.11.0/cli/repo/apt_trust.go)

一个模块可能包含好几个发布方，一台镜像服务器也可以代理多个上游。即便都是 PGDG 的 RPM，EL 7 与后续版本、
x86_64 与 AArch64 也可能使用不同公钥。仓库元数据需要标识具体签名方。[PGDG 公钥目录](https://download.postgresql.org/pub/repos/yum/keys/)

## 备选方案 {#alternatives}

在添加仓库时向镜像下载公钥，会让同一镜像同时提供软件包和信任依据。把第三方密钥全部导入 APT 的全局信任库，又会扩大每把密钥的授权范围。
随 PIG 发布公钥后，主机可以离线完成密钥配置，维护者也可以在 Git 中审查每次变更。系统归档密钥环由发行版维护。[APT 软件源选项](https://manpages.debian.org/bookworm/apt/sources.list.5.en.html)

## 行为契约 {#contract}

- `cli/repo/assets/repo.yml` 里的仓库通过 `key` 选取公钥组。`cli/repo/assets/keys.json` 记录证书标识、上游地址和完整主密钥指纹。
  需要区分版本和架构时，在清单里声明匹配条件。一个组可以包含多份证书。
- APT 用 `signed-by` 指定系统密钥环或 `/etc/apt/keyrings/pig/` 下的 ASCII 公钥。EL 的 `gpgkey` 指向
  `/etc/pki/rpm-gpg/pig/` 下的文件，默认校验软件包签名。RPM 的包签名信任库是全局共享的，仓库元数据则分别使用原生密钥环。
  显式配置 `gpgkey` 时，由包管理器按校验用途将公钥导入相应的密钥库。[DNF 配置参考](https://dnf.readthedocs.io/en/latest/conf_ref.html)
- EL 上的 TimescaleDB 对元数据签名，包摘要由已签名的元数据提供。GitLab 分别提供元数据与包签名公钥，PIG 开启两项校验。
  首次刷新元数据时，PIG 核对生成的仓库段和本地公钥文件，再限定仓库范围，让 DNF 或 Yum 自动导入相应的元数据公钥。
  随后的全机刷新沿用管理员的原生确认策略。[TimescaleDB 配置](https://packagecloud.io/install/repositories/timescale/timescaledb/config_file.repo?os=el&dist=9)、[GitLab 签名说明](https://docs.gitlab.com/omnibus/update/package_signatures/)
- 重新添加模块时，其旧信任选项随文件一起更新。对于 URI 和 suite 相同的 APT Release，所选模块与保留的活动源必须使用相同的信任选项。
  追加同一内置发行版归档时，沿用已有源对同一密钥环的路径写法，或旧源使用的默认信任库。第三方发布方各自使用限定的公钥。
  检查会跳过已禁用的 Deb822 条目，报错会指出冲突文件。`repo set` 在替换前备份仓库定义，包管理器刷新返回错误时恢复。
  PIG 执行 `apt-get update`，由主机的 APT 配置决定哪些错误会导致刷新失败。
- 离线包仓库明确保留无签名模式。旧目录可按仓库名和默认上游 URL 继承内置策略（包含旧缓存目录中保留的 PGDG 历史条目），显式关闭校验的条目除外。
  选中的条目若同时声明内置公钥和免签选项，PIG 报错。私有发布方可通过原生配置显式指定公钥，APT 的 `signed-by` 同时支持绝对路径密钥环文件和 40 位十六进制 OpenPGP 指纹（含末尾 `!` 子钥限定）。
  选中的仓库若引用当前平台无法识别的公钥，PIG 在安装公钥或改动仓库文件前报错。其余模块仍可单独使用。

## 影响与维护 {#impact}

PIG 打包 37 份 ASCII 公钥文件，另有两个条目引用系统密钥环。所有内置在线仓库定义均可在配置时就地准备公钥。
其余两条 `pigsty-local` 定义用于离线包或内网仓库。

维护者运行 `python3 bin/repo-keys.py` 可离线检查全部证书。`python3 bin/repo-keys.py --refresh pgdg-apt` 会从登记的上游
刷新一份证书。若主密钥指纹发生变化，应另行核实发布方公告，评审后再修改清单。相同主密钥续期时，指纹可以保持不变，证书内容仍会更新。
检查工具提前 45 天提示主密钥和签名子密钥到期，也会列出已过期或已吊销的签名子密钥。每份证书须至少有一把可用于签名的密钥。
用户重新添加仓库即可原子替换托管文件。若 Pigsty 自身的证书内容变更，还需更新安装指南中供首次安装使用的公共参数 `pigsty_key_sha256`。

`repo reload` 更新仓库定义。新增信任根随 PIG 版本发布，发版工作流同步执行 `python3 bin/repo-keys.py`。轮换期间，同一组可同时配置两把已授权的公钥。
撤下目录中的旧公钥引用后，RPM 数据库里已导入的公钥仍然存在。需要撤销时，还应按发布方的说明从原生密钥库移除。

## 验证 {#verification}

在源码提交 `9e97e89d4928aa5eba51af4eb2504286f39858dc` 上可运行 `python3 bin/repo-keys.py`、`go test ./...` 和 `go vet ./...`。
目录测试覆盖 10 个发行版版本与两种架构的组合，逐条检查当前平台可用仓库的签名配置。

通过公钥服务器取回证书时，以发布方公布的完整指纹确认身份。CentOS 公布了 CentOS 7 和 SCLo 的指纹，
Launchpad 为每个 PPA 公布其签名指纹，Groonga 则在官方 release RPM 中附带签名证书。
[CentOS 指纹](https://www.centos.org/keys/)、[Groonga PPA](https://api.launchpad.net/1.0/~groonga/+archive/ubuntu/ppa)、[HAProxy PPA](https://api.launchpad.net/1.0/~vbernat/+archive/ubuntu/haproxy-3.2)、[Groonga release RPM](https://packages.groonga.org/almalinux/9/)

2026-12-02 核对的线上 `repo.yml` 含 77 条定义，全部匹配内置上游。在断网的 Debian 12 容器中加载这份目录，
运行 `pig repo add pgsql -m`，旧的 `trusted=yes` 条目成功迁移为两份各自限定公钥的源定义。
当天还用 `gpgv` 和各发布方独立的密钥环验证了 20 份上游 APT Release 签名，覆盖两个 Ubuntu PPA。

Linux 验收使用 `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath` 构建的程序。在临时 Debian 12、Debian 13、Ubuntu 24
容器里执行 `pig repo add pgsql -u --region default`，均能刷新 Pigsty 和 PGDG 索引。在 Rocky 9 上，DNF 验证了 ClickHouse
元数据，并完成一次带签名的 Pigsty RPM 安装。另用隔离的 RPM 数据库验签了 6 个 Pigsty 和 PGDG 包。
在 Debian 12 上修改一份此前已验证的 InRelease 后，APT 报 `BADSIG`。当时的原型使用 APT 严格错误模式，`pig repo set` 恢复了原来的源文件。
其他平台和镜像组合由目录配置测试覆盖。

在源码提交 `77eadd0ea709ad3a7bc4963b03c32d08724b5d87` 上可运行
`go test ./cli/repo -run 'Test(APTTrust|UnknownSigningKey|NewManagerUsesNativeAPTUpdate)'`。
在 Debian 13 上，同一个回环地址的仓库不可达时，原生 `apt-get update` 默认告警并返回 0，主机将
`APT::Update::Error-Mode` 设为 `any` 后返回 100。PIG 遵循两种结果，替换失败时恢复了原文件。
目录中另一个模块引用未知公钥时，添加 `local` 成功，选中该模块则在安装公钥和备份前报错。
对于信任选项冲突的 Deb822 源，`Enabled: yes` 触发报错，`no`、`false`、`0` 和 `off` 均跳过该源。

在提交 `e268d573123af62d4f3d8661505c0e925b5d3765` 上用
`CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -mod=readonly -trimpath` 构建。
保留原厂软件源，依次执行 `pig repo add --region default` 和 `apt-get indextargets`，
在 Debian 11–13、Ubuntu 22.04、24.04、26.04 上均成功。Debian 12 同时验证了传统单行配置和 Deb822 配置。
在 AlmaLinux 9 上，自定义仓库只开启元数据验签时，DNF 用指定公钥验证了 ClickHouse 索引，RPM 包签名库没有新增公钥。
换成不可用仓库后，PIG 恢复了原仓库定义，包签名库也与操作前一致。

2026-12-04 核对了 37 份内嵌证书。用临时本地软件源的签名子钥签发 InRelease 后，分别用 PIG 生成和手写的源文件执行 `apt-get update`。Debian 12（APT 2.6.2）与 Debian 13（APT 3.0.4）都接受主钥家族指纹，并拒绝无关指纹。在这组样例里，精确子钥指纹加 `!` 在 Debian 12 通过，在 Debian 13 被拒绝，两种源文件的结果一致。另用 `apt-get indextargets` 检查预览语法，相同 URI 和 suite 的签名项顺序冲突时，PIG 在写文件之前报错。 [317b541](https://github.com/pgsty/pig/commit/317b541ba578d1d3041d6992cfcc3edc09501688)

2026-12-26 核对了上游 [DEB 公钥](https://pkgs.k8s.io/core:/stable:/v1.36/deb/Release.key) 和 [RPM 公钥](https://pkgs.k8s.io/core:/stable:/v1.36/rpm/repodata/repomd.xml.key)。v1.36 和 v1.38 的上游与中科大镜像公钥一致，八份仓库元数据均通过验签。在 EL 8、EL 9 和 Debian 13 的两种架构上重新添加 `kube` 后，旧的托管证书均被替换。

## 当前状态 {#status}

续期证书的主指纹仍为 `DE15B14486CD377B9E876E1A234654DA9A296436`，到期日从 2026-12-29 延至 2029-02-22。`kube` 模块沿用 v1.36，与 Pigsty 的仓库定义一致。切换 Kubernetes 次版本需要单独制定[升级计划](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/)。

签名密钥的交付范围和升级步骤见 [v1.12.0 发布注记](/zh/release/pig-1.12.0/#repositories)。
