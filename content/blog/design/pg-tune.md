---
title: "The 70% Tuner: Defining the Boundary of pig pg tune"
linkTitle: "The 70% Tuner"
date: 2026-03-21
lastmod: 2026-12-26
description: "How pig pg tune calculates initial PostgreSQL parameters from hardware and workload inputs."
tags: [postgres]
weight: 20
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-03-21<br>
> **Status:** Parameter generation shipped in [pig v1.3.2](/release/pig-1.3.2/) after implementation on 2026-03-23. The 2026-12-19 hardware detection revision shipped in [v1.15.0](/release/pig-1.15.0/).<br>
> **Fallback major** Released in [v1.15.0](/release/pig-1.15.0/) on 2026-12-26.<br>
> **Current reference:** [`pig pg tune`](/pg/#pg-tune)<br>
> **Scope:** Generate a starting configuration from hardware, PostgreSQL version, and workload profile.

## Decision {#decision}

`pig pg tune` calculates core PostgreSQL parameters and prints them for review. It detects CPU,
memory, and disk capacity, accepts explicit overrides, and applies a selected workload profile.
Text output displays the generated parameters; JSON and YAML output include the inputs and parameters.
Review the values and select the settings to apply through your configuration system.

The original “70% tuner” name describes a practical starting point. It is not a measured accuracy score.

## Context {#context}

A fresh installation needs an initial configuration before workload measurements are available.
One static configuration cannot fit both a small development machine and a large database server.
Hardware-based formulas provide a repeatable baseline that the operator can inspect and adjust.

## Alternatives considered {#alternatives}

- **Ship one fixed configuration.** Memory and parallelism settings need to scale with the host.
- **Build an adaptive tuner.** This would require workload data, experiments, and a feedback loop.
- **Apply settings automatically.** The operator needs to review the generated values and choose
  how to deploy them through the existing configuration workflow.
- **Calculate every PostgreSQL parameter.** Replication, security, and availability settings also
  depend on requirements that hardware detection cannot determine.

## Contract {#contract}

- Use the detected hardware or the operator's explicit CPU, memory, and disk values.
- Read total memory from `MemTotal` on Linux and `hw.memsize` on macOS. Keep any positive reading.
  If detection fails, warn on stderr and estimate 2 GiB per CPU using the resolved CPU count.
- Read the total filesystem capacity with `statfs`. On Linux, count blocks in `f_frsize` units
  when available and fall back to `f_bsize`. On macOS, use `f_bsize`. Walk up to the nearest
  existing parent only when the data directory is missing. Warn and round a positive capacity below 1 GiB up to 1 GiB.
  If detection fails or reports zero capacity, warn and use 40 GiB.
- Select formulas through `oltp`, `olap`, `tiny`, or `crit`.
- Produce the same parameters for the same resolved inputs and PostgreSQL version.
- Include the resolved profile, hardware, and PostgreSQL version in structured results.
- Print text parameters in a stable order and identify the SSD assumption in the header.
- Validate input ranges and omit parameters unavailable or removed in the selected PostgreSQL version (for example, `io_workers` is emitted only for PostgreSQL 18 and omitted on PostgreSQL 19+, where dynamic `io_min_workers` / `io_max_workers` defaults apply).
- With no explicit version and no local installation, use PG 18 on EL 8 and PG 19 on the other supported platforms. A detected installation keeps its own major.
- Leave configuration files and the running server unchanged.

## Consequences {#impact}

Operators can use the output for a new installation or initial sizing. Review the values, apply
them through the configuration system in use, then measure the workload. Query concurrency,
checkpoint behavior, storage latency, and replication requirements guide later adjustments.

## Verification and evolution {#verification}

The initial implementation is
[`60eecfe`](https://github.com/pgsty/pig/commit/60eecfe045449e72d80986a0357fbe24b9e71f00).
The [v1.3.2 release](/release/pig-1.3.2/) introduced parameter generation.
The [current implementation](https://github.com/pgsty/pig/blob/v1.9.0/cli/postgres/tune_result.go)
returns a result for rendering. Tests in
[`tune_test.go`](https://github.com/pgsty/pig/blob/v1.9.0/cli/postgres/tune_test.go)
cover workload formulas, resource limits, overrides, and version-dependent parameters.
During the [PostgreSQL 19 lifecycle update](/design/postgresql-19-lifecycle/), `io_workers` gating
was narrowed from `>= 18` to `== 18` and the original fallback was set to `18`.

The [earlier memory probe](https://github.com/pgsty/pig/blob/118ae1b109c20f303a40cf3972a2d5db00d1c172/cli/postgres/tune.go#L230-L278)
only read Linux procfs. On macOS every host fell back to 1 GiB, regardless of CPU count.
The [disk probe](https://github.com/pgsty/pig/blob/118ae1b109c20f303a40cf3972a2d5db00d1c172/cli/postgres/filesystem.go#L33-L97)
mistook the extra inode columns in macOS `df -k` output for a layout with a filesystem type.
It sized WAL from used space, so the recommendation changed as the disk filled.

Local checks on 2026-12-19 verified the hardware detection changes in
[`2fef077`](https://github.com/pgsty/pig/commit/2fef077f6132f9f2c6dab1c8251b82e76eae7872).
On an 18-CPU Mac with 128 GiB, `pig pg tune -o json` reported `131072` in `data.hardware.mem_mb`.
On Linux, the same command matched `MemTotal` and followed the data directory across mount points.
With `/proc/meminfo` unavailable, `pig pg tune -c 18 -o json` reported `36864` and warned on stderr.
On a Linux FUSE test volume with 4 KiB fragments and a 1 MiB preferred I/O size,
`pig pg tune -D /virtual -v 19 -o json` reported the correct 20 GiB. Using the I/O size
would have inflated the capacity to 5120 GiB and raised `max_wal_size` from 4 to 400 GiB.

## Current status {#status}

On 2026-12-26, `pig pg tune -o json` without a local installation reported `data.pg_version` 18 on EL 8 and 19 on EL 9 and Debian 13, on both amd64 and arm64.

Parameter generation shipped in [pig v1.3.2](/release/pig-1.3.2/).
The 2026-12-19 changes to memory and disk detection passed local tests on macOS and Linux and shipped in [v1.15.0](/release/pig-1.15.0/).
See the [`pig pg` reference](/pg/#pg-tune) for inputs and output examples.
