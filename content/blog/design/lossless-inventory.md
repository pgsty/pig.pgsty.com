---
title: "Edit the Declaration, Preserve the Document: Lossless Pigsty Inventory"
linkTitle: "Lossless Inventory"
date: 2026-07-18
lastmod: 2026-12-16
description: "Why pig inventory separates YAML semantics from source bytes so scoped edits can preserve comments, ordering, anchors, and formatting."
tags: [inventory, sty]
weight: 50
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-07-18<br>
> **Status:** Implemented and released in [pig v1.6.0](/release/pig-1.6.0/); the 2026-10-16 to 2026-10-17 refinements shipped in [pig v1.10.0](/release/pig-1.10.0/). PostgreSQL host identity inheritance and named database schemas shipped in [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0).<br>
> **Earlier refinements:** The 2026-11-12 CMDB scalar fixes from [`f569d0d`](https://github.com/pgsty/pig/commit/f569d0d4f75e39942baf393a224f21a617b29699) are Released in [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0). Multiline editing and export checks shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0).<br>
> **Cluster identity and primary counts:** Implemented in [`40c1da1`](https://github.com/pgsty/pig/commit/40c1da1899bd4f6ec9af7364eaded52799c19807) on 2026-12-12.<br>
> **Declaration summary and draft classification:** Implemented in [`a30cb3d`](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713).<br>
> **Node table and module details** were implemented in [`497487a`](https://github.com/pgsty/pig/commit/497487a7de963ddaa37b4f96ffea5a8e7cdd6f09) on 2026-12-13.<br>
> **Multiple selections and named clusters across modules** were implemented in [`a756bc4`](https://github.com/pgsty/pig/commit/a756bc43d2306061a2ea82aed0e4ba9a4cf4aee4) on 2026-12-13.<br>
> **PostgreSQL parameter and object validation** is implemented in [`a8b0e17`](https://github.com/pgsty/pig/commit/a8b0e17c7b09bed89910c32e5451256244961238).<br>
> **Command names** implemented on 2026-12-13 in [`3c49786`](https://github.com/pgsty/pig/commit/3c49786d707eaad6bcc4125284f636f6e48e7598). [`inv info`](/inventory/#inv-status-list-show) identifies the source, [`inv desc`](/inventory/#inv-desc) describes declared instances and [`sty check`](/sty/#sty-check) checks deployment readiness.<br>
> **Inventory validation, summaries and command names:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0).<br>
> **2026-12-15 revision** Static group coverage, typed comparison and coordinated writes. Released in [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1).<br>
> **Current reference:** [`pig inventory`](/inventory/)<br>
> **Scope:** Static Pigsty Inventory inspection, scoped editing, validation, comparison, and safe writes.

## Decision {#decision}

PIG treats `pigsty.yml` as both a semantic declaration and a human-maintained source document.
Semantic parsers determine what the Inventory means; the original bytes remain authoritative for
how it is written. Scoped edits replace bounded source ranges and then reparse the complete
candidate before an atomic write.

This avoids a common YAML-tool failure: a logically correct edit that silently rewrites comments,
key order, quoting, anchors, block scalars, or line endings across the entire file.

## Context {#context}

Pigsty Inventories are long-lived operational assets. They contain topology, tuning, credentials,
comments, examples, anchors, and locally meaningful ordering. A conventional parse-mutate-serialize
cycle can produce a valid but unreviewable diff and may change constructs the operator never
selected.

At the same time, raw text editing without semantic validation can put invalid or contradictory
configuration on disk. The design needed source fidelity and whole-document correctness together.

## Alternatives considered {#alternatives}

- **Round-trip through one YAML serializer.** Rejected because no selected serializer preserved the
  full source contract byte-for-byte across the real Pigsty corpus.
- **Use regular expressions for YAML.** Rejected because quoting, comments, aliases, block scalars,
  and nested collections make text-only semantic decisions unsafe.
- **Edit only a normalized generated copy.** Rejected because the active Inventory is operator-owned
  and would still diverge from the generated representation.
- **Allow every node type to be replaced.** Rejected because anchors, aliases, tags, and block
  scalars need stricter handling than ordinary mappings and scalars.

## Contract {#contract}

For PostgreSQL parameters, validate each declaration against the template that consumes it.
The [instance template](https://github.com/pgsty/pigsty/blob/7b92e3055d5a22702cf6f02d2560815469a51946/roles/pgsql/templates/postgresql.auto.conf)
accepts a plain parameter name or a single extension prefix. SQL settings can have more components, as in
[Supabase](https://github.com/pgsty/pigsty/blob/978fc4424186139ae5970e44d9c5664d651e4d9d/conf/supabase.yml).
Both consumers need scalar values. A static check cannot establish which settings an installed extension supports.
For a malformed key, point to the enclosing mapping and the key's source range without echoing the key.
Keep separate diagnostics for distinct source locations even when the redacted paths match.

Check business user names and states against the [user task](https://github.com/pgsty/pigsty/blob/359c2d6c70b07daac90c23ab84ea6aa41a37ca1e/roles/pgsql/tasks/user.yml).
Only warn about missing passwords for login users being provisioned. Check database states against the
[database task](https://github.com/pgsty/pigsty/blob/5fb28e5c05a334c480a9e912a870485b8ffde555/roles/pgsql/tasks/database.yml)
and creation options and extension declarations against the [SQL template](https://github.com/pgsty/pigsty/blob/7b92e3055d5a22702cf6f02d2560815469a51946/roles/pgsql/templates/pg-db.sql).

The [slim playbook](https://github.com/pgsty/pigsty/blob/21ce11922597e0ac2bfbfef8fc065f99de271f1b/slim.yml)
supports PostgreSQL with etcd and no infrastructure group. In that case, a missing `infra` is informational.
Keep the warning for other inventories. Static validation cannot determine which playbook the operator will run.

Check TLS group conflicts against the nearest declared `pg_parameters` map as a whole. A host may replace the group map.
Only a known, non-null setting establishes a conflict. The [Patroni template](https://github.com/pgsty/pigsty/blob/40b07e69e5cb3564fb3cad1adfe699ba99961fd0/roles/pgsql/templates/oltp.yml)
skips the cluster setting on PostgreSQL 17 and earlier and in `gpsql` mode. Opaque values remain informational.

The optional Ansible check must fail when no plugin parses the candidate. Ansible can otherwise return success with only implicit localhost.
Set [`ANSIBLE_INVENTORY_ANY_UNPARSED_IS_FAILED`](https://docs.ansible.com/projects/ansible/latest/reference_appendices/config.html#inventory-any-unparsed-is-failed)
only for the validation subprocess. Its host variables and raw diagnostics stay private.

The 2026-12-12 refinement checks the primary count only on complete files. Group distinct hosts by their effective `pg_cluster`. Walk through parents that declare only children. Resolve direct aliases to string scalars for the cluster and role at the use site. An unresolved potential primary can belong to a cluster declared in another group. Report `PIG_PG_PRIMARY_COUNT` for multiple known primaries, or for zero when all members are known. Mark opaque and templated identities or roles `UNVERIFIABLE`. Partial mutation documents may omit members.

For recognized PostgreSQL members, static validation resolves `pg_cluster`, `pg_seq` and `pg_role` through the declared group hierarchy. The closest declaration wins, including an explicit null, which fails validation. A sequence or role default alone does not establish cluster membership. Database schemas accept both names and named mappings.

An explicit Pigsty home selects one deployment even if its directory is missing. Expand `~/` for the option, environment variable and configuration file before resolving the path. The editor matches folded plain scalars to their physical lines, including CRLF, and protects the first key of a compact sequence mapping when deleting it would remove the list marker. CMDB export writes long plain strings on one line and reparses the generated YAML to verify the original declaration. [Home resolution](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [YAML editing and export](https://github.com/pgsty/pig/commit/87d671b20151e2b51724f02ce07bd2c041d174b6)

- duplicate keys and multi-document YAML are rejected;
- selectors address one unambiguous declaration fragment;
- semantic decoding and source-range discovery are separate concerns;
- an edit starts from the exact source revision and fails if the file changes concurrently;
- the edited fragment is normalized only as required for its insertion context;
- the complete candidate is reparsed and validated before commit;
- writes use a same-directory temporary file, sync, rename, and directory sync;
- symlink and unsafe path changes are rejected;
- a successful edit removes group and other permissions, preserving the owner's existing read and write permissions;
- diagnostics, diffs, plans, and structured results omit declaration values unless a command is
  explicitly a raw text surface.

The 2026-10-16 acceptance refinement preserves role-name strings and structured role grants in
`pg_users[].roles`. Editing, serialization, and CMDB export must preserve YAML 1.1 string semantics,
including `"1:30"`; `"010"` is a regression control, not a claim of an earlier defect.
The 2026-10-17 refinement also requires dates and timestamps supplied as strings to remain strings
when loaded by PyYAML. Existing timestamp values retain their source bytes as opaque scalars;
this does not add date arithmetic or normalize the document. Acceptance compares emitted types
with an independent YAML loader, rather than relying only on PIG's own round trip.

[`sty deploy`](/sty/#sty-deploy) and [`do`](/do/) consume the configuration layer's already resolved
Inventory path. Flag and environment relative paths use the caller's cwd, quoted `~/` uses the
user's home, and defaults remain explicit at execution. Missing sources do not fall back.
Static inspection still never executes dynamic sources; Ansible retains its execution boundary.

The 2026-11-12 refinement also quotes `"="`, `"<<"`, and numeric-looking strings such as `"1e1"`.
CMDB export formats canonical JSON numbers for YAML 1.1: ordinary integers remain integers,
floating-point exponents include the required decimal point and sign, and signed or unsigned
64-bit integer values retain full precision. Export still validates semantic equivalence and refuses
values that cannot round-trip. This formatting applies to generated CMDB YAML, not untouched source text.

[`inv desc`](/inventory/#inv-desc) projects distinct IPv4 hosts, direct group members, modules and a bounded set of roles.
Template binding, `sty check` and [deployment preview](/design/sty-deployment-flow/) share these declarations.
`inv desc` never executes Inventory scripts, inspects runtime state or returns arbitrary variables.

The [v1.13.0 CLI](https://github.com/pgsty/pig/blob/v1.13.0/cmd/inventory.go) used `inv status` for source selection.
`inv info` (`i`) follows `ext info` and `repo info`. It reports the selected source even if it is missing.
Keep `status` and `st` as hidden compatibility names. Preserve `pig.inventory.status/v1` and list only public
static Inventory operations in `static_commands`.

`desc` (`d` or `de`) covers both the overview by node and the details of selected modules and clusters.
Use `diff` (`df`) to compare two files without printing their values. Keeping the aliases distinct lets
`d` interpret each argument as a module or cluster even when a file has the same name.
`list` (`ls`) shows YAML paths. `show` (`s`) prints raw YAML, including passwords.
`cmdb` (`c`) still requires a subcommand. `inv c ck` checks the database projection. The controller check
belongs to the [deployment workflow](/design/sty-deployment-flow/#contract).

The default table keeps five columns in a fixed order so readers can compare hosts across files.
Additional modules take space only when declared. A Redis node can run several processes, so the
table shows the node once and `inv d REDIS` expands the port map. A JUICE filesystem can span hosts,
so its name groups the mount declarations. A module selector groups instances by cluster.

A PostgreSQL cluster can share a name with a module. The [Vibe template](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/vibe.yml#L27)
declares a cluster named `pgsql`. Reserving uppercase module names keeps `PGSQL` unambiguous.
Other arguments match an exact cluster label across modules first, then fall back to an uppercase
module name. This includes implicit labels such as `infra` and filesystem names in `juice_instances`.
Ansible groups can differ from cluster identities, and several groups may contribute to one cluster.
Resolve all arguments against the same document before printing, preserving their order and repetitions.

Preserve the existing priority of `pg_cluster`. Service names take precedence over node groups.
For example, the [Vault template](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/demo/vault.yml#L38-L41)
uses `vault` for both `vault_cluster` and `node_cluster`. A service query should still find the
Raft members. Other ambiguous matches fail with the candidate modules, so column order cannot
silently change which service a query selects.

Module ownership follows the [CMDB parameter catalog](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/files/cmdb.sql#L1284-L1297).
Prefix matching would miss Patroni, PgBouncer and pgBackRest settings owned by PGSQL. A built-in
index stores each key's ID, module, section and type. This keeps inspection offline and leaves the
default values out of the binary index. Refresh the index with `go generate ./internal/pigstyparam`
against the pinned Pigsty checkout.

The cluster view starts with the module's explicit `all.vars` entries and replaces each key with
its nearest group declaration, including empty collections, false, zero and null. A host override
belongs on its own row. Showing these layers separately keeps a single host's port or role from
appearing to apply to its peers. Peers that disagree on a displayed setting at the same depth produce `?`.

The text view puts instances first. CMDB sections determine line breaks without adding headings.
Collection sizes keep the module view compact. Each named view expands only fields with a known
shape, such as PostgreSQL user names and Kafka topic sizes. A MinIO account is identified by an
access key, so its summary displays the policy. JuiceFS mount settings omit metadata URLs and
storage options. Compare displayed fields when merging peers so equal counts cannot mask conflicting lists.

The etcd and Vault views derive the required Raft majority from the declared voting members.
An omitted `etcd_learner` follows the [Pigsty role default](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/roles/etcd/defaults/main.yml).
Exclude learners and leave the majority unknown for ambiguous member identities or unreadable
learner flags. No live status is inferred.

The default `pig.inventory.summary/v1` and single-module `pig.inventory.module/v1` results retain their
original fields. A named cluster uses `pig.inventory.cluster/v1` with a single cluster in the same
membership format. Multiple arguments return one `pig.inventory.selection/v1` with ordered `results`.
Position identifies each selection without echoing input or exposing names derived from settings.

The sample address heuristic checks host keys and administrative addresses in `10.10.10.0/24` with final octets
9–19, 21–29, 31–33, 41–43, 51–52, 61–62 or 71–72. Sample credential checks examine scalar values and ignore comments.
Drafts remain editable. On a draft, `sty check` suppresses remote probes and returns `200708` with exit 8 when no other error takes precedence.

Include groups alongside `all` when projecting a complete static Inventory. Traverse them as implicit members of `all` while keeping their original paths for edits.
Count a host once across declarations. Compare mapping keys by resolved scalar identity, including inside sequences. Numeric and quoted string keys can have the same spelling. Equivalent boolean spellings compare equal.

An omitted selector can mean the entire file. Reject explicit blanks before looking up the source. Restrict completion to module names, unambiguous literal cluster labels and addressable keys. Never execute a dynamic source for completion.

An atomic rename alone lets two editors publish changes derived from the same old bytes. For [edits](/inventory/#inv-edit), lock the original file at commit time, recheck its identity and contents and keep the lock through replacement. On contention, preserve the fragment for manual reconciliation. The editor itself runs outside the lock. Writers that ignore advisory locks can still interfere.

## Consequences {#impact}

The editor is more complex than ordinary YAML marshaling, and some syntactically valid fragments
are deliberately refused when source fidelity cannot be proven. The benefit is a reviewable diff:
unselected parts of the Inventory remain byte-for-byte stable, invalid YAML cannot be committed,
and a concurrent edit cannot be overwritten silently.

Inventory can contain custom credential fields, so field names alone cannot reliably identify secrets.
Use `show` for the selected declaration as raw text. Structured inspection and validation results omit arbitrary declaration values.

## Verification and evolution {#verification}

Exercise sibling and nested declarations, numeric keys inside lists, and simultaneous edits in separate processes. For distinct keys, every acknowledged change must survive. Replacing a file with another inode containing identical bytes must also invalidate an outstanding edit.

Run `go test ./cmd -run 'InventoryDesc|InventoryInfoAndStyCheckCLI|InventoryCompatibilityCommandsHidden|StyCheck'` to verify
command visibility, option mapping, result types and exit codes for both spellings.

Compare `pig inv d` and `pig inv d REDIS` on the [full HA template](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/conf/ha/full.yml).
The four Redis nodes declare eleven ports across three clusters. Check the labels against
[Redis monitoring targets](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/roles/redis/tasks/main.yml#L60-L68).
Use [the Vibe template](https://github.com/pgsty/pigsty/blob/693a1601b1b7670b650d89bd06706ac4ed88e9dc/conf/vibe.yml#L108)
to check that `pig inv de JUICE jfs` identifies the mount while hiding its metadata URL.

On Vibe, compare `pig inv d pgsql PGSQL`. Only the first selection should list database and user names.
On full HA, check that `pig inv de pg-meta pg-test ETCD` preserves the requested order. Verify that
an unknown final selector fails the whole query and that JSON and YAML omit the expanded names.
On the [Kafka template](https://github.com/pgsty/pigsty/blob/78795c9275c1b2b81a66135407dd73528522457b/conf/demo/kafka.yml),
`kafka` should fall back to `KAFKA` while `kf-test` expands just that cluster's topics.

The 2026-12-12 validation cases cover nested declarations, instance overrides, encrypted settings, invalid names, and failed edits.
Use the [Pigsty template corpus](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf) to check for spurious warnings on `NOLOGIN` roles.
The pinned legacy validator serves as a comparison. Where behavior differs, consult the consuming roles, including
[PostgreSQL identity](https://github.com/pgsty/pigsty/blob/21ce11922597e0ac2bfbfef8fc065f99de271f1b/roles/pg_id/tasks/main.yml)
and [etcd credentials](https://github.com/pgsty/pigsty/blob/f2326091b5df00d10b7c4c8fb67181d8b7406a03/roles/pgsql/tasks/etcd.yml).

Tests cover ancestor defaults, host overrides, duplicate sequences within a cluster and invalid roles. Schema tests cover both supported declaration forms. [Member identity](https://github.com/pgsty/pig/commit/a2d86ac1288197ca280b8e737a76ea6ba8616ac4) · [Schema declarations](https://github.com/pgsty/pig/commit/e221d8245c510d0df19b05dd80867f9f7300c9c3)

Fixed source commits and regression tests for the committed v1.10.0 refinements cover:
[resolved sources and role grants](https://github.com/pgsty/pig/commit/7be9b2b6cd31603de0e8a564aa5e9859b936b8e3),
[date-like string preservation](https://github.com/pgsty/pig/commit/a3ea1e50befbf412ae1267d57f1dbf1b26dd530d),
[independent YAML consumer acceptance](https://github.com/pgsty/pig/commit/eb3fc1e4ff39318972277fd96626ffa2c449f01d). These refinements shipped in [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0).

The root Inventory contract and existing-CMDB boundary were established in
[`ba6e678`](https://github.com/pgsty/pig/commit/ba6e678), with the implementation landing in
[`ea43858`](https://github.com/pgsty/pig/commit/ea43858). Tests exercise real Pigsty configuration
corpora, byte-identical round trips, scoped replacement, protected YAML forms, concurrent-change
rejection, atomic-write failures, selectors, validation, and secret-free diagnostics.

Later refactors removed legacy options and separated validation stages without changing the
source-fidelity model.

The [2026-11-12 scalar implementation](https://github.com/pgsty/pig/commit/f569d0d4f75e39942baf393a224f21a617b29699)
has exact-integer and CMDB-dump regression tests. With `PIG_TEST_PYYAML` pointing to PyYAML 6.0.3,
the tests independently check the emitted scalar types and values, including the largest unsigned
64-bit integer. Local acceptance passed with this independent consumer.

## Current status {#status}

The static Inventory remains the primary declaration surface. Use the current
[`pig inventory` reference](/inventory/) for selectors, validation profiles, structured output, and
the explicitly experimental CMDB bridge.
