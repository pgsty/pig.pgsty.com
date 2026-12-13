---
title: "pig v1.14.0"
linkTitle: "v1.14.0"
date: 2026-12-14T00:00:00+08:00
description: "Manage five Pigsty modules from one inventory, follow deployment progress and verify services after changes."
tags: [cli, sty, inventory, postgres]
weight: -6
authors: [Vonng]
draft: true
release_url: https://github.com/pgsty/pig/releases/tag/v1.14.0
---

PIG v1.14.0 adds 59 commands for PostgreSQL clusters, nodes, infrastructure, etcd and Redis. Start with a name from your inventory, preview a change, then follow the tasks and check the outcome. [Changes since v1.13.0](https://github.com/pgsty/pig/compare/v1.13.0...v1.14.0)

## Manage a Pigsty deployment {#modules}

Each [module](/ops/) has `list` for declarations and `status` for live observations. All 49 changes support a static `--plan`. Choose a target with a positional selector or `-l`. For a database or user, specify the object name and select its cluster with `-l`.

```bash
pig pgsql list pg-test -H . -i lab.yml --explain
pig pgsql status pg-test -H . -i lab.yml -o json
pig pgsql add-db app -l pg-test -H . -i lab.yml --plan
pig redis del-ins redis-ms-1-6380 -H . -i lab.yml --plan
```

Adding a user or database saves its declaration and applies it by default. Use `set-user` or `set-db` to replay a saved declaration. A confirmed removal marks it `state: absent`. Retry a failed removal with the same `del` command. Only the four commands that write these declarations support `--no-apply`. For a new password, prefer `--password-stdin` or the hidden `-p` prompt. PIG stores a SCRAM verifier by default. Citus password propagation requires a separate workflow.

Replica enrollment refreshes service definitions on existing members. Replica retirement checks the current primary. Etcd changes consider healthy voters, and Redis instance operations preserve the selected host and port. After retiring a process, update the inventory before registering the node again. Native Redis Cluster slot migration remains a separate operation.

## Prepare, deploy and check {#deployment}

Use [`pig sty template`](/sty/) to choose a configuration, [`pig sty setup`](/sty/#sty-setup) to prepare a controller and inventory, and `pig sty check` to review readiness. [`pig inv desc`](/inventory/) shows the machines and modules in a candidate inventory.

```bash
pig sty setup full 10.10.10.10 10.10.10.11 10.10.10.12 10.10.10.13 --plan
pig sty check -H . -i lab.yml
pig sty deploy -H . -i lab.yml --plan
pig sty status -H . -i lab.yml
```

The last three commands assume an existing project. The first command only previews setup. During execution, the [task board](/ops/#progress) shows stages, active tasks and hosts. Increase detail with `-v`, `-vv` or `-vvv`. [Deployment](/sty/#sty-deploy) checks service health after the playbook finishes. Use `pig sty status` to repeat those checks independently.

## Other changes {#other-changes}

- [PostgreSQL](/pg/) maintenance and shutdown commands preserve the selected instance through planning and execution. [pgBackRest](/pb/) checks completed backups before reporting metadata, and [PITR](/pitr/) uses the selected recovery target.
- [Exporter](/pe/) results retain all rows across output formats. [Automation](/cmd/#automation) can inspect required flags in structured help. Invalid command usage returns exit code 2.
- [The extension catalog](/ext/) grows from 632 to 636 entries with `aiven_extras`, `bm25_native`, `pg_lake_spatial` and `pg_lock_tree`. Setup preserves TimescaleDB and Citus settings for PostgreSQL 19.

## Upgrade notes {#upgrade}

1. Check the [Pigsty project](/ops/#compatibility) on the controller. An older archive also named v4.7.0 lacks required tasks for three database operations, infrastructure enrollment and dashboard refresh. Upgrade the project as a unit. A static plan leaves these checks pending.
2. [`pig do`](/do/) now requires confirmation for `pgsql-rm`, `pgmon-rm`, `node-rm` and `redis-rm`. In automation, run `--plan` separately, review the scope, then pass `-y` on the approved execution. Keep using `pig pg` for local PostgreSQL and `pig pt` for Patroni.
3. Use `pig inv info` and `pig sty check` in new scripts. The old `inv status`/`st` and `inv check`/`ck` still run but are hidden from help and completion. Structured help classifies `pg tune` as a safe query by the current user.
4. A cached extension catalog can still show 632 entries. Back up local changes and run `pig ext reload` as the account that uses PIG.

{{< release-card >}}
