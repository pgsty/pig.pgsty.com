---
title: "Resolving Pigsty module operations against a single inventory"
linkTitle: "Module operations"
date: 2026-12-13
lastmod: 2026-12-13
description: "Keep host selection, declaration edits, confirmation and postconditions consistent across five Pigsty modules."
tags: [cli, inventory, sty, postgres]
weight: 105
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-13<br>
> **Status:** Accepted. Availability is tracked in [release history](/release/).<br>
> **Current reference:** [Module operations](/ops/)<br>
> **Scope:** Controller operations for PostgreSQL, machines, infrastructure, etcd and Redis.

## Decision {#decision}

Resolve each invocation against one static inventory. Use the lossless document for both identity and editing.
Select objects at the command's granularity before reducing them to direct hosts. Keep process ports,
delegated hosts and follow-up steps in the same operation used for preview and execution.

## Context {#context}

In the [earlier CLI](https://github.com/pgsty/pig/commit/faa8d09393025028043b86f5a2d917791647548a),
[local PostgreSQL administration](/pg/), [inventory editing](/inventory/) and [playbook shortcuts](/do/)
serve distinct workflows. A machine can belong to several groups. One group may contain multiple PostgreSQL
clusters and one Redis node may host several processes. A host limit alone cannot describe these operations.

## Alternatives {#alternatives}

Passing the original expression to Ansible lets the inventory plugin reinterpret a logical name.
Keeping only matching hosts in a generated inventory changes template inputs, including peer lists.
A persistent identity cache also needs invalidation after external edits. A per-call index avoids this extra state.

Printing the full plan above the board pushes the active step out of view and repeats the scope of long batches.
Reserve the full preview for `--plan`. Confirmation must still cover every affected target regardless of terminal width or verbosity.

## Contract {#contract}

- List declarations offline. Observe live health separately and retain unknown results.
- Require an explicit scope for every change. Check the effective inventory, limits, roles and safety policies again before mutation.
- [Machine help](/ops/#scope) distinguishes positional scopes, required object names and optional package lists.
  Help, plans and execution share the unconditional confirmation policy. Declarations and live checks may strengthen it.
- Add a unique business declaration, reread it and apply it. Set consumes an existing declaration.
  Delete records an absent state before runtime removal. Only the four editing commands support offline writes.
- Read a requested password only at save time. Store SCRAM by default. Require confirmation for plaintext and destructive operations.
- Keep a written declaration on downstream failure. Retry additions with set and removals with delete.
  Report runtime progress and independent checks in the result. A skipped or ignored task cannot establish success.
  Use `unknown` for unavailable verification evidence and `failed` for an observed unmet condition. Preserve the error category for the exit code.
- Group the commands under Pigsty Module Admin Commands and reuse the deployment terminal layout.
  [Task progress](/ops/#progress) follows the selected tags of each playbook. Accept only known tags,
  direct hosts and a fixed set of task states. Verbose output shows controller-built commands.
  Open the board at preflight and suspend redraws during prompts. Keep native output private and
  retain independent verification when missing events hide the percentage.
- Check the host, tag and Ansible action in receipts for critical tasks that share a tag.
  A passing configuration check cannot establish a reload. Respect distribution-only policies
  and check registration or service state at the actual delegated destinations.
- Support inline datasource removal and the fixed shared Grafana removal task. For project scripts, accept a
  role deletion receipt only for the tagged `postgres/pg-drop-role` action. Verify absence independently.

## Impact {#impact}

Retain the existing command families and topology declarations. Expansion refreshes services on old members.
Recheck actual primaries before removal and count healthy voting members during etcd transitions. Use membership for the voter count, then match successful endpoint health and status by cluster and member identity. An unavailable voter must never lower the majority threshold.
A learner cannot serve a normal voting read. Authenticate on a declared voter, verify the learner directly over TLS, and exclude it from both vote counts.
A Redis port change must preserve other processes and their monitoring. Native slot migration remains a separate procedure.
A listening Redis socket can precede peer discovery. Bound readiness checks after startup or reconfiguration to 30 seconds per process, retain the full checks and never replay a mutation while waiting.

## Verification {#verification}

Local tests on 2026-12-13 covered the [progress display](https://github.com/pgsty/pig/commit/1c64e2382deca14f00e629d4ce68be11f70e9912), [operation engine](https://github.com/pgsty/pig/commit/8c1beb26fbc58c23e65fa1c6b4066c01ce54c3a1) and [five command families](https://github.com/pgsty/pig/commit/8f738bdc09b1bbb74dfbbae71b09a4c6261b2ac8).
Compared with the initial command integration, the [unified output revision](https://github.com/pgsty/pig/commit/810ea57e1b489a2bd897a10d318cd2c02f7f3d8f) produced matching plans for 49 changes in four formats.
Across 1,176 simulated executions covering confirmation, takeover and failures at different stages, the steps, resulting
inventory, standard output, exit status and result codes matched. The [unconditional confirmation rule](https://github.com/pgsty/pig/commit/704560ef721a658f0a9800bb634cb63ed25f0343) covered 18 actions.
Separate checks returned `990801` for an unavailable log file and `990701` for invalid PIG configuration.
When the caller canceled the request during confirmation, [both offline and simulated online operations](https://github.com/pgsty/pig/commit/6e8f9c6b6893a4ec79c066430ea1820c460bec01) left the inventory unchanged.
These tests used temporary inventories. Joint validation with a pinned Pigsty revision on a disposable cluster remains necessary.

For each command compare its advertised operands with missing and valid inputs. Preview the same inventory in each
format. Every plan must retain the confirmation requirement advertised by its help.

Check the command tree and scope against the [Pigsty HA examples](https://github.com/pgsty/pigsty/tree/699023ec15b7ac2523403e158aa759d2dd13ecfd/conf/ha).
Exercise concurrent edits, lost receipts and failures after save. Verify authentication with PostgreSQL and PgBouncer.
Use disposable clusters to check dynamic tasks, delegated changes, actual replication, voting transitions and process isolation.
Compare playbooks, host sets, tags and ports with the [Pigsty administration scripts](https://github.com/pgsty/pigsty/tree/5ad4075f795dc4a16e3c54aa6a2ee8a580b2bb1d/bin),
accounting for serial retirement and additional checks. Exercise local dynamic includes, loops, protected tasks,
missing reloads and ignored errors. Test narrow terminals, confirmation and hidden input, lost events,
side-effect counts across verbosity levels and structured output.

## Status {#status}

The public contract is accepted. Record implementation after the code and the corresponding Pigsty tasks
are pinned to fixed revisions and validated together in a disposable cluster. Release status requires separate evidence.
