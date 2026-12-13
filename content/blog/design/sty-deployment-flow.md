---
title: "Make Pigsty deployment scope and verification explicit"
linkTitle: "Deployment scope"
date: 2026-12-12
lastmod: 2026-12-13
description: "Distinguish template address slots, declared hosts, playbook targets and observable services after deployment."
tags: [sty, inventory, cli]
weight: 13
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-12<br>
> **Status:** Implemented in [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64). See the [release history](/release/) for availability.<br>
> **Current reference:** [Pigsty installation](/sty/), [Inventory summary](/inventory/#inv-summary) and [confirmation rules](/cmd/#plan-and-confirm)<br>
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
- Probe remote services on every installation and deployment. Controller connectivity, login privileges and application health have different requirements. Independent checks isolate failures and make retries explicit.

## Contract {#contract}

- [`sty template`](/sty/#sty-template) uses the project's template lookup and version rules. Without a template directory it offers labeled examples. `setup` binds consecutive host keys, rejects excess addresses and marks remaining samples as drafts.
- For [`inv summary`](/inventory/#inv-summary), use one row per node, following the [Pigsty home page](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/infra/templates/nginx/index.html.j2#L603-L652). A group preview can hide instances that share a host. Derive display names only from literal identifiers and sequence numbers. Keep group membership and draft details in the structured result.
- `inv check` shares the summary's draft classification. A draft may pass static validation but fails readiness and suppresses remote probes. The sample address rule is a heuristic. A lab can use the same addresses.
- Next actions retain the selected project and candidate file. Explicit playbook arguments cover `slim` and `infra`. Reusing an Inventory or choosing a template with specific prerequisites suggests a preview first. PIG lists separate playbooks and never executes commands from template comments.
- [`sty deploy --plan`](/sty/#sty-deploy) shares project, Inventory and arguments with execution. Preview reads local files only. Omitting `--plan` authorizes one execution. A complete zero-host recap fails the command. Missing events never trigger a retry.
- [`sty verify`](/sty/#sty-verify) derives fixed protocol and health checks from static declarations. It contacts resolved IPv4 host keys with bounded concurrency, time and response size. Disabled checks are skipped. Unresolved checks stay unknown. An empty observation set cannot pass. Patroni checks count leaders per cluster to allow switchovers. Without a usable project CA, a TLS check skips the connection and reports `unknown`.
- Structured results use `pig.sty.template/v1`, `pig.inventory.summary/v1`, the existing plan format and `pig.sty.verify/v1`. Deployment previews abbreviate long host lists. Structured results retain members and individual checks while omitting raw variables and response bodies.

## Impact {#impact}

Automation distinguishes setup success, `local_ready`, deployment status and verification results. A draft returns exit 8 from `inv check`.
A complete empty recap or failed service check returns 1. Inconclusive verification without failures returns 9.
A protocol handshake gives no evidence of application access. An open etcd port gives no evidence of quorum.
Backup and recovery retain their own acceptance procedures.

## Verification {#verification}

At [`203f5ee`](https://github.com/pgsty/pig/commit/203f5eeaa72e7bb435dda45f8ecc0a45f88d3b64), run
`go test ./inventory ./cli/inventory ./cli/sty ./cmd` for host deduplication, drafts, selectors, read-only plans, empty recaps and loopback services.
Set `PIG_TEST_ANSIBLE` to a local `ansible-playbook` to exercise `TestDeployAnsibleCallback`.
With the [Pigsty template snapshot](https://github.com/pgsty/pigsty/tree/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/conf),
compare `hosts` from `pig sty template NAME -o json` with `host_count` from `pig inv summary -i FILE -o json` for each file and cross-check the `--pg` filters.

## Status {#status}

[Inventory projection](https://github.com/pgsty/pig/commit/a30cb3d2a4ceee4d336d79919e52d06ffb6de713),
[deployment preview](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19) and
[service checks](https://github.com/pgsty/pig/commit/dfcd85538a734e8be382f42d81890f77a27f9ce4) are implemented.
[File replacement](/design/native-sty-conf/#contract) and [removal confirmation](/design/ops-cli-safety/#contract)
each follow their own operation's contract.
