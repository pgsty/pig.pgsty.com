---
title: "Use the CMDB Pigsty Already Has"
linkTitle: "Existing CMDB Boundary"
date: 2026-07-18
lastmod: 2026-12-16
description: "Why PIG retired a new revision-store design and became a thin, guarded adapter to Pigsty's existing PostgreSQL CMDB."
tags: [inventory, sty]
weight: 60
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-07-18<br>
> **Status:** Released in [v1.6.0](/release/pig-1.6.0/) as an experimental adapter. Transactional load verification shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0). The earlier revision-store design is superseded.<br>
> **2026-12-15 revision** Explicit database selection and file publication. Released in [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1).<br>
> **Current reference:** [`pig inventory cmdb`](/inventory/)<br>
> **Scope:** Exchanging declarations with Pigsty's existing CMDB, not designing another configuration database.

## Decision {#decision}

PIG must reuse the CMDB already provided by Pigsty. Its responsibility is a bounded adapter:
validate a static Inventory, load declarations into the existing tables, dump the existing
projection, check consistency, and switch Ansible between the static and dynamic sources safely.

PIG does not own a second schema, migration history, snapshot ledger, compare-and-swap revision
store, three-way merge engine, or rollback database.

## Context {#context}

An early design treated CMDB support as a greenfield backend. It proposed a separate schema,
immutable snapshots, revision tokens, merge and rollback operations, backup bundles, and source
switch records. The design was internally coherent but started from the wrong premise: Pigsty
already had the `pigsty` and `pglog` schemas, load scripts, dynamic Inventory projection, and source
switching behavior.

Building a parallel control plane would duplicate facts, create synchronization problems, and make
PIG responsible for a data model owned by another project.

## Alternatives considered {#alternatives}

- **Keep the new revision store as an advanced mode.** Rejected because two authorities are still
  two authorities, even if one is optional.
- **Mirror between the new and existing schemas.** Rejected because conflict resolution and
  migration would become permanent product responsibilities.
- **Hide the existing scripts behind a shell wrapper.** Rejected because PIG needs bounded timeouts,
  safe connection handling, structured plans, and atomic source switching.
- **Remove CMDB support entirely.** Rejected because a small native adapter adds useful validation
  and automation without redefining the schema.

## Contract {#contract}

- Pigsty's existing schema and projections are the data-model authority;
- PIG connects through an explicit database target, environment configuration, or `service=meta`;
- credentials, DSNs, SQL bodies, and declaration values never enter plans or diagnostics;
- `check` is read-only;
- `init` replaces the `pigsty` and `pglog` schemas from the version-matched baseline and requires
  confirmation; back up an existing database first;
- `load` requires explicit confirmation. PIG v1.12.0 rereads the declarations and verifies
  dynamic group and host memberships in the same transaction. A failed verification rolls back the replacement.
- `dump` refuses an unexpected overwrite unless forced;
- `enable` and `disable` edit only recognized Ansible Inventory source forms and write atomically;
- unfamiliar executable Inventory sources are refused rather than rewritten;
- the entire command family remains labeled experimental.

Reject an explicitly blank database option before consulting the environment. Carry the project directory into suggested plan commands. With an explicit database argument, ask the operator to reuse the original target without printing it.

A healthy CMDB and a matching file are separate facts. Keep the existing exit status for [`check FILE`](/inventory/#inv-cmdb) and report differences in both the message and `equivalent`. Advertise `dump` as an action because it can create or replace a file. Coordinate replacements with other Inventory writers. Refuse to overwrite a newly created destination that appeared during export.

## Consequences {#impact}

The correction removed the parallel revision-store implementation and its maintenance burden.

The remaining adapter is smaller, easier to audit, and compatible with existing Pigsty operations.
It also inherits the limits of that system: `init` needs an operator-managed backup, and loading a
declaration set is a replacement operation rather than collaborative version control.

## Verification and evolution {#verification}

Use a private database to check that a blank override leaves declarations unchanged. Verify a differing file, a no-op export and a forced export while another writer holds the destination lock.

The corrected boundary was recorded in
[`ba6e678`](https://github.com/pgsty/pig/commit/ba6e678). The abandoned implementation was removed
in [`e0f73ed`](https://github.com/pgsty/pig/commit/e0f73ed), deleting the parallel schema, snapshot,
merge, revision, and rollback machinery. Tests for the retained path cover PostgreSQL compatibility,
connection redaction, transaction failures, digest-pinned confirmation, dump safety, and atomic
source switching.

On 2026-12-04 PostgreSQL 14 and 18 tests exercised rollback on an unreadable empty inventory,
lost declarations, and missing group or host memberships. Pigsty’s view continues to determine
variable precedence for hosts shared by multiple groups. [PIG load verification](https://github.com/pgsty/pig/commit/da9663e19575e4e468fd7d4661b49805fbbd357e) · [Pigsty view](https://github.com/pgsty/pigsty/commit/2619f1d0bcce1a0d39572542f1d74c7abf63e89c)

## Current status {#status}

The existing-CMDB adapter shipped in [v1.6.0](/release/pig-1.6.0/) but remains experimental.
Back up CMDB state before initialization or replacement. See the
[`pig inventory` reference](/inventory/) for the supported workflow.
