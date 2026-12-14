---
title: "From Human-Friendly to Agent-Native: PIG's CLI Contract"
linkTitle: "Agent-Native CLI"
date: 2026-02-12
lastmod: 2026-12-14
description: "How PIG separates terminal text, structured results, execution plans, and environment context."
tags: [cli]
weight: 10
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-02-12<br>
> **Status:** Released in [pig v1.1.0](/release/pig-1.1.0/) and refined in [pig v1.10.0](/release/pig-1.10.0/). The 2026-11-11 output refinements from [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) shipped in [pig v1.11.0](/release/pig-1.11.0/). The collection, output, and input validation refinements through 2026-12-05 shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0).<br>
> **2026-12-12 and 2026-12-13:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0). See [verification](#verification) for the revisions.<br>
> **Current reference:** [`pig` command overview](/cmd/)<br>
> **Scope:** PIG-owned commands and their machine-consumption contract; opaque passthrough commands keep their native interface.

## Decision {#decision}

PIG provides terminal text for people and structured results for automation. Commands that produce
stable data expose JSON or YAML and status codes. Supported workflows also expose execution plans.
Transparent passthroughs such as `pig pt` preserve the external tool's output, prompts, and exit status.

## Context {#context}

PIG began as a convenient package-management CLI. As it grew into PostgreSQL, Patroni,
pgBackRest, Pigsty, and repository operations, a human-only interface created several problems:

- automation had to scrape colored prose;
- a zero process exit could hide a failed inner operation;
- destructive workflows could not be inspected before execution;
- an agent had to issue many discovery commands before understanding the host;
- wrappers could accidentally mix subprocess chatter with structured output.

The v1.1.0 design introduced global output selection, stable result objects, execution plans, and
the `pig context` snapshot. Later refactors narrowed these promises to commands that can actually
own them reliably.

## Alternatives considered {#alternatives}

Three tempting approaches were rejected:

1. **Parse human text.** It is fragile across wording, localization, colors, and upstream tools.
2. **Capture every subprocess into JSON.** This breaks interactive programs, streaming output,
   terminal control, and native exit semantics.
3. **Invent one universal result schema.** Package transactions, recovery plans, metrics, and
   context snapshots have different stable data; flattening them loses meaning.

## Contract {#contract}

Unknown commands and flags exit 2 in text, JSON and YAML. Configuration initialization failures exit 8. An unsupported output format exits 1 before output initialization. The corresponding system configuration error is `990701`. A failed package-install preflight makes both the plan and the execution exit unsuccessfully, including when no package manager supports the host. [Exit codes](https://github.com/pgsty/pig/commit/f58d22004af8f220b01a92d18604031134f2787f) · [Install plans](https://github.com/pgsty/pig/commit/cf56d6ca971835b78b2bbcc45bb311270ccbbc74)

The durable contract is:

- text is the default interface for people;
- a command advertises structured output only when PIG owns a stable result;
- structured stdout contains one parseable result, while diagnostics and wrapped-tool output use
  stderr;
- a plan describes intended actions, scope, risk, and expected effects without performing them;
- destructive PIG-owned operations fail closed when confirmation is missing;
- status codes distinguish usage, confirmation, environment, dependency, and execution failures;
- `pig context` provides a bounded environment snapshot rather than forcing consumers to infer it;
- transparent passthroughs retain the upstream contract.

The 2026-10-16 refinements apply the same contract to [`pig ext`](/ext/):

- Availability checks and every summary format share matrix precedence, architecture aliases,
  and the metadata fallback. macOS reports declared PostgreSQL support without promising packages.
  This describes the catalog's package snapshot. Default [build targets](/build/#build-ext) retain
  their metadata and local-installation rules independently of the matrix.
- Partial imports return failure while preserving resolved, downloaded, and unresolved items.
  Completed downloads remain on disk; the operation does not promise an atomic transaction.
- [`pig pe`](/pe/) treats HTTP 4xx/5xx as failure. Error details expose the numeric status and
  standard description, never the response body or server-supplied reason phrase.
- [`pig license issue`](/cmd/#license) explicitly delivers a newly issued credential. Its successful
  structured result preserves the token in `data.captured_output`. Signing-key input is omitted
  from parameters, and raw key-loading errors are replaced with fixed messages at the command
  boundary. Parameter errors and safe signing-key diagnostics remain readable in every output
  format. Other sensitive command wrappers retain full output and error-detail redaction.

The 2026-11-11 accepted refinement requires early error rendering to recognize all supported
output-flag spellings, including `-ojson`, without crossing native argument boundaries. Downloads
send progress to stderr in text mode and suppress it during structured legacy capture; progress
must not appear before the result or in `captured_output`. Bounded legacy diagnostics retain
both the beginning and end, with an explicit truncation marker, so final failure context survives.
Existing sensitive-output redaction still applies to the entire retained diagnostic.

The 2026-12-03 refinement validates extension names before version discovery, mirror refresh, or package operations. A blank name or one starting with `-` rejects the entire `ext add`, `ext rm`, or `ext update` request. Ordinary catalog misses keep their per-extension results. [Extension reference](/ext/)

Errors for invalid database names, role names, session states, query patterns, and exporter hosts identify the field and omit its value. PIG also omits `pg psql -c` input from command hints and result metadata. The caller receives psql's native output. [PostgreSQL reference](/pg/#pg-psql) · [Exporter reference](/pe/#select-an-exporter)

An invalid exporter port exits 2 before an HTTP request in every output format. Zero selects the default port. A connection failure on a valid port exits 1. [Exporter reference](/pe/#select-an-exporter)

The `os_user` field for `build spec` is `current`. PIG initializes the recipe tree in the caller's home directory with that user's permissions. [Build reference](/build/#build-spec)

PIG v1.12.0 omits `args` on commands with zero positional operands and mark repeatable operands as variadic. Native arguments that require the literal `--` separator carry `after_dash: true`. A fork operand that is mutually exclusive with `--list` or `--dst-data` identifies the alternative flag in `required_unless`.

The 2026-12-12 refinement keeps help available on a bare command group. Unknown
subcommands, conflicting flags and invalid log line counts exit 2 so automation can
distinguish an input error from success or an operational failure. Native Patronictl
forwarding and executable parent commands keep their own argument rules.

For [`pig do`](/do/), the two declared operands identify the request. Extra Ansible arguments
can contain private values and the child can echo them. When `pgsql-user` or `pgsql-db`
forwards such arguments, PIG keeps them out of its logs, omits them from `data.args` and
withholds captured output and error details in structured mode. The child receives the
original arguments and its text output still goes to the terminal.

The 2026-12-13 revision requires the same machine result in JSON, pretty JSON, and YAML.
Keep native progress and exit codes where text commands stream a child process. Verification needed for a machine
result must not extend the wait or change the outcome of a native text command. Report each failure once.
[Log snapshots](/cmd/#structured-output) retain record-by-record output.

[Exporter metrics](/pe/#output-and-errors) are query data. Keeping only the head and tail of a diagnostic buffer
would silently discard samples from a successful scrape. Preserve the `captured_output` field and select the lines
directly from the response. Use the shared HTTP client's connection and header timeouts.
A connection timeout must not become a deadline for reading the body. Preserve complete responses regardless of size.

## Consequences {#impact}

This split makes scripts more reliable and lets agents choose commands based on risk and output
capability. It also creates maintenance obligations: every structured field becomes compatibility
surface, stdout purity needs tests, and a wrapper must not promise more stability than the tool it
delegates to.

The output contract follows the command: PIG results for PIG operations, native output for
forwarded tools.

## Verification and evolution {#verification}

Fixed source commits and regression tests for the committed v1.10.0 refinements cover:
[availability and counts](https://github.com/pgsty/pig/commit/863a271a924a1634630247643d9d96200a98572d),
[partial imports](https://github.com/pgsty/pig/commit/a0e9cc477f3834607c03620cb7c77187773218b5),
[exporter HTTP failures](https://github.com/pgsty/pig/commit/2214f598101c82ffb2b3bf2a6a7dd15d6f025483). These refinements shipped in [v1.10.0](https://github.com/pgsty/pig/releases/tag/v1.10.0).

The initial framework shipped with [v1.1.0](https://github.com/pgsty/pig/releases/tag/v1.1.0).
The command-layer consolidation in
[`fb93602`](https://github.com/pgsty/pig/commit/fb93602) later removed duplicated wrappers and
centralized plan and output glue. Patroni subsequently became a transparent passthrough, an
example of reducing PIG-owned structure when the upstream interface is already authoritative.

Tests now cover structured stdout isolation, result rendering, plan behavior, confirmation gates,
and context collection in the packages that own those contracts.

The output refinement in [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) adds process-level argument-error tests and a legacy-wrapper test that
performs an isolated HTTP download and decodes stdout as exactly one result. Diagnostic truncation
tests retain the final failure and drain all input, including after the capture limit.

The command tests in local revision `bb1aaf8017fe` record calls to `pg_config`. A host-only request and an invalid module each make zero calls. The extensions module reuses a completed scan and retries discovery when the active installation carries partial metadata.

Local revision `2629796369e6` tests how result and plan printers return destination write errors. Rendering a plan fills the default API version on the output copy, so callers can render the same plan repeatedly.

The full `ext info` table uses one current catalog row for its flags, package metadata and
operation commands. Live results stay pinned to the row selected from the current catalog and
rebind through their original lookup index after a same-version catalog reload, while already-collected
JSON/YAML payloads retain their snapshot. Decoding JSON or YAML resets private row pins and matches
exact name, package, and version across both indexes, disambiguating duplicate custom rows by
collected fields (metadata, properties, packages, and operations) and falling back to compact display
on an ambiguous tie rather than guessing.
The rendering, duplicate-row and reload tests are in local revisions `a6c0e7096b6c`, `f6aea6972c0e`, and `571a788932d4`. In local revision `8ff1421fa266`, editing a live result leaves catalog dependency lists intact. The edited result uses its own compact display even after a same-version reload.

`pig install` validates the requested name before alias resolution and the native operands after
expansion. Blank names, a leading `-`, or an APT removal suffix on a package name exit 2 in both
execution and `--plan`. A Debian revision prefix may end in `-`. APT receives `bash=5.2.15-*`
for `bash=5.2.15-`, as one operand. Local revision `8b101a3e9e6f` covers both cases.

`ext add`, `ext rm`,
`ext update`, and `ext import` validate final resolved package names before invoking native tools
(rejecting blank names, empty separator-only expansions, leading `-`, APT trailing `-` on
install/upgrade, and APT trailing `+`/`-` on removal); the commands with `--plan` (`pig install`,
`ext add`, and `ext rm`) exit 2 on invalid operands or invalid resolved package names, while unknown
extension names in `ext add --plan` remain reported as not found. With `pig install -n`, raw
operands keep their original boundaries without whitespace or comma splitting or `$v` substitution
(while still trimming surrounding whitespace and parsing `=VERSION`), and normal unmapped fallbacks
keep baseline splitting. `--plan` previews initialize configuration read-only without creating or
changing `~/.pig/config.yml`.
Local operand tests are in `47136c8a1be6`, `195be079d3fc`, `78fd1bf87c32`, and `2daa86f3bd7e`. Revision `31cd6279da3e` covers read-only initialization.

`ext import` resolves and validates the full request before checking download tools or creating
the destination. An invalid expansion exits 2, including when the output path is unusable or tools
are missing. An entirely unavailable selection exits 6. Once kernel preflight passes, a mixed selection retains
completed downloads, lists the unavailable names, and exits 1. Local revisions `a770c21329d9` and `401946c128a9` cover partial downloads and kernel preflight. [Import reference](/ext/#ext-import)

On 2026-12-03, local revisions `b8a63f36f42d` and `401946c128a9` verified install preflight on EL 8 and Debian 11. When the resolver identified an unavailable kernel or package alias, plan and execution returned code `100502` and exit 6. The tests recorded zero package-manager calls even when the request also named an ordinary package. A request for PGTDE on PG 17 returned a usage error, including when whitespace surrounded the extension name. [Install reference](/cmd/#pig-install)

In `7582fe6d624a`, `TestExtPackageCommandsRejectOptionLikeNames` verifies that rejected requests make zero package manager calls. In `6710235c3034`, `TestConnectionInputPrivacy` checks text, JSON, and YAML for input echoes and verifies that callers receive the query result.

In `b2f2b62acf9b`, `pg psql` passes a literal database name as one argument and quotes it when needed in command hints. In `e96797677445`, `go test ./cmd -run '^TestConnectionInputPrivacy$'` checks the exporter port exit codes and input redaction in text, JSON and YAML. The RPM setup and command annotation tests in `9f5038e5afb3` cover the build user's privileges.

On 2026-12-04, `go test ./internal/ancs ./cmd` checked argument serialization in JSON and YAML throughout the public command tree. Focused cases cover repeated `pt set` assignments, native forwarding boundaries, and conditional fork selectors. In a PostgreSQL container, `pg fork --list` returned an empty list and an explicit name with `--list` returned a usage error (exit 2). [0e3b82f](https://github.com/pgsty/pig/commit/0e3b82fdc47c6f3492ff24ab3764c91a7daf34fb) · [49f6911](https://github.com/pgsty/pig/commit/49f69118cac8b58b90fadac2fa6836f18ef548ff)

On 2026-12-12, `go test ./cmd ./cli/do ./cli/ext` at [`b74a010`](https://github.com/pgsty/pig/commit/b74a01045cc821a095c2ed88c06f645f62e142b1) covered ten groups with and
without a misspelled child. An Ansible substitute verified forwarding, redaction and
failure reporting in [`45b1c08`](https://github.com/pgsty/pig/commit/45b1c08068cc8d61cc29b443cbf7fe5026825367). Catalog tests for [`abf784b`](https://github.com/pgsty/pig/commit/abf784b3fd5e49dd968aa04347300103ce3244b1) resolved the installation advice
for available entries on simulated Debian 13 and EL9 amd64 targets. PostgreSQL 18.7
accepted the generated `CREATE EXTENSION "uuid-ossp";` statement.

On 2026-12-13, local tests checked [diagnostics](https://github.com/pgsty/pig/commit/c9c562a9ebddb6749213ff3bd11e644714e00156), [required flags in help](https://github.com/pgsty/pig/commit/e00c427a3dce2072a8a547c640f3010b43bf713b) and [log readers](https://github.com/pgsty/pig/commit/c555985fa9e74ae64e6127cac152ecdf7aba8b5a).
Unsupported YAML and pretty JSON snapshots now report `990101` and exit 2 before the log lookup.
Native patronictl arguments and JSON Lines snapshots retain their own output rules.

A loopback HTTP service returned 5,000 matching samples. The [exporter test](https://github.com/pgsty/pig/commit/521c6e8057b05bcf2a6a81f8d3cb2346a057c582) compared the full set in
text, JSON, pretty JSON and YAML. Separate tests covered invalid ports, cancellation and HTTP errors.

## Current status {#status}

Use the output mode supported by each command. See the [`pig` reference](/cmd/) for structured
results and passthrough behavior.
