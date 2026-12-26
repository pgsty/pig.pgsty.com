---
title: "pig pe"
description: "在节点上查看 pg_exporter 采集到了哪些指标，并重载它的配置"
weight: 175
icon: fas fa-chart-line
categories: [参考]
tags: [postgres, cli]
---

`pig pe` 与节点上运行的 [pg_exporter](https://github.com/Vonng/pg_exporter) 打交道：确认某个指标到底有没有采上来，
看看当前配置会产出哪些指标族，或者改完采集器定义后让 exporter 重载配置，都不用再去记端口和接口路径。
完整命令名是 `pig pg_exporter`，别名为 `pe`、`pgexp`、`pgexporter`。

```bash
pig pe get                     # PostgreSQL 指标（以 pg_ 开头的指标）
pig pe list                    # 每个 pg_ 指标族一行
pig pe stat                    # exporter 自身的统计信息
pig pe reload                  # 重载 exporter 配置
```

exporter 需要已经安装并在运行。可以用 `pig install pg-exporter` 安装。

## 选择 exporter {#select-an-exporter}

默认连接 `http://127.0.0.1:9630`。要访问其他实例，用下面的参数：

| 参数 | 默认值 | 说明 |
|:---|:---|:---|
| `--host` | `127.0.0.1` | 只填主机名或 IP 地址。IPv6 可写作 `::1`、`[::1]` 或 `fe80::1%eth0` |
| `-p, --port` | `9630` | HTTP 端口，取值 1 至 65535。填 `0` 使用默认端口。 |
{.full-width}

```bash
pig pe --host pg-meta -p 9630 stat
pig pe --host 10.10.10.10 get
```

PIG 只走普通 HTTP，使用标准的 `/metrics`、`/stat`、`/reload` 路径。需要 HTTPS、认证、客户端证书或自定义路径时，
请改用 `curl` 等 HTTP 客户端。

## pe get {#pe-get}

读取 `/metrics`，打印名称以 `pg_` 开头的样本及其 `HELP`、`TYPE` 行。

```bash
pig pe get
pig pe --host pg-meta get
```

进程与运行时指标不以 `pg_` 开头，要看完整内容就直接读接口：

```bash
curl -fsS http://127.0.0.1:9630/metrics
```

## pe list {#pe-list}

读取 `/metrics`，每个 `pg_` 指标族打印一行 `HELP`。列表反映的是 exporter 当前配置中启用的采集器。

```bash
pig pe list
```

## pe stat {#pe-stat}

读取 `/stat`，打印 exporter 自身的统计信息。具体格式取决于所装的 pg_exporter 版本。

```bash
pig pe stat
```

## pe reload {#pe-reload}

通过 `/reload` 让 exporter 重新加载配置，例如在修改采集器定义之后。

```bash
pig pe reload
```

## 输出与错误 {#output-and-errors}

`-o json`、`-o json-pretty` 和 `-o yaml` 把非空结果写入 [`data.captured_output`](/zh/cmd/#automation)。
`get` 和 `list` 保留完整的筛选结果，行内容沿用 Prometheus 文本格式。空响应可以省略这个字段。

主机名或端口无效时，PIG 在发起请求前以 2 退出。连接或读取失败、超时、HTTP 4xx 或 5xx 时，命令以 1 退出。
连接和等待响应头各有 30 秒时限。需要限制整个采集耗时的脚本，请另设总超时。
