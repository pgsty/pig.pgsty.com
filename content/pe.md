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

The exporter must already be installed and running. Install it with `pig install pg-exporter`.

## Select an exporter {#select-an-exporter}

By default PIG connects to `http://127.0.0.1:9630`. Point it at another instance with these options:

| Option | Default | Description |
|:---|:---|:---|
| `--host` | `127.0.0.1` | Hostname or IP address only. IPv6 examples include `::1`, `[::1]`, and `fe80::1%eth0` |
| `-p, --port` | `9630` | HTTP port from 1 to 65535. Use `0` to select the default. |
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

With `-o json`, `-o json-pretty`, or `-o yaml`, read the response from [`data.captured_output`](/cmd/#automation).
For `get` and `list`, this field holds all matching lines in Prometheus text format. An empty response may omit it.

An invalid host or port exits 2 before the request. Connection and read failures, timeouts, and HTTP 4xx or 5xx responses exit 1.
Connection setup and the wait for response headers each have a 30-second timeout. Set an overall deadline in the calling script if the scrape must finish within a fixed time.
