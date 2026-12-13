---
title: "Prepare a Pigsty controller with one command"
linkTitle: "sty setup"
date: 2026-12-12
lastmod: 2026-12-13
description: "Compose installation, bootstrap and configuration around one Inventory, preserve existing projects and leave deployment to the operator."
tags: [sty, inventory, install]
weight: 12
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-12<br>
> **Status:** Implemented in [`4f9a25c`](https://github.com/pgsty/pig/commit/4f9a25c62986cd537635cfaf789b210ecd6fb6d1). See the [release history](/release/) for availability.<br>
> **Host and playbook scope:** Implemented in [`6d764c3`](https://github.com/pgsty/pig/commit/6d764c339bebe28905cafcff83640780d14ea004). See [release history](/release/) for availability.<br>
> **Empty PKI directories in release archives:** [`f31be2f`](https://github.com/pgsty/pig/commit/f31be2f28ea64f62d86d64ce1d60531860826211) implements this check. Release pending.<br>
> **Current reference:** [pig sty setup](/sty/#sty-setup) and [Inventory sources](/inventory/#source-selection)<br>
> **Scope:** Prepare one standard Pigsty project on a controller through local verification.

## Decision {#decision}

Use `pig sty setup [CONF [IP...]]` to compose init, boot and conf. All three steps share one Home and use
`pigsty.yml` in that directory. The operator reviews the Inventory and playbook before deploying separately.
Keep the individual commands for other Inventory sources, explicit offline packages and alternate output files.

## Context {#context}

In the [existing commands](https://github.com/pgsty/pig/blob/v1.13.0/cmd/sty.go), `-p` selects an installation directory,
an offline package or an SSH port. [Standalone bootstrap](https://github.com/pgsty/pig/blob/v1.13.0/cli/sty/boot_init.go)
can also initialize the default directory. Simply running the three commands in sequence could create a second project
or generate a file that deployment would never read.

The [source packaging script](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/bin/release)
copies the meta template to the top-level Inventory. A valid file may contain either sample settings or the operator's
active passwords. Permission to generate a new Inventory depends on whether the file existed before this invocation.

## Alternatives {#alternatives}

- Importing every flag would require repeated choices about paths and sources. The standard workflow takes one project and one template.
- Replacing a file based on its name or similarity to a template could rotate production credentials. Preserve it and compare a separate candidate.
- Automatic deployment would combine consent to prepare the controller with consent to change every target host. Require a separate invocation.

## Contract {#contract}

- The first argument selects a template, defaulting to meta. Subsequent arguments supply ordered IPv4 addresses separated by spaces or commas.
  Keep the [template lookup order](/design/native-sty-conf/#contract) and PostgreSQL major constraints.
- `-v` selects Pigsty and `-V` selects the PostgreSQL major. `-m` selects the China mirror and region throughout.
  Generate random passwords by default for new configurations.
- `-p` and `-H` select one directory. Reject conflicting paths. Honor Home environment and configuration precedence, defaulting to `~/pigsty`.
  Reject `-i` and alternate output files. Stop if the active source is ambiguous or points elsewhere. Preserve its selection.
- `--plan` is read-only and identifies checks that need the source archive. Execution requires confirmation, with `--yes` for automation.
  Limit the prompt to the project, key choices and system changes. A refusal prints one cancellation notice and exits with code 7.
  Accept the Pro license separately.
- `--progress=auto` shows four rows on interactive terminals. Update the active operation in place and retain each
  phase's result and elapsed time so even brief steps remain visible. `plain` shows just the summary and `tui` requests
  the live display on capable terminals. Plans and machine output render independently.
  Limit the display to predefined actions and states, release versions and counts. Exclude Inventory values and package
  manager logs. Pause redraws for address selection or sudo authentication.
- Online bootstrap follows the [repository signing contract](/design/native-sty-boot/#contract). Local offline bundles retain their own trust boundary.
- Only bootstrap may elevate privileges. Suppress its implicit installation. Keep the [repository recovery boundary](/design/native-sty-boot/#contract).
  Package, locale and localhost SSH changes may survive a later failure.
- Reuse existing projects and inventories. Reject explicit attempts to regenerate an existing Inventory. `--force` refreshes source files,
  preserves the Inventory, ansible.cfg and PKI, and refuses Git workspaces.
  When generating a missing Inventory, allow the empty PKI directories shipped in a release. Check again before writing.
  Block nested key material, unreadable entries and symbolic links in the PKI tree.
- Verify the complete static Inventory, controller tools and Ansible parsing before publication. Write new inventories with mode `0600`.
  Mark placeholder configurations as unready. Emit one structured result with stages, incomplete work and next actions.
  Exclude declaration values, credentials and raw subprocess output.
- Only consecutive declared host keys take addresses. Excess addresses fail. Remaining sample hosts mark a draft. Confirm capacity against the actual project template.
- Match terminal hints and `next_actions`. Carry explicit or non-default `-H` forward. For a ready new Inventory suggest an optional edit and a separate deployment.
  Require the corresponding installation playbook for `slim` and `infra`. Suggest `deploy --plan` on reuse and only an edit for drafts.

## Impact {#impact}

The default workflow covers standard projects. Dynamic inventories stay with their existing source of truth.
No persistent project marker is needed. A retry never treats an existing file as a sample it just extracted.
Local checks cannot establish remote reachability. Select the playbook explicitly at deployment. See [deployment scope](/design/sty-deployment-flow/).

## Verification {#verification}

Run `go test ./cli/sty -run TestSetupReleasePKIDirectories` to check empty directories and symbolic links.

Run `go test -count=1 ./cli/sty ./cmd -run "Test(Setup|StySetup)"` at the implementation revision.
The tests cover fresh extraction and reruns, template precedence, address conflicts, custom paths, offline repositories, missing consent,
existing inventories and PKI, concurrent edits, failed verification and a single redacted result.
Test doubles verify the privilege boundary and guard against running a deployment playbook.

## Status {#status}

This decision accepts the standard installation workflow from the [PIG 2.0 direction](/design/pig-2-product-direction/).
Catalog locking and runtime diagnostics remain separate decisions. Run [`sty status`](/sty/#sty-status) independently after deployment.
