---
title: "One Grammar for Dangerous Work: PIG's Operations CLI Safety Contract"
linkTitle: "Operations CLI Safety"
date: 2026-07-02
lastmod: 2026-12-15
description: "How PIG separates primitives from orchestrators, makes destructive intent explicit, and prevents aliases or structured output from changing operational meaning."
tags: [cli, postgres, pgbackrest, pitr]
weight: 40
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-07-02<br>
> **Status:** Released for `pg`, `pb`, `pt`, and `pitr` by v1.5.0; the 2026-08-29 `do` and `build proxy` refinements shipped in [v1.8.1](/release/pig-1.8.1/), and the 2026-10-16 to 2026-10-17 acceptance refinements shipped in [v1.10.0](/release/pig-1.10.0/). The 2026-11-10 removal and 2026-11-11 execution refinements from [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f) shipped in [v1.11.0](/release/pig-1.11.0/).<br>
> **Previous releases:** The 2026-11-12 target-isolation and validation fixes are Released in [v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0); the refinements from 2026-11-27 through 2026-12-05 shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0). Implementation commits are listed under [verification](#verification).<br>
> **2026-12-12 and 2026-12-13:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0). See [verification](#verification) for the revisions.<br>
> **Removal preview and confirmation:** Implemented in [`c05d802`](https://github.com/pgsty/pig/commit/c05d80289109256125f8b78e8bb8523809db0273).<br>
> **2026-12-15** XID validation is implemented in [`139d40c`](https://github.com/pgsty/pig/commit/139d40c8c45c65b8fddf3d8aa94296c28bfabb4e). See the [release history](/release/) for availability.<br>
> **Current reference:** [`pig pg`](/pg/), [`pig pb`](/pb/), [`pig pitr`](/pitr/), [`pig do`](/do/), [`pig build`](/build/), [`pig repo`](/repo/), and [`pig ext`](/ext/)<br>
> **Scope:** PIG-owned operational commands; transparent upstream commands retain upstream confirmation and exit behavior.

## Decision {#decision}

Operational convenience must not blur operational meaning. PIG distinguishes low-level primitives
from multi-stage orchestrators, makes destructive intent explicit, reserves aliases carefully, and
requires plans and structured results to describe the same action that text mode will execute.

The most important example is recovery: `pig pb restore` is the pgBackRest primitive, while
`pig pitr` coordinates Patroni, PostgreSQL shutdown, restore, restart, and post-recovery guidance.
An alias must never make those two paths look interchangeable.

## Context {#context}

The first generation of convenience aliases accumulated inconsistent positional arguments,
confirmation flags, output handling, and service semantics. Similar words such as `restart`,
`restore`, `promote`, and `failover` can refer to very different layers. A short alias that crosses
those layers can turn a harmless-looking invocation into an unmanaged destructive primitive.

Automation also exposed false-success risks when wrapper output, subprocess output, and result
rendering used different definitions of success.

## Alternatives considered {#alternatives}

- **Maximize shorthand aliases.** Rejected because collisions and cross-layer synonyms are more
  dangerous than a few saved characters are valuable.
- **Put confirmation on every risky-looking word.** Rejected for passthrough commands because the
  upstream tool must own its prompt and semantics.
- **Make the orchestrator call a convenience alias of the primitive.** Rejected because recovery
  coordination has additional stop, verification, and restart invariants.
- **Return success after launching the inner command.** Rejected because the result must reflect the
  complete owned workflow.
- **Restrict maintenance database names to ASCII identifiers.** Rejected because spaces and
  non-ASCII names are valid inputs. Reject libpq connection-string syntax instead, and preserve
  the positional boundary when generating commands.

## Contract {#contract}

[`pb restore`](/pb/#pb-restore) and [`pitr`](/pitr/#recovery-target) share one check for `--xid` before planning or execution.
The value must be a decimal integer from 1 through 4294967295 without leading zeros.
[PIG v1.14.0](https://github.com/pgsty/pig/blob/d68b46dbc6cce53b301dbea95132b759a488578e/cli/pgbackrest/restore.go#L116-L120)
checked the number in base ten but [passed the original text](https://github.com/pgsty/pig/blob/d68b46dbc6cce53b301dbea95132b759a488578e/cli/pgbackrest/restore.go#L410-L411) to pgBackRest.
[PostgreSQL 18](https://github.com/postgres/postgres/blob/REL_18_0/src/backend/access/transam/xlogrecovery.c#L4713-L4723)
infers the base of `recovery_target_xid`. It reads `02000` as octal, selecting transaction 1024.
Stripping zeros would silently choose 2000. Rejecting the input lets the operator specify the intended transaction.

Recovery and backup deletion require an unambiguous stanza. With several stanzas, `pb restore`, `pb expire`, `pb delete` and `pitr` require `--stanza` before execution. A plan with ambiguous stanza selection omits execution commands. Expiration previews mark unrecognized removals or warnings as partial and report only recognized backup, WAL and history identifiers. Forced PostgreSQL initialization checks user-supplied server settings and the external WAL directory before removing PGDATA. If initialization later fails after removal, both text and structured results tell the operator to restore the previous cluster from backup. [Stanza selection and expiration](https://github.com/pgsty/pig/commit/c05bcc32491e97ac8e03aa063b32b81af93a47cc) · [Initialization preflight](https://github.com/pgsty/pig/commit/d3a774bd80a9595cfc151af5381b5c19da2a40a2)

The 2026-11-27 refinement (Implemented) binds forced initialization to the inspected directory and a runnable `initdb`. Replay commands record the selected database user and ports. Structured pgBackRest diagnostics report classified failures and native exit status. PITR identifies a stopped Patroni even when recovery ends before the restore step.

- sibling command names and aliases are unique;
- an alias cannot shadow a different top-level command;
- destructive PIG-owned operations require explicit confirmation and support non-mutating plans
  where a meaningful plan exists;
- command-layer validation rejects malformed or extra positional arguments before side effects;
- command-specific names mirror the downstream Pigsty contract, or use the narrowest documented
  safe boundary when the downstream playbook has no explicit grammar;
- structured output and text mode share one result and one success definition;
- credential-bearing values stay out of diagnostics, and readiness or connectivity failure remains
  a command failure rather than a logged warning followed by success;
- low-level restore does not claim to manage Patroni or HA routing;
- the PITR orchestrator stops the manager when required, proves PostgreSQL is stopped, restores,
  optionally starts PostgreSQL, and deliberately leaves Patroni stopped for operator verification;
- native tools receive extra arguments only through an explicit, documented boundary.

The 2026-10-16 to 2026-10-17 refinements apply the same boundary to v1.10.0:

- Cross-user DBSU writes stage an exclusively created private sibling, use mode `0600` and the
  executing DBSU's ownership, reject symlink/non-regular destinations, replace the exact path,
  and clean staging on failure. Linux uses an exact-target rename; macOS uses the system Perl
  `rename` syscall because BSD `mv` has directory-target semantics.
- [`repo rm`](/repo/#repo-rm) validates the whole operand list before changes. Only zero operands
  mean full backup; `all` remains `node`, `pgsql`, and `infra`.
  `requested_modules` retains the original request; `removed_repos` describes the expanded actions.
  `repo add`, `repo set`, and `repo info` also reject explicit empty names and comma-separated
  empty entries as a whole request. Only omitted operands retain the add/set default of `all`.
  Add/set also validate module-name syntax before initializing the repository manager. Unsafe
  names reject the whole request; syntactically valid unknown names retain additive partial
  success, while replacement rejects them before changes.
- With an explicit `pg -D`, SQL operations and database enumeration bind to that directory's
  recorded port and socket. Ambiguous metadata fails before execution. Omitting `-D` preserves
  native client connection defaults; `/pg/data` remains the default for instance operations.
  Explicit empty or whitespace-only `-D` values fail before configuration or operational work.
  Plans, confirmation retries, and verification commands preserve the same target and operation
  options, including an explicit `-D /pg/data`. `VACUUM FULL` plans require confirmation, as execution does.
  The 2026-10-17 maintenance refinement rejects connection-string database operands before plans,
  confirmation, or execution, without echoing the supplied value. A libpq connection string could
  otherwise override the selected host/port and expose credentials. `vacuum`, `analyze`, and `freeze`
  validate the complete enumerated database list before any maintenance starts.
  Generated `vacuum` and `repack` commands place all options before `--` and the database name,
  preserving a name such as `--all` as a single-database operand.
- Fork replacement requires matching metadata
  with an explicit target for nonempty unmanaged directories, including non-PGDATA directories.
  Empty destinations remain usable; managed forks must be replaced by name. Private paths are
  resolved as DBSU, and unresolved aliases fail closed. The 2026-10-17 review removes the extra
  `/pg/data` prohibition: eligibility depends on target ownership, source/destination relationships,
  and runtime state. A conventional path cannot identify every primary and may be a legitimate fork target.
  Forced cleanup of managed orphan directories remains supported.
  For unmanaged removal, a permission-denied local path check retries as the selected DBSU;
  it must establish that the target is a directory and not a symlink before deletion can proceed.
- `EPERM` alone must not authorize `pg init --force` or PITR restore. Independent executable
  identity may establish PID reuse; unavailable identity remains unknown. A live PID must identify
  PostgreSQL before lifecycle commands may signal it or connection metadata may be used for SQL.
  Unknown state carries no usable PID for force-stop escalation. Fork start must not persist
  success in that state; list output reports `unknown` and `runtime_unknown: true`.
  Role detection also fails on an unknown running state; file-based role evidence cannot override
  a confirmed stopped state. Forced initialization reports probe failures separately from a running conflict.
  Plan preconditions report indeterminate runtime state as `unknown`, never a passed check with PID zero.
  Status queries distinguish permission failures (`130201`, exit `3`) from other probe failures
  (`130808`, exit `1`); partial data in either failure cannot establish that the instance is stopped.
- Timeline reporting binds SQL to the selected data directory's valid PID metadata and socket.
  If that cannot be resolved, it uses that directory's `pg_controldata` or reports an unknown
  timeline. Promotion execution and the requirement to verify the primary role stay unchanged.
- PITR cancellation and EOF return confirmation-required (`161001`, exit `7`) before service
  stops, restore, or restart. Acceptance must execute the confirmation path and observe zero
  lifecycle side effects.
- `PIG_NON_INTERACTIVE` and structured execution disable prompt stdin and add sudo `-n`, including
  legacy structured wrappers. Native passthrough and explicit data stdin retain their contracts.
- Sensitive captured output and error details remain private. Signing-key load errors never echo
  the supplied key. Explicit raw exports remain available on their documented text surfaces.

The 2026-11-10 accepted refinement makes [`pig do`](/do/#postgresql-operations) removal intent explicit:

- `pgsql-rm` must pass `pg_rm_pkg=false` unless `--uninstall` is enabled, in which case it passes
  `pg_rm_pkg=true`. Both cluster and instance removal override Inventory and playbook defaults;
  omitting the variable cannot express an opt-in package uninstall when Pigsty defaults to `true`.
- `pgmon-rm` must remove the same remote monitoring target that `pgmon-add` creates:
  `/infra/targets/pgrds/<cluster>.yml` on the `infra` hosts. A successful `file state=absent`
  against an obsolete directory does not establish that the active target was removed.

The 2026-11-11 accepted refinement closes execution and diagnostic gaps:

- Text `pg status` must return the same success or failure exit status as the structured result.
  A rendered summary does not turn a stopped instance or failed probe into success.
- `pg psql -f` enables `ON_ERROR_STOP=1`, including stdin scripts, so an SQL error stops execution
  and produces failure. This is not an implicit transaction and does not undo committed work.
  Resolve relative script paths before switching users; preserve terminal streams for interactive psql.
  The same caller-relative rule applies to PIG's data-directory, log-directory, and start-log flags.
  Fork, pgBackRest and PITR use that rule for explicit data and configuration paths before switching users.
- Internal database enumeration uses `psql -X`; user startup output cannot become a database operand.
- `pg init --force` confirmation retries and `pg kill` plans retain the selected directory,
  PostgreSQL installation, DBSU, and operation options. Quote generated shell arguments safely.
  For private native `initdb` arguments, prompt the caller to repeat the original invocation with `--yes`.
- Restore and clone preflight errors remain readable in text mode, without extra usage output;
  structured modes retain their result contract.
- Streaming DBSU operations retain bounded diagnostic tails. APIs used to capture complete data
  keep that data intact; truncation must not be applied to machine-consumed configuration or SQL results.

The 2026-11-12 review closes additional target-isolation and validation gaps:

- A fork pins its data directory in the copied main configuration before PostgreSQL chooses
  `postgresql.auto.conf`. Both files override inherited data, authentication, port, archive, PID,
  and restore settings; configuration literals escape backslashes, quotes, and line breaks.
  An auto.conf-only override can still select the source directory and its settings.
- Explicit nonpositive `pg kill --pid`, negative watch intervals, and non-finite tuning ratios
  fail validation. An invalid PID must not broaden a request to all sessions.
- `pb restore` and `pitr` reject explicitly blank data directories and apply their protected-option
  boundary to `--reset-*` and `--no-*` forms. Error messages omit option values, which can contain secrets.
- Direct `repo boot` applies the automatic-archive ownership and permission checks used by `sty boot`
  before creating its destination. Explicit path selection remains the operator's trust decision.
- `ext link` resolves caller-relative paths and rejects system roots and unsafe profile literals
  before changing the link. Generic file writes do not guess `0644` when the existing mode is unreadable.

The 2026-12-04 decision requires confirmation for named `repo rm`, including `all`, because it deletes module files without a backup. Scripts pass `-y`. Zero-operand `repo rm` and `repo set` retain unattended backup. Both removal forms support `--plan` for inspecting file targets and a requested cache refresh.

The 2026-12-12 refinement distinguishes an omitted selector from an empty one. An empty
variable in a script must not turn a request for one database, table, session filter or
backup set into a wider operation. PIG rejects conflicting targets before planning. For
`repack`, `--all` excludes a database name, schema or table. The other maintenance commands
can still target the same table in every database. Database enumeration preserves whitespace
and embedded newlines by reading NUL-delimited names.

A stanza listing pairs the first configured PostgreSQL path with the port of that instance.
Switching recovery to a different path based on its index would change the destination for
existing configurations. Keep the file-order rule and verify the directory before recovery.
An unqualified expiry plan shows `auto` because pgBackRest can act on multiple repositories.
PITR fixes the recovery date and whole-second time before lifecycle changes so a long pause
cannot make a relative time refer to the following day.

The [four removal operations](/do/#removal-confirmation) share arguments across the preview, confirmation and execution.
`--plan` lists the Inventory, limits and each call without running Ansible. Ansible determines final matches.
Interactive text requires explicit consent. Non-terminal input, structured modes and `PIG_NON_INTERACTIVE` require `--yes`.
Missing consent returns `211001` and exit 7. `--plan` and `--yes` are mutually exclusive. `--uninstall` controls packages only.
The prompt names the selected operation and Inventory. The plan retains full Ansible arguments. Structured execution results omit raw subprocess output. Other `do` tasks, including replica addition, retain their existing invocation model.

The 2026-12-13 revision preserves confirmation, target selection, wait options, and native text exit codes
for [instance control](/pg/#service-control-commands). Structured commands may also verify the PID or role.
For [backup queries](/pb/#pb-info), derive the records and status from one response to avoid observing two catalog states.

[`pb backup`](/pb/#pb-backup) streams one backup command in text mode. Structured output separates process completion from record verification.
The newest visible backup could belong to a previous run. Restrict matches to the selected stanza and exclude failed entries. Match the new label when
available. Without it, require one candidate in the execution window. If verification fails, retain the completed stage
and recommend a read-only check to avoid creating an extra backup. Record verification cannot establish recoverability.

## Consequences {#impact}

Some historical shorthand disappeared and some scripts had to adopt cluster-first or explicit
target syntax. In return, command names now preserve layer boundaries, plans correspond to real
actions, and recovery automation cannot silently substitute a primitive for the orchestrator.

Plans show the affected resources and actions so operators can review recovery before execution.

## Verification and evolution {#verification}

Fixed source commits and regression tests for the committed v1.10.0 refinements cover:
[runtime identity and SQL targets](https://github.com/pgsty/pig/commit/526410e2cbbfa9658533d179bff91a8cdc190ffd),
[fork ownership and private paths](https://github.com/pgsty/pig/commit/9db279947ef5d2492956a482a984685e8f807c5f),
[PITR cancellation and unknown state](https://github.com/pgsty/pig/commit/54d4bae5480a2424ec4842e64ca8e9f810e8d354),
[plan target preservation](https://github.com/pgsty/pig/commit/da0706fa3c676b8d912b4c7a556ee58dbe8045f3),
[status error classification](https://github.com/pgsty/pig/commit/e6cd11f59590d158749eface28a470a78e17bba4). These refinements shipped in [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0).
The later [maintenance database-name and `--` operand boundaries](https://github.com/pgsty/pig/commit/5cf691b7fc559a5f3dd0c9d346927188f8b63375)
include Cobra argument-reparse tests and a real libpq target-boundary regression test.
The [repository operand preflight](https://github.com/pgsty/pig/commit/981726b27786be78832b2c1b457e55ebf7505fe9) rejects
unsafe module names before key preparation or repository writes and preserves partial additive
results for syntactically valid unknown modules.

The normative command specifications entered the repository in
[`c62c0f5`](https://github.com/pgsty/pig/commit/c62c0f5). Subsequent commits aligned aliases,
early validation, restore targets, service semantics, and role detection. Guard tests traverse the
Cobra tree to reject sibling and cross-layer alias collisions. Recovery tests cover plan,
confirmation, stop escalation, side restores, restart behavior, and structured failure results.
Maintenance regression checks must reparse generated commands with Cobra and exercise the real
libpq client against controlled local endpoints; checking for `-h` and `-p` in argv alone is insufficient.

Patroni later moved to transparent passthrough. That refinement keeps the same safety principle:
PIG owns safeguards only for workflows it owns.

The same contract was applied to `pig do` name and cluster validation in
[`3e1603b`](https://github.com/pgsty/pig/commit/3e1603b2bfbb949fb77b7ecd5fd458ec2ee45d25),
with Ansible built-in targets closed in
[`a880485`](https://github.com/pgsty/pig/commit/a88048596dffdfd6c1bb51cdbe7da6782a11cc22).
Package-backed, credential-safe, truthful `build proxy` setup entered in
[`220ef9c`](https://github.com/pgsty/pig/commit/220ef9c722b54951d3dc502ea3e3baafd642b592),
followed by structured-argument redaction and corrected machine annotations in
[`74cb128`](https://github.com/pgsty/pig/commit/74cb1281860fae659f2aa4fec2898af34a0c2519),
and optional operands were reflected in the machine grammar in
[`de7ffd0`](https://github.com/pgsty/pig/commit/de7ffd0e81e500ea2f4268ca326917aa385150ca).
The changes were exercised on Ubuntu 24.04 and Rocky Linux 9 ARM64 Farrow guests, then released
from source commit [`1c6f524`](https://github.com/pgsty/pig/commit/1c6f52401accc8ad6d7e8ab51248895632d7629b)
after the [v1.8.1 CI run](https://github.com/pgsty/pig/actions/runs/33747971725) passed.

The removal refinement follows Pigsty's pinned
[`pg_rm_pkg` default](https://github.com/pgsty/pigsty/blob/bc5c20b22081e6fffe43fd068a6682c34fc333e4/roles/pg_remove/defaults/main.yml)
and [remote target registration](https://github.com/pgsty/pigsty/blob/bc5c20b22081e6fffe43fd068a6682c34fc333e4/roles/pg_exporters/tasks/main.yml).
Regression checks must cover package retention for clusters and instances, explicit package
uninstall, and the actual Ansible arguments used to remove a remote target. These checks verify
the wrapper contract; they do not establish deployment or a released PIG artifact.

The execution refinement requires terminal-file-descriptor checks, SQL-file failure propagation,
caller-relative paths, startup-file-independent enumeration, status exit parity, and Cobra
reparsing of generated target commands. Include large-output tests that distinguish diagnostic
streaming from complete data capture. These acceptance requirements do not establish a release.

The 2026-11-12 implementation is pinned in
[PostgreSQL target isolation and validation](https://github.com/pgsty/pig/commit/07a383722c56c075629ed95a2f37608f06da32c2),
[restore option boundaries](https://github.com/pgsty/pig/commit/7911b96f0849e5f311cf4810dd9df920b40c9310),
[automatic package trust](https://github.com/pgsty/pig/commit/595a74179c9a5eff45c31895b9945cfff3058a18),
[installation paths](https://github.com/pgsty/pig/commit/5216ba893dc06a2c7f949ed5fb1d6daf70ac353f), and
[file permissions](https://github.com/pgsty/pig/commit/324e0ed14ee3289f6e2f35e5bd7f3d76ff8961ec).
Regression tests invoke real `postgres -C` to verify the selected directory, authentication files,
and port, including inherited include files and special characters. Linux PostgreSQL 18.6 acceptance
also checks private PGDATA, process identity, cross-user writes, and connection-target isolation.
The 2026-11-10 through 2026-11-12 refinements are included in [v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0), built from [`365bf12`](https://github.com/pgsty/pig/commit/365bf1282fdb2319e2367740e792ba59bcc04d04) by the successful [release workflow](https://github.com/pgsty/pig/actions/runs/43128433510).

The 2026-11-27 refinement is implemented in local revisions `4fe582c6d49064b4fcb686bbcd0b63fe55e79111` and `9e99b4d9980ea271c2296a8b8adbdf5465bc178d` (merged in `8b191e3cd3bb57d14d612cd0b56ffc6779f1d46e`), covering `initdb` preflight and private-argument retry hints, caller-relative fork/pgBackRest/PITR paths, classified pgBackRest failures, and PITR stopped-Patroni reporting.

On 2026-12-03, the named restore-point drill ran on local revision `c566ce921107` with PostgreSQL 18.7 and pgBackRest 2.60.0. After a full backup, the source committed one row before the restore point and one after it. The drill restored a side instance with `--no-restart` and started it separately. Replay paused with only the first row, while the source still contained both. An in-place restore with `--delta` then paused at the same point with only the first row. [Recovery drill](/pitr/#verify-a-restore-point)

On 2026-12-04 a Debian container exercised text, JSON, and YAML. A refusal and a preview left the original files intact. Confirmed removal deleted the selected `.list` and reported the retained `.sources`. Structured refusal returned `111001` (exit 7) with retries preserving the modules and `--update`. The zero-operand backup moved the same files listed by its preview. [c025d8a](https://github.com/pgsty/pig/commit/c025d8a1691e0f601793309f3c474f5a1afdfcb1)

On 2026-12-12, [`1312ffa`](https://github.com/pgsty/pig/commit/1312ffa2e0e1a447620e3534a21a9d81986502e5) and [`e8691ca`](https://github.com/pgsty/pig/commit/e8691cadd83eeb10cbc5aad0dbfc782bb3b28753) passed `go test ./cmd ./cli/postgres ./cli/pgbackrest ./cli/pitr`
in the local tree at [`b74a010`](https://github.com/pgsty/pig/commit/b74a01045cc821a095c2ed88c06f645f62e142b1). Recorded child arguments checked repack targets and the pgBackRest
path. A disposable PostgreSQL 18.7 instance confirmed that three database names differing
only by leading or trailing spaces each received one `ANALYZE`. The recovery tests covered
both path orders and a clock crossing midnight. They did not perform a live restore.

On 2026-12-13, local tests covered [instance control](https://github.com/pgsty/pig/commit/9eee6c557f27ed96f222e74c1c82d22ddca8a4ba), [backup queries](https://github.com/pgsty/pig/commit/d9b3146f033144f4c26746465231e592c50bd45f) and [backup verification](https://github.com/pgsty/pig/commit/fd742651e26ac187ad97b3ff43f34287188eb510).
Instrumented substitutes recorded child arguments, call counts and exit status across four output formats.
Promotion required confirmation. For a stopped instance, the text command deferred to `pg_ctl` after confirmation
and the structured command stopped before invoking it. Invalid shutdown modes exited 2 even with `--plan`.

A text backup ran once with no follow-up query. In machine formats, a successful backup followed by an empty result
produced one backup call, one query, code `140802`, exit status 1 and a read-only next action.
These checks did not exercise a live backup repository.

On 2026-12-15, side restores with both commands reproduced the mismatch on PIG v1.14.0, pgBackRest 2.60.1 and PostgreSQL 18.7.
The plan and result showed `02000`. The replay log and restored rows showed that recovery paused after transaction 1024.
After the fix, `go test ./cli/pgbackrest ./cmd -run XID -count=1` verified that both `--plan` and `--yes` reject the padded value with exit 2.
Both commands restored through transaction 2000 with `--xid 2000` using the same backup and WAL.

## Current status {#status}

Use `pig pb restore` when you intentionally want the pgBackRest primitive and [`pig pitr`](/pitr/)
when you want the managed recovery workflow. See the command reference pages for current syntax and platform requirements.
