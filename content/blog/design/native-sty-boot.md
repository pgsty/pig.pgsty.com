---
title: "Bootstrapping a Pigsty Controller as a Recoverable Transaction"
linkTitle: "Native sty boot"
date: 2026-08-14
lastmod: 2026-12-14
description: "Why pig sty boot resolves sources before elevation, separates hard failures from finishing warnings, and restores repositories after failed setup."
tags: [sty, repo, install]
weight: 90
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-08-14<br>
> **Status:** Implemented and released in [pig v1.8.0](/release/pig-1.8.0/). The 2026-11-11 offline-source refinement from [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) shipped in [pig v1.11.0](https://github.com/pgsty/pig/releases/tag/v1.11.0).<br>
> The 2026-12-11 P-384 SSH refinement is implemented in [`7f38447`](https://github.com/pgsty/pig/commit/7f3844738160cb5805bd74812c643fe01c742319) and shipped in [v1.13.0](https://github.com/pgsty/pig/releases/tag/v1.13.0).<br>
> The 2026-12-12 online signing refinement is implemented in [`4f9a25c`](https://github.com/pgsty/pig/commit/4f9a25c62986cd537635cfaf789b210ecd6fb6d1).<br>
> **Project selection:** Implemented in [`20fb724`](https://github.com/pgsty/pig/commit/20fb7241046fe91d14d0f00972b18904c681a588).<br>
> **Online signing and project selection:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0).<br>
> **Current reference:** [`pig sty boot`](/sty/#sty-boot)<br>
> **Scope:** Preparing a Pigsty controller and its package sources; not deploying a database cluster.

## Decision {#decision}

`pig sty boot` should be one native, failure-aware controller bootstrap workflow. It resolves an
explicit source before privilege elevation, prepares online or offline repositories, installs only
the required controller packages, proves Ansible is usable, and performs bounded finishing checks.

Repository replacement is transactional: definitions are backed up and restored when package
setup fails. Optional conveniences may warn, but invalid explicit input, package failures, and an
unusable final Ansible environment are hard failures.

## Context {#context}

The previous command delegated to a shell bootstrap script. That made source selection, download,
sudo boundaries, repository rollback, error classification, and structured automation difficult to
observe. A present `ansible-playbook` binary could also be mistaken for a usable environment even
when its Python dependencies were missing.

Offline installations added another ambiguity: an already ready controller may still need a local
repository prepared for later nodes.

## Alternatives considered {#alternatives}

- **Continue invoking the legacy script.** Rejected because PIG could not own the transaction or
  explain partial failure reliably.
- **Require the entire command to start as root.** Rejected because explicit downloads and source
  validation do not need privilege and should happen before one bounded elevation.
- **Treat an Ansible binary as readiness.** Rejected because the executable may use a Python
  environment missing required modules.
- **Skip repository work when Ansible is ready.** Rejected because staging an explicit offline
  source is an independent requested effect.
- **Make every finishing check fatal.** Rejected because locale convenience, localhost SSH repair,
  or tree initialization can fail without invalidating an otherwise usable controller.

## Contract {#contract}

- explicit local paths and URLs are validated and never silently fall back to online mode;
- automatic offline sources must pass ownership and permission checks;
- the 2026-11-11 refinement follows Pigsty's current offline-bundle default, falling back to
  the legacy location only if the default does not exist; explicit paths never fall back, and
  an unsafe or unreadable default cannot be hidden by choosing another package;
- a committed local repository can take precedence over a selected package;
- download and restricted archive extraction use native bounded implementations;
- offline bundles require a `pigsty/repo_complete` sentinel; additional roots are preflighted and
  renamed before `pigsty`, while conflicts and interrupted residue fail closed for manual cleanup;
- privilege elevation happens once after source resolution and can be disabled or made
  non-interactive;
- overwritten repository definitions are recoverable on setup failure;
- readiness executes Ansible and checks the Python modules it will use;
- the result distinguishes ready, offline, online, and existing modes;
- hard failures and finishing warnings are separate structured fields;
- bootstrap does not claim that Pigsty deployment has succeeded.

Online bootstrap reuses [repository signing keys](/design/repository-signing-keys/#contract) for `node` and `pigsty`.
An upstream catalog cannot opt bootstrap out of verification. Missing or unusable keys, disabled verification
and source trust conflicts stop the operation before repository backup, writes or package installation.
The cache refresh fallback under `--keep` applies only after the signing policy check. Unrelated retained sources
are outside this check. Offline bundles rebuild their indexes locally and retain their local trust policy.

The P-384 default applies when localhost SSH repair needs a new key. Reuse the first usable
key pair in ECDSA, Ed25519, RSA order. If only a usable private key remains, recover its missing
public key. Generate an ECDSA P-384 pair only when both `id_ecdsa` paths are free. A conflict
that prevents repair produces a warning and preserves the existing key material.

Even when boot elevates through `sudo`, the invoking account generates keys and edits
`authorized_keys`. Existing authorizations retain their options, and commented-out keys stay disabled. [OpenSSH authorization file format](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT)

Only one boot process can repair the same SSH directory at a time. A competing repair
reports a warning and can be retried after the first finishes.

Explicit `-H` and `-p` on `sty init` must resolve to the same directory. Refreshing an installation retains `ansible.cfg` to preserve Inventory selection.
On `boot`, `-p` identifies the offline package. Forward the invoking user's selected Home across sudo.
An unavailable selected directory prompts initialization at that path. Implicit initialization of the invoking user's default project is reserved for callers without a selection.
See [deployment scope](/design/sty-deployment-flow/) for the next action.

## Consequences {#impact}

The native workflow is larger than a script launcher, but its side effects and rollback state are
visible. It can stage offline content on an already usable controller and gives automation a
stable result without hiding optional problems.

After bootstrap, generate the Inventory, deploy the selected services, and check their status.

## Verification and evolution {#verification}

The native implementation landed in
[`222616e`](https://github.com/pgsty/pig/commit/222616e) and was refined in
[`74e084e`](https://github.com/pgsty/pig/commit/74e084e). Tests cover source precedence,
permission checks, restricted extraction, sudo re-exec, repository rollback, locale recovery,
Ansible/Python readiness, localhost SSH, initialization, warning classification, and structured
results. The release page records delivery in v1.8.0.

The offline-bundle refinement in
[`8fa3abb`](https://github.com/pgsty/pig/commit/8fa3abb136ac5afeb9c58e24383c7b575a42c3b8)
preserves multiple validated top-level repositories and retains the `repo_complete` marker.
It shipped in [v1.8.1](/release/pig-1.8.1/). The 2026-11-11 automatic-source precedence refinement is implemented in [`a95f37f`](https://github.com/pgsty/pig/commit/a95f37f7af430c447953537dd70bdd5b77030a20) with regression tests for primary offline-bundle selection, legacy-path fallback when absent, and non-fallback on unsafe or unreadable primary candidates.

Pigsty adopted P-384 for newly generated localhost keys on 2026-12-10. PIG v1.12.2 still
generated RSA-2048. [Pigsty bootstrap change](https://github.com/pgsty/pigsty/commit/d6fa2315258e5046b62b8922de540c3a836aaa8c)
and [PIG v1.12.2 source](https://github.com/pgsty/pig/blob/v1.12.2/cli/sty/boot_ssh.go#L175-L181).

Run `go test -race -count=1 ./cli/sty -run LocalSSH` at the P-384 implementation revision.
The tests check the generated key with OpenSSH, exercise reuse of existing identities and
verify that restricted entries and concurrent repairs produce no duplicate authorization.

The online signing tests cover APT and EL sources and verify that `--keep` stops on a signing failure.
Run `go test -count=1 ./cli/repo ./cli/sty -run "Test(SignedBootstrapRepositories|OnlineBootStopsOnSigningFailureEvenWithKeep)"`.

## Current status {#status}

`pig sty boot` prepares the controller. Run deployment separately after configuring the Inventory.
See [`pig sty`](/sty/) for source modes, environment controls, and next steps.
