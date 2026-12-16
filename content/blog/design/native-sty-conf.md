---
title: "Compile, Validate, Then Commit: The Native sty conf Pipeline"
linkTitle: "Native sty conf"
date: 2026-02-18
lastmod: 2026-12-16
description: "Why pig sty conf treats Inventory generation as a bounded compiler pipeline with path safety, structural mutations, secret discipline, and atomic output."
tags: [sty, inventory]
weight: 15
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-02-18; the production contract was finalized on 2026-08-14.<br>
> **Status:** Native pipeline released in [pig v1.8.0](/release/pig-1.8.0/); ordered template lookup is implemented in [`ba771a5`](https://github.com/pgsty/pig/commit/ba771a587ec11a55dd43350cce4e9ce36586b308) and the 2026-11-11 region refinement is implemented in [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20); both refinements shipped in [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0). The locale and inherited-major rules below shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0).<br>
> **Scoped package substitutions:** Implemented in [`40c1da1`](https://github.com/pgsty/pig/commit/40c1da1899bd4f6ec9af7364eaded52799c19807) on 2026-12-12.<br>
> **Replacement consent and candidate files:** Implemented in [`c9f6564`](https://github.com/pgsty/pig/commit/c9f65643711dd72e836f6eb6ba57e707c46a21ef).<br>
> **Package substitutions, replacement consent and candidate files:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0).<br>
> **2026-12-15 revision** Complete validation before publication and explicit probe scope. Released in [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1).<br>
> **Current reference:** [`pig sty conf`](/sty/#sty-conf)<br>
> **Scope:** Generating one validated static Inventory from a trusted Pigsty template; not arbitrary YAML transformation.

## Decision {#decision}

`pig sty conf` should behave like a small compiler: resolve one safe template, parse it, apply a
bounded set of structural mutations, validate the complete candidate, and atomically commit the
output only after every required stage succeeds.

The command does not invoke the legacy `configure` script and does not fall back to raw shell
execution. Its structured result reports selected inputs, effective choices, applied change kinds,
and warnings without returning generated secret values.

The 2026-11-08 extension resolves bare template names in the same fixed order as Pigsty:
root, `ha`, `fork`, `app`, `demo`, then `build`. Resolve once before preflight and mutation;
the selected relative name is the mode used throughout the pipeline and in structured results.

## Context {#context}

Template configuration looks simple until paths, symlinks, multiple IP placeholders, version-pinned
templates, mirrors, proxy environments, generated credentials, and partially valid YAML interact.
A text replacement pipeline can cascade IP substitutions, rewrite unrelated domains, leak secrets,
or truncate the destination after a late validation failure.

The output Inventory may contain administrative credentials, so both file handling and result
rendering are part of the security boundary.

Pigsty groups templates into subdirectories while accepting short names such as `full`. Build
templates skip IP mapping and admin checks. Kernel templates constrain the PostgreSQL major.
Both rules follow the resolved template path.

## Alternatives considered {#alternatives}

- **Call the existing shell configure script.** Rejected because parsing, validation, and result
  semantics would remain outside PIG's control.
- **Use global search and replace.** Rejected because IP and domain values need exact placeholder
  boundaries and simultaneous mapping.
- **Write first and validate afterward.** Rejected because a failed candidate could replace a usable
  Inventory.
- **Accept arbitrary absolute templates.** Rejected because the command should compile known Pigsty
  modes, not become a privileged file copier.
- **Return generated passwords for convenience.** Rejected because structured logs and agent traces
  are not secret-delivery channels.
- **Recursively search every directory or reject every duplicate basename.** Rejected in favor of
  Pigsty's fixed precedence. Explicit paths select a particular template; unrelated directories
  do not acquire short names automatically.
- **Add a hard-coded alias table or use only the basename for special behavior.** Rejected because
  the installed files determine availability, and `app/mssql` must not inherit `fork/mssql` rules.

## Contract {#contract}

The 2026-12-12 refinement limits version substitution to complete Pigsty aliases in package fields, whether the template declares its major or inherits one. It preserves other data and comments. A version change must be idempotent.

Template authors can pin locale values. Configuration supplies defaults only for missing keys. When a template omits the global `pg_version`, a version override rewrites package aliases inherited from the default PostgreSQL major and respects explicit group pins. Password generation also rotates `mysql_root_password`, `mysql_monitor_password` and `mysql_cluster_password` when present. [Template changes and tests](https://github.com/pgsty/pig/commit/28bef587c9b9b56584c5f40a99548b62541587a5)

Kernel templates inherit `pg_mode` from `all` through groups and hosts. A local major declaration for the matching kernel takes precedence over the global default. The original PG 18 PGTDE template keeps its pin, while the PG 19 template also accepts 18. The `fat` template switches instance packages and retains the full set of cached majors. [Configuration reference](/sty/#structural-mutations)

- templates resolve below the Pigsty configuration tree through safe relative names;
- bare names select the first regular file under `conf/`, `conf/ha/`, `conf/fork/`, `conf/app/`,
  `conf/demo/`, then `conf/build/`; explicit relative paths bypass probing;
- leading `./`, the `conf/` prefix, and the `.yml` suffix are optional; traversal components are
  rejected before path cleaning, and invalid selected content does not trigger fallback;
- the resolved mode drives preflight, mutation, and the existing `mode`/`template_path` result
  fields. Legacy root kernel templates use the same version rules as their `fork/` counterparts.
- absolute paths, traversal, path escape, and direct, symlink, symlinked-parent, or hard-link
  source/output aliasing are rejected;
- parsing and IP-collision checks precede external preflight;
- placeholder IPs are mapped simultaneously and unrelated addresses remain unchanged;
- domain replacement matches the exact template token;
- profile, region, proxy, locale, and PostgreSQL-version changes are structural and bounded;
- the 2026-11-11 refinement writes the explicitly selected or detected region even when it is
  `default`, replacing a template's `china` value; the result reports the value actually written;
- generated credentials use one random value per known identifier and expose only identifiers in
  results;
- the complete candidate receives native validation and optional bounded Ansible parsing;
- generation, validation or pre-publication checks can fail without changing the destination. If the directory sync fails after publication, inspect the new file before retrying.
- success writes atomically with mode `0600`.

The [known tokens](https://github.com/pgsty/pig/commit/db70655267159312c31d9b8d98f021f73d1414ce) include `CHANGE_ME_GRAFANA_VIEW` for the Grafana viewer in the MySQL demo. Draft review and generation share these rules.

Password generation and replacement consent are independent. `-g` controls generated values. Replacing any existing file,
including a sample or `-O` candidate, requires confirmation. Unattended replacement requires `--force`. Missing confirmation returns 7.
After validation, stage a private sibling file. Create without replacing an occupied path or recheck the approved revision before replacement.
A detected concurrent edit returns 9. Candidate comparisons retain the active selector for `inv diff`. Candidate edits use `-i` for the new file.

`--pg` and `-v` or `--version` select the same major and cannot be combined. `conf` maps by final octet even across gaps. `setup` accepts consecutive host keys. Report substitutions, declared hosts and actual bindings separately.
See [deployment scope](/design/sty-deployment-flow/) for the distinction.

Require complete Inventory validation after the final template mutation. A fragment can temporarily lack a primary, but publishing that state as ready would contradict [validation](/inventory/#inv-validate). Use the same rule for a locally available setup candidate. Preserve the existing file on validation failure and recheck its revision under the [writer lock](/design/lossless-inventory/#contract) before replacement.

Skip both localhost and admin-address SSH and sudo probes for `conf -s` or `build/*`. Controller preparation during `setup` has its own scope.

## Consequences {#impact}

Use `sty conf` to generate a new Inventory from a known template. Use the lossless
`pig inventory` workflow to edit an existing Inventory.

The resolved template path determines which explicit majors are valid. `ha/citus` accepts 19. `demo/kernel` rejects a global override to preserve each cluster's kernel. The PG 19 IvorySQL template also accepts 18. [Template validation](https://github.com/pgsty/pig/commit/7987b800c3c18fa9f7959d64ddfe1c6411c30d12)

Root precedence preserves existing installations. With the standard grouped layout, `full` and
`ha/full` select the same template, as do `oss` and `build/oss`. Short-name collisions use the
documented order; an explicit path is the stable choice when the template tree contains duplicates.
The resolver does not invent a compatibility alias from `fork/mysql` to `fork/halo`.

## Verification and evolution {#verification}

Test a replica-only template with both absent and existing output files. Verify zero local and admin SSH or sudo probes in skip mode and ensure ordinary templates still follow the configured preflight.

The native configure direction was first recorded on 2026-02-18. The production refinement landed with
[`74e084e`](https://github.com/pgsty/pig/commit/74e084e), and the final contract synchronization
followed in [`adc4260`](https://github.com/pgsty/pig/commit/adc4260). Tests cover traversal and
aliasing, simultaneous IP mapping, domain boundaries, interactive and closed-input selection,
version handling, proxy and region changes, secret generation and redaction, preflight ordering,
validation failures, permissions, and atomic writes.

Ordered lookup follows Pigsty's
[`d3f3aae`](https://github.com/pgsty/pigsty/commit/d3f3aaeeb34c10be967dd34880b67d68f34b26ff).
The PIG implementation is recorded in
[`ba771a5`](https://github.com/pgsty/pig/commit/ba771a587ec11a55dd43350cce4e9ce36586b308),
including the template resolver, pinned-version handling, and accompanying regression tests.
Validation commands are `go test ./...`, `go vet ./...`, and `make docs-check`.
Regression coverage includes precedence, explicit paths, input normalization, canonical result
fields, build preflight/IP behavior, and old and grouped version-pinned templates.

The 2026-11-08 CLI review used all 54 `.yml` entries, including the Supabase symlink,
from Pigsty commit `d3f3aae` above. The command was `pig sty conf MODE -H FIXTURE -r default -s -n -o json -O OUTPUT`.
For each template, its bare, qualified, and `./conf/ha/full.yml`-style spellings produced identical inventories
and canonical results: 162 invocations in total, with bare names also exercised through `-c`.
Missing and invalid modes, source/output aliasing, root precedence, and explicit-path selection
were checked separately. The 2026-11-11 bidirectional `default` region override is implemented in [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) with regression tests covering templates that start with `china` or omit `region`. These checks cover configuration generation, not deployment.

On 2026-12-03, local revision `a16f0300f418` generated inventories using templates from Pigsty v4.6.0 and `181f4facf385`. The older PGTDE template accepted 18 and rejected 19. The newer one accepted both. Both `fat -v 17` inventories retained four cached majors. The current Mongo template generated a PG 19 inventory with a deployment-host DocumentDB package warning.

At `c566ce921107`, `ansible-inventory --list` confirmed that the generated `fat -v 17` inventories kept every `repo_packages` entry in its original order for both template revisions. In a copy of the newer template with an extra instance package, `pg18-gis` became `pg17-gis` and `vendor-pg18-addon` retained its name.

## Current status {#status}

Use `pig sty conf` to generate a new Inventory from a Pigsty template and
[`pig inventory`](/inventory/) to inspect or edit an existing declaration. Current flags, modes,
and preflight behavior live in the [`pig sty` reference](/sty/).
Ordered template lookup and the `default` region override are included in the
[pig v1.11.0 release](https://github.com/pgsty/pig/releases/tag/v1.11.0), with implementation
evidence in `ba771a5` and `a95f37f`.
