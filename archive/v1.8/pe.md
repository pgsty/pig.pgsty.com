---
title: "pig pe"
description: "Check what pg_exporter is collecting on a node, and reload its configuration"
weight: 175
icon: fas fa-chart-line
categories: [Reference]
tags: [postgres, cli]
---

`pig pe` talks to the [pg_exporter](https://github.com/Vonng/pg_exporter) running on a node. Use it
to check whether a metric is actually being collected, see which metric families the current
configuration produces, or reload the exporter after editing a collector, without remembering its
port or endpoint paths. The full command name is `pig pg_exporter`; the aliases are `pe`, `pgexp`,
and `pgexporter`.

```bash
pig pe get                     # PostgreSQL metrics (names starting with pg_)
pig pe list                    # one line per pg_ metric family
pig pe stat                    # exporter's own statistics
pig pe reload                  # reload the exporter configuration
```

The exporter must already be installed and running. Install it with `pig ext add pg-exporter`.

## Select an exporter {#select-an-exporter}

By default PIG connects to `http://127.0.0.1:9630`. Point it at another instance with these options:

| Option | Default | Description |
|:---|:---|:---|
| `--host` | `127.0.0.1` | Host name or IPv4 address |
| `-p, --port` | `9630` | HTTP port |
{.full-width}

```bash
pig pe --host pg-meta -p 9630 stat
pig pe --host 10.10.10.10 get
```

PIG uses plain HTTP and the standard `/metrics`, `/stat`, and `/reload` paths. For HTTPS,
authentication, client certificates, or a custom path, use `curl` or another HTTP client.

## pe get {#pe-get}

Read `/metrics` and print the samples whose names start with `pg_`, with their `HELP` and `TYPE`
lines.

```bash
pig pe get
pig pe --host pg-meta get
```

To include process and runtime metrics, which do not start with `pg_`, read the endpoint directly:

```bash
curl -fsS http://127.0.0.1:9630/metrics
```

## pe list {#pe-list}

Read `/metrics` and print one `HELP` line for each `pg_` metric family. The list reflects the
collectors enabled in the exporter's current configuration.

```bash
pig pe list
```

For an exporter that returns `# HELP pg_up PostgreSQL is up`, `# TYPE pg_up gauge`, and `pg_up 1`, `get` prints all three lines. `list` prints just the HELP line.

## pe stat {#pe-stat}

Read `/stat` and print the exporter's own statistics. The format depends on the installed
pg_exporter version.

```bash
pig pe stat
```

## pe reload {#pe-reload}

Ask the exporter to reload its configuration through `/reload`, for example after editing a
collector definition.

```bash
pig pe reload
```

## Output and errors {#output-and-errors}

A connection failure returns an error. On an HTTP 503, `stat` and `reload` can print the response body and exit 0. To check the HTTP status in monitoring scripts, use `curl -fsS http://127.0.0.1:9630/stat`.

With `pig pe list -o json`, `data.captured_output` is a string containing the HELP lines. Samples returned by `get` likewise keep their Prometheus text format.

---

[PIG v1.8.1](https://github.com/pgsty/pig/tree/1c6f52401accc8ad6d7e8ab51248895632d7629b) · [Original English pg_exporter reference](https://github.com/pgsty/pig.pgsty.com/blob/75050c0c7e94499191856b359fa17caccf5e3a58/content/pe.md)

Revised from the dedicated reference. Metric filtering, reload, and HTTP error handling were checked with this release.
