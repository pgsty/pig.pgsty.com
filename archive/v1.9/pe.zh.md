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

exporter 需要已经安装并在运行。可以用 `pig ext add pg-exporter` 安装。

## 选择 exporter {#select-an-exporter}

默认连接 `http://127.0.0.1:9630`。要访问其他实例，用下面的参数：

| 参数 | 默认值 | 说明 |
|:---|:---|:---|
| `--host` | `127.0.0.1` | 主机名或 IPv4 地址 |
| `-p, --port` | `9630` | HTTP 端口 |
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

例如，采集端返回 `# HELP pg_up PostgreSQL is up`、`# TYPE pg_up gauge` 和样本 `pg_up 1` 时，`get` 显示这三行，`list` 只显示第一行。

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

连接失败时命令报错。服务器返回 HTTP 503 时，`stat` 和 `reload` 仍可输出响应正文并返回 0。监控脚本需要校验 HTTP 状态时，可运行 `curl -fsS http://127.0.0.1:9630/stat`。

使用 `pig pe list -o json` 时，`data.captured_output` 是包含 HELP 行的字符串。`get` 返回的样本同样保留 Prometheus 文本格式。

---

[PIG v1.9.0](https://github.com/pgsty/pig/tree/9eb5488847ea34827a74c9f8bb7b2dd3778f5190) · [同期中文 pg_exporter 专页](https://github.com/pgsty/pig.pgsty.com/blob/c2d435e7568a20f80bb02bad9d8c3ac99c8a428e/content/pe.zh.md)

据同期专页校订，已用本版命令核对指标筛选、重载和 HTTP 错误处理。
