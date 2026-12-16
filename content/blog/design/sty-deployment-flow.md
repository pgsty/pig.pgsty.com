---
title: "Make Pigsty deployment scope and verification explicit"
linkTitle: "Deployment scope"
date: 2026-12-12
lastmod: 2026-12-16
description: "Distinguish template address slots, declared hosts, playbook targets and observable services after deployment."
tags: [sty, inventory, cli]
weight: 13
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-12<br>
> **Status:** Released in [v1.14.0](https://github.com/pgsty/pig/releases/tag/v1.14.0). Initial workflow implemented in [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64).<br>
> **Service status revision:** On 2026-12-13, [`3368962`](https://github.com/pgsty/pig/commit/3368962722e64fe05f02c8343bab841774fcb9fe) added per-host status and [`d2769c6`](https://github.com/pgsty/pig/commit/d2769c6f2fa7c92e5004bc96a3c405b925a81c5c) added independent checks after deployment.<br>
> **Readiness command** implemented on 2026-12-13 in [`3c49786`](https://github.com/pgsty/pig/commit/3c49786d707eaad6bcc4125284f636f6e48e7598). Use [`sty check`](/sty/#sty-check) before deployment and [`sty status`](/sty/#sty-status) afterwards.<br>
> **2026-12-15 revision** Scope previews, draft guidance and release metadata. Released in [v1.14.1](https://github.com/pgsty/pig/releases/tag/v1.14.1).<br>
> **Current reference:** [Pigsty installation](/sty/), [Declared instances](/inventory/#inv-desc) and [confirmation rules](/cmd/#plan-and-confirm)<br>
> **Scope:** One controller workflow from template selection through post-deployment checks. No saved command history is required.

## Decision {#decision}

Each command answers one operational question. A template determines valid inputs, an Inventory declares intended hosts,
a playbook selects targets and service checks report current observations.
Keep the [setup stopping point](/design/sty-setup/) and the [single-run deployment contract](/design/deploy-progress/).
Reviewing declarations needs no Ansible execution. Repeating a service check needs no redeployment.

## Context {#context}

An address can occur in three groups, several variables and a comment. A replacement count cannot tell us how many hosts were added.
Three supplied addresses may still yield one host. One address for `ha/citus` can leave other members pointing at the sample environment.
Ansible can exit successfully when no hosts match. Even a real playbook run yields limited evidence about the state of services later.

## Alternatives {#alternatives}

- Remember the last template and select a playbook automatically. An Inventory can come from Git, manual edits or a candidate passed with `-i`. The last choice may be stale.
- Run `ansible-playbook --list-hosts` for a preview. Dynamic Inventories and plugins could execute code. A static plan can identify unresolved scope.
- A failed service check could fail the deployment itself. A controller may lack network access to a healthy service.
  A single exit code would encourage automation to repeat a mutating playbook to retry a read-only check.
- A manual check alone leaves a gap between the playbook recap and the first observation. Run the same probes
  automatically on confirmed targets, with an independent command to recheck the Inventory.
- Keeping deployment checks under `inv` would place two file checks side by side. A different controller can change the readiness result for the same valid file. Keep file validation in `inv` and check the controller in `sty`.

## Contract {#contract}

- [`sty template`](/sty/#sty-template) uses the project's template lookup and version rules. Without a template directory it offers labeled examples. `setup` binds consecutive host keys, rejects excess addresses and marks remaining samples as drafts.
- For [`inv desc`](/inventory/#inv-desc), use one row per node, following the [Pigsty home page](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/nginx/index.html.j2#L603-L652). A group preview can hide instances that share a host. Derive display names only from literal identifiers and sequence numbers. Keep group membership and draft details in the structured result.
- [`sty check`](/sty/#sty-check) (`ck`) includes the default [`inv validate`](/inventory/#inv-validate) checks, project layout and local tool checks. Only explicit network or SSH profiles contact targets. `sty status` (`st`) observes running services. Grafana uses `sty gf i` for information and `sty gf ls` for dashboards.
- `sty check` and `inv desc` use the same draft criteria. A draft may pass static validation but fails readiness and suppresses remote probes. The sample address rule is a heuristic. A lab can use the same addresses.
- Next actions retain the selected project and candidate file. Explicit playbook arguments cover `slim` and `infra`. Reusing an Inventory or choosing a template with specific prerequisites suggests a preview first. PIG lists separate playbooks and never executes commands from template comments.
- [`sty deploy --plan`](/sty/#sty-deploy) shares project, Inventory and arguments with execution. Preview reads local files only. Omitting `--plan` authorizes one execution. A complete zero-host recap fails the command. Missing events never trigger a retry.
- [`sty status`](/sty/#sty-status) (aliases `st` and `verify`) derives fixed protocol and health checks from static declarations. It contacts resolved IPv4 host keys with bounded concurrency, time and response size. Disabled checks are skipped. Unresolved checks stay unknown. An empty observation set cannot pass. Patroni checks count leaders per cluster to allow switchovers. Without a usable project CA, a TLS check skips the connection and reports `unknown`.
- After a complete successful recap, restrict the automatic check to the selected playbook and hosts with an observed successful task. Keep unconfirmed targets unknown. Raw text, `--no-status`, incomplete events, invalid static sources and failed runs suppress the probes. If the Inventory content differs from the initial revision, skip all automatic checks to avoid contacting a new endpoint. The per-host service table distinguishes failed observations from missing evidence.
- Labs often use the template addresses for live nodes. Service checks never send login credentials, so sample addresses and passwords affect only pre-deployment readiness. Both automatic checks and standalone rechecks require literal IPv4 host keys. Automatic checks also require a successful task on the host.
- `pig.sty.deploy/v1` separates playbook success from `data.services.status` and individual checks. A service failure never schedules another deployment.
- Structured results use `pig.sty.template/v1`, `pig.inventory.summary/v1`, the existing plan format and `pig.sty.verify/v1`. Deployment previews abbreviate long host lists. Structured results retain members and individual checks while omitting raw variables and response bodies.

Put the project, Inventory, playbook and estimated targets near the start of a text preview. A precise count from partial membership would understate the scope. Defer a target estimate when expanding nested groups or resolving unknown host keys would require Ansible. Preserve complete arguments in copyable commands.

Template detail should surface remaining example addresses and any explicit password choice before setup begins. A draft should lead to inspection, editing and a local recheck of the same file. Carry an explicitly requested Ansible parse through the retry. Request remote probes separately.

For [release listing](/sty/#sty-list) and [downloads](/sty/#sty-get), retain the legacy transcript and add `data.result` only on success. Use the same release filter as the human-readable table. Keep the list source separate from each archive URL because the chosen mirror can differ.

## Impact {#impact}

The [former `inv check` command](https://github.com/pgsty/pig/commit/3b8d35b3ba964aba791a08bbe7df6f0df8f62464)
and its `ck` alias remain hidden compatibility paths. Both paths use the same checks as `sty check`,
with separate flag state and the same `pig.inventory.check/v1` result and exit codes.

Automation distinguishes setup success, `local_ready`, deployment status and verification results. A draft returns exit 8 from `sty check`.
A complete empty recap returns 1 from `deploy`. Standalone `status` returns 1 for failed checks and 9 for inconclusive checks without failures.
A protocol handshake gives no evidence of application access. An open etcd port gives no evidence of quorum.
Backup and recovery retain their own acceptance procedures.

## Verification {#verification}

Compare static targets with Ansible host listing on a trusted fixture. Check a project path containing spaces, an 80-column terminal and a failed download. A failed transfer must never publish a completed archive result.

Run `go test ./cmd -run 'InventoryInfoAndStyCheckCLI|InventoryCompatibilityCommandsHidden|StyCheck'` to verify
command visibility, option mapping, result types and exit codes for both spellings.

Run `go test ./cli/sty ./cmd -run 'Deploy|Status|Verify'` for the status revision. Use loopback services to distinguish
a successful playbook with a failed probe from an unreachable host in the playbook. Check that the selected Inventory
and project CA survive the transition. Replace the file with one that changes only a service port and verify that no request reaches the new port. The [Grafana subpath](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/grafana/grafana.ini.j2)
is fixed. A response cannot choose a new destination.

At [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64), run
`go test ./inventory ./cli/inventory ./cli/sty ./cmd` for host deduplication, drafts, selectors, read-only plans, empty recaps and loopback services.
Set `PIG_TEST_ANSIBLE` to a local `ansible-playbook` to exercise `TestDeployAnsibleCallback`.
With the [Pigsty template snapshot](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf),
compare `hosts` from `pig sty template NAME -o json` with `host_count` from `pig inv desc -i FILE -o json` for each file and cross-check the `--pg` filters.

## Status {#status}

[Inventory projection](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713),
[deployment preview](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19) and
[service checks](https://github.com/pgsty/pig/commit/dfcd85538a734e8be382f42d81890f77a27f9ce4) are implemented.
[File replacement](/design/native-sty-conf/#contract) and [removal confirmation](/design/ops-cli-safety/#contract)
each follow their own operation's contract.
