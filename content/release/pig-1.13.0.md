---
title: "pig v1.13.0"
linkTitle: "v1.13.0"
date: 2026-12-11
description: "Manage Mimus 19 packages and instances, validate inherited PostgreSQL host identity, and create P-384 localhost SSH keys."
tags: [ext, inventory, sty, catalog]
weight: -5
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.13.0
---

PIG v1.13.0 adds package and instance management for Mimus 19. It also fixes two cases where a valid Pigsty inventory failed validation and updates how `pig sty boot` prepares localhost SSH. [Changes since v1.12.2](https://github.com/pgsty/pig/compare/v1.12.2...v1.13.0)

## Mimus 19 {#mimus}

`pig install mimus` selects the kernel and contrib. Add `mimus-extra` for all 17 native extension packages. These groups support x86_64 and aarch64 on EL 9/10, Debian 12/13 and Ubuntu 22.04/24.04/26.04. To install pgvector for Mimus alone, request `mimus-19-vector`. The generic `vector` alias selects the standard PostgreSQL package. [Mimus package groups](/ext/#mimus)

```bash
pig install mimus mimus-extra --plan
pig ext import mimus mimus-extra
```

When PGDG and Mimus both provide PG 19 on one host, PIG matches the server path in the instance's `postmaster.opts` to the installed kernel before starting or stopping that instance. For a new data directory, make the first start with the owning installation's `pg_ctl` by absolute path. Pigsty checkouts that include the `fork/mimus` template can select it with `pig sty conf fork/mimus -v 19`. [Instance control](/pg/#service-control-commands) · [Pigsty configuration](/sty/)

## Inventory validation {#inventory}

PostgreSQL cluster members can inherit `pg_seq` and `pg_role` from their group, an ancestor group or `all.vars`. Host declarations take precedence. This lets the unmodified `build/oss.yml` assign sequence 1 and the primary role to each of its seven independent build clusters. Repeated sequence numbers in the same cluster still fail validation.

A database's `schemas` list accepts both a schema name and a mapping such as `{name: app, owner: app_owner}`. Optional `state` values are `create` and `absent`. [Inventory validation](/inventory/#inv-validate)

## Localhost SSH {#ssh}

`pig sty boot` first tries existing ECDSA, Ed25519 and RSA keys. When it needs a new key, it creates an ECDSA P-384 pair as the invoking user. Existing key files and restrictions on authorized keys are preserved. [Pigsty bootstrap](/sty/#sty-boot)

## Extension catalog {#catalog}

The catalog keeps its 632 entries. Since v1.12.2, 29 records changed, including 10 extension version fields. TimescaleDB moves to 2.32.3, PGroonga to 4.1.1, HypoPG to 1.4.6 and the three Pgpool extensions to 4.7.4. The pgvector DEB package version now matches the RPM at 1.0.0. [Bundled catalog](https://github.com/pgsty/pig/blob/v1.13.0/cli/ext/assets/extension.csv)

## Upgrade {#upgrade}

On a Linux host with PIG installed as an RPM or DEB, run `sudo pig update -v 1.13.0` and check `pig version`. Back up any edits to `~/.pig/extension.csv` before running `pig ext reload` to refresh the local catalog. [Installation guide](/install/)

## SHA-256 checksums {#checksums}

```checksums
77256e15aabf5154ece29efe6a892fb163b583cdcaa0b48f74701206269a4eae  pig-1.13.0-1.aarch64.rpm
8b9500ebe8ed45916cbbbfb17934bf6bc61d724110e4f9eff631ee238e59aa9a  pig-1.13.0-1.x86_64.rpm
89282ccfc66410fda7ec6ce6ffd8e83f2c3a7be6eb32ffbaa41eae79e8e7ad19  pig-v1.13.0.darwin-amd64.tar.gz
db9fa75c408ab6f45df3b92543dd4952aa9434a6be9b309fa09663edcb58f007  pig-v1.13.0.darwin-arm64.tar.gz
69a7cde919f7c648971f15d822d886cc87b4920bbdd771fc4bcfac748a732703  pig-v1.13.0.linux-amd64.tar.gz
fd668088d594b66fdb4295d1012d3e6ad68dd4ea0e94fe1b7eb906ba1cce0785  pig-v1.13.0.linux-arm64.tar.gz
3eaf5964344be18ebb025bcf2668d1d91f8a20103d1543dc510feb4c864df376  pig_1.13.0-1_amd64.deb
5e3e7b7eb3321153312b0b3f75eef349f45433bac33b4ce659b883ade68e7fcb  pig_1.13.0-1_arm64.deb
```

[Download the SHA-256 manifest](https://github.com/pgsty/pig/releases/download/v1.13.0/checksums.txt)

{{< release-card >}}
