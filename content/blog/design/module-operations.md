---
title: "Resolving Pigsty module operations against a single inventory"
linkTitle: "Module operations"
date: 2026-12-13
lastmod: 2026-12-26
description: "Keep host selection, declaration edits, confirmation and postconditions consistent across five Pigsty modules."
tags: [cli, inventory, sty, postgres]
weight: 105
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-13<br>
> **Status:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0). Project-specific backup verification shipped in [v1.15.0](/release/pig-1.15.0/).<br>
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

Requiring a project patch for every controller upgrade couples two independent checkouts.
Dropping the task checks would allow a role password to reach a SQL file or a command line.
A per-step copy of the affected tasks keeps the source tree intact and preserves the project's templates.

## Contract {#contract}

- List declarations offline. Observe live health separately and retain unknown results.
- Require an explicit scope for every change. Check the effective inventory, limits, roles and safety policies again before mutation.
- For [local PostgreSQL backup removal](/ops/#pgsql), use the inventory major first. If it is absent, pin the selected project's `pg_remove` defaults for execution and pass that major to the independent check. Stop before removal if the major cannot be resolved or changes during preflight. A CLI installation default can point the check at a different backup directory.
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
- Recognize the file-based user task, add-only pool task, Grafana shell requests and etcd password
  argument in the [Pigsty baseline](https://github.com/pgsty/pigsty/tree/9505c345c725013e8ecab0eaa62ca32f8b1f868b).
  Use a private playbook for host checks and execution. Preserve delegation, scope and conditional task tags.
  Use standard input for role SQL and etcd authentication, and protected HTTP requests for Grafana.
  Stop on an unrecognized layout before saving a declaration. Keep native deployment separate.
- During infrastructure enrollment, give Grafana ownership of its data directory when the role only
  prepares the plugins directory. Limit the change to the directory itself. A clean first install can
  miss a failure to create the SQLite database on reinstall.
- Verify single-port removal guards even without monitoring delegates. A whole-node fallback can
  affect other services before postconditions run. Compare both port values numerically when adapting
  the older Victoria template. Verify the exact remaining endpoints on every infrastructure host.
- Reject Citus password propagation before writing. Only a command with SQL input can count toward
  the role creation milestone. A pgpass helper can share its tag.

## Impact {#impact}

Retain the existing command families and topology declarations. Expansion refreshes services on old members.
Recheck actual primaries before removal and count healthy voting members during etcd transitions. Use membership for the voter count, then match successful endpoint health and status by cluster and member identity. An unavailable voter must never lower the majority threshold.
A learner cannot serve a normal voting read. Authenticate on a declared voter, verify the learner directly over TLS, and exclude it from both vote counts.
A Redis port change must preserve other processes and their monitoring. Native slot migration remains a separate procedure.
A listening Redis socket can precede peer discovery. Bound readiness checks after startup or reconfiguration to 30 seconds per process, retain the full checks and never replay a mutation while waiting.

## Verification {#verification}

On 2026-12-26, `del-cls` and `del-ins` passed Ansible preflight with projects defaulting to [18](https://github.com/pgsty/pigsty/blob/aa5d4ca0907b5b9a3a083459e3e0f953901506f2/roles/pg_remove/defaults/main.yml) and [19](https://github.com/pgsty/pigsty/blob/030a2cb192bc03ab4e606029468ebdb57b5465b1/roles/pg_remove/defaults/main.yml). Tests used temporary directories to check leftover backups, explicit overrides and retention policies. The preflight runs only listed hosts and tasks.

Local tests on 2026-12-13 covered the [progress display](https://github.com/pgsty/pig/commit/1c64e2382deca14f00e629d4ce68be11f70e9912), [operation engine](https://github.com/pgsty/pig/commit/8c1beb26fbc58c23e65fa1c6b4066c01ce54c3a1) and [five command families](https://github.com/pgsty/pig/commit/8f738bdc09b1bbb74dfbbae71b09a4c6261b2ac8).
Compared with the initial command integration, the [unified output revision](https://github.com/pgsty/pig/commit/810ea57e1b489a2bd897a10d318cd2c02f7f3d8f) produced matching plans for 49 changes in four formats.
Across 1,176 simulated executions covering confirmation, takeover and failures at different stages, the steps, resulting
inventory, standard output, exit status and result codes matched. The [unconditional confirmation rule](https://github.com/pgsty/pig/commit/704560ef721a658f0a9800bb634cb63ed25f0343) covered 18 actions.
Separate checks returned `990801` for an unavailable log file and `990701` for invalid PIG configuration.
When the caller canceled the request during confirmation, [both offline and simulated online operations](https://github.com/pgsty/pig/commit/6e8f9c6b6893a4ec79c066430ea1820c460bec01) left the inventory unchanged.
The [controller compatibility checks](https://github.com/pgsty/pig/commit/0efaa6dff14f7fae73cb739354ca1775ea8aa536)
were exercised against the [project archive identified in the reference](/ops/#compatibility).
Twenty playbook, role and template inputs matched [Pigsty c55b8c4](https://github.com/pgsty/pigsty/tree/c55b8c41feb6428d8d37573f8b9a07a60fc1725e).
All 49 changes passed inventory and task preflight. Four disposable Debian 13 hosts covered deployment,
cluster initialization, replica replacement, role and database operations with PgBouncer, infrastructure enrollment, dashboard refresh and Redis
retirement. With the current and earlier templates, both monitoring hosts retained the same surviving
Redis endpoint. The four-host run exercised selected operations. It did not execute all 49 changes.

For each command compare its advertised operands with missing and valid inputs. Preview the same inventory in each
format. Every plan must retain the confirmation requirement advertised by its help.

Check the command tree and scope against the [Pigsty HA examples](https://github.com/pgsty/pigsty/tree/699023ec15b7ac2523403e158aa759d2dd13ecfd/conf/ha).
Exercise concurrent edits, lost receipts and failures after save. Verify authentication with PostgreSQL and PgBouncer.
Use disposable clusters to check dynamic tasks, delegated changes, actual replication, voting transitions and process isolation.
Compare playbooks, host sets, tags and ports with the [Pigsty administration scripts](https://github.com/pgsty/pigsty/tree/5ad4075f795dc4a16e3c54aa6a2ee8a580b2bb1d/bin),
accounting for serial retirement and additional checks. Exercise local dynamic includes, loops, protected tasks,
missing reloads and ignored errors. Test narrow terminals, confirmation and hidden input, lost events,
side-effect counts across verbosity levels and structured output.

For compatibility, check host limits and tasks against both native and legacy projects. Exercise role
creation, authentication through PgBouncer, repeated removal, datasource cleanup and etcd authentication.
Check source files before and after the run. A successful task listing alone cannot verify a dynamic include.

## Status {#status}

The backup verification change shipped on 2026-12-26 in [v1.15.0](/release/pig-1.15.0/).

The [controller implementation](https://github.com/pgsty/pig/commit/0efaa6dff14f7fae73cb739354ca1775ea8aa536) has passed local and selected integration tests. The five modules shipped in [PIG v1.14.0](/release/pig-1.14.0/).
