---
title: "From Human-Friendly to Agent-Native: PIG's CLI Contract"
linkTitle: "Agent-Native CLI"
date: 2026-02-12
lastmod: 2026-11-29
description: "How PIG separates terminal text, structured results, execution plans, and environment context."
tags: [cli]
weight: 10
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-02-12<br>
> **Status:** Released in [pig v1.1.0](/release/pig-1.1.0/) and refined in [pig v1.10.0](/release/pig-1.10.0/). The 2026-11-11 output refinements from [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) shipped in [pig v1.11.0](/release/pig-1.11.0/). The 2026-11-29 source also covers collection, output, and package operand validation (Implemented, not yet released).<br>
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

Command tests record calls to `pg_config`. A host-only request and an invalid module each make zero calls. The extensions module reuses a completed scan and retries discovery when the active installation carries partial metadata. [Context collection](https://github.com/pgsty/pig/commit/bb1aaf8017fef223664a7cc29d51c4e1015fe031)

Result and plan printers return destination write errors. Rendering a plan fills the default API version on the output copy, so callers can render the same plan repeatedly. [Rendering and write-error tests](https://github.com/pgsty/pig/commit/2629796369e6a84b71307c4d9cedee3917325af0)

The full `ext info` table uses one current catalog row for its flags, package metadata and
operation commands. Live results stay pinned to the row selected from the current catalog and
rebind through their original lookup index after a same-version catalog reload, while already-collected
JSON/YAML payloads retain their snapshot. Decoding JSON or YAML resets private row pins and matches
exact name, package, and version across both indexes, disambiguating duplicate custom rows by
collected fields (metadata, properties, packages, and operations) and falling back to compact display
on an ambiguous tie rather than guessing.
[Single-row rendering](https://github.com/pgsty/pig/commit/a6c0e7096b6c4915b1e1010f2bd3f773a8d8e059) · [Duplicate-row pinning](https://github.com/pgsty/pig/commit/f6aea6972c0e1182ee013cc27ee6d125873b1f12) · [Decode reset & reload rebind](https://github.com/pgsty/pig/commit/571a788932d494cfa0d7702f1d9902a4b24ca8d4)

`pig install` validates the requested name before alias resolution and the native operands after
expansion. Blank names, a leading `-`, or an APT removal suffix on a package name exit 2 in both
execution and `--plan`. A Debian revision prefix may end in `-`. APT receives `bash=5.2.15-*`
for `bash=5.2.15-`, as one operand. [Version-prefix and removal-modifier tests](https://github.com/pgsty/pig/commit/8b101a3e9e6f0db7ae532dfac0df75242d824d65)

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
[Install operand boundaries](https://github.com/pgsty/pig/commit/47136c8a1be667fc2e8f14c76aaf4d4a7cf5f6f8) · [APT & ext argv guards](https://github.com/pgsty/pig/commit/195be079d3fc31d547ab23d3e6a5357852c8e847) · [APT removal & empty-expansion guards](https://github.com/pgsty/pig/commit/78fd1bf87c323cc259cff16edcb9e78981613771) · [Import empty-expansion guard](https://github.com/pgsty/pig/commit/2daa86f3bd7ed6bc0ca77bfa398cf472d91a90c0) · [Read-only `--plan` init](https://github.com/pgsty/pig/commit/31cd6279da3ea546531ef2a6f48caab906834e79)

`ext import` resolves and validates the full request before checking download tools or creating
the destination. An invalid expansion exits 2, including when the output path is unusable or tools
are missing. An entirely unavailable selection exits 6. For a mixed selection the result retains
completed downloads, lists the unavailable names, and exits 1. [Import ordering and partial-result tests](https://github.com/pgsty/pig/commit/a770c21329d90975a17e66c43935909785f67615)

## Current status {#status}

Use the output mode supported by each command. See the [`pig` reference](/cmd/) for structured
results and passthrough behavior.
