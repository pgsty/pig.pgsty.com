---
title: "Showing Pigsty deployment progress from Ansible events"
linkTitle: "Deployment progress"
date: 2026-12-12
lastmod: 2026-12-13
description: "How pig sty deploy tracks a single Ansible run, displays progress and saves the original output for diagnosis."
tags: [sty, cli]
weight: 104
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-12<br>
> **Status:** Event collection implemented in [`e3a8ceb`](https://github.com/pgsty/pig/commit/e3a8cebe66f6ca59f382f316580c56a30522f1b0). Release pending.<br>
> **Static preview and empty recaps:** Implemented in [`f897da3`](https://github.com/pgsty/pig/commit/f897da3a1f8a1c1326c3ae46b579f44c54d3bc19). See [release history](/release/) for availability.<br>
> **Task display revision:** On 2026-12-13, [`5ce4a1d`](https://github.com/pgsty/pig/commit/5ce4a1d0d704ba56fdc55937b4a174f4cc145621) added the host table and repository sampling. [`d2769c6`](https://github.com/pgsty/pig/commit/d2769c6f2fa7c92e5004bc96a3c405b925a81c5c) updated verbosity and post-deployment checks. Release pending.<br>
> **Current reference:** [`pig sty deploy`](/sty/#sty-deploy)<br>
> **Scope:** Progress, terminal output and the recap of one deployment on the controller.

## Decision {#decision}

Ansible owns execution. PIG observes a single invocation with a small embedded notification
callback. Go maps the events to milestones, shows how far execution has reached in the static
plan and summarizes the result. PIG records the native output separately so operators can
investigate a failure without repeating a deployment. This extends the event bridge discussed
in the [PIG 2.0 proposal](/design/pig-2-product-direction/).

## Context {#context}

The [Pigsty deployment playbook](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/deploy.yml)
interleaves node setup and infrastructure. It can skip optional services, and its PostgreSQL
role includes tasks dynamically for users and databases. A replica can spend much longer
starting than the other hosts. During a wait, the operator needs the current task, outstanding
hosts and time since the last event. After a failure they may need a module's diagnostic message
even if they started the run in quiet mode.

Each loop result can displace another host in an event list. During a long package download the same list can
stay silent for minutes. A stable row answers which host is still working. A separate size sample shows whether
the repository is growing between events.

## Alternatives considered {#alternatives}

- Parsing the console transcript would couple progress to callback formatting, language and
  terminal color. The transcript can also contain private module arguments.
- A separate `--list-tasks` run would load the Inventory a second time and still miss
  [dynamic includes](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_reuse.html).
  Task durations vary too much to derive an ETA from the count.
- A separate runner would add installation and version management to every controller.
- An event window helps trace order but makes it hard to follow one host. Keep it available with `-v`.
- A package count cannot predict bytes remaining. The [repository tasks](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/repo/tasks/build.yml)
  download dependencies in batches, and the directory may already contain files.

## Contract {#contract}

PIG runs the selected playbook once from the Pigsty directory with the resolved Inventory.
Starting deployment still constitutes consent. Progress failures must never trigger another run.
A child-only callback search path points to an ephemeral private directory. The plugin uses
Ansible's Python interpreter and the standard library. It needs no change to the playbook or
callback enablement list.

PIG prepends the temporary directory to `ANSIBLE_CALLBACK_PLUGINS`. If that variable is unset
and the configuration may customize the callback path, PIG asks the controller's
`ansible-config dump --format json` for the effective directories. Only the search path is
used. A failed lookup leaves the original configuration intact and disables progress events
for this run. This preserves custom stdout callbacks on older controllers.

Every output mode forwards `SIGINT` and `SIGTERM` to the running `ansible-playbook` and waits for
it to exit. After exit, a descendant holding the event pipe open cannot invalidate a complete
recap. A missing recap still prevents the board from showing success.

The callback indexes the loaded plays and their static blocks, including rescue and cleanup
branches. It matches tasks by Ansible identifier within each play. The bar tracks the furthest
position reached. Empty plays advance to their end. Repeated batches cannot move the bar
backward. Dynamically included tasks and handlers can increase the observed task count
without adding plan positions. Host results and loop items have separate counters.

PIG reserves 100% for a successful process exit and a complete, nonempty recap with no failed
or unreachable hosts. If the plan cannot be read, a parallel strategy is in use or the event
sequence has gaps, PIG shows the observed task count without a percentage. In a parallel play,
interleaved results contribute to the play summary without marking individual steps complete.

The private pipe carries event types, counters, plan positions, a per-run host ID, a host label and task metadata.
The callback reads the original play and task names from their declarations without expanding templates.
Prefer an explicit task tag, falling back to a recognized inherited tag. Milestone classification still uses
known tags and task identifiers independently of the display name.

The callback can extract package names, paths, file metadata, command exit codes, HTTP status codes,
file sizes, recognized service states and item outcomes. The callback accepts loop labels only for literal items and the known repository package list template.
For maps it selects identifying fields only. A rendered name or path can contain a credential even if the field name looks harmless.
Raw maps, rendered loop labels and arbitrary module output can contain credentials and stay off the pipe.
Protected tasks omit names, tags, modules and result details. Events fit within the pipe's atomic write limit.
Go validates display fields again at the terminal boundary.
A validated node name may accompany the address. Prefer the name assigned by the
[identity role](https://github.com/pgsty/pigsty/blob/3bb4d52e5e538b0b53ce558d96cba7e8d267e0c9/roles/node_id/tasks/main.yml).
The callback reads that one fact from the recognized, unprotected identity task. It never forwards a fact map.

Use the Inventory IP address or `localhost` directly. For aliases prefer a literal IPv4 or IPv6
address from the host's own `ansible_host` variable. Fall back to a DNS-style Inventory name
of up to 63 ASCII characters, then to `host #N`. Go validates the label before display. The
callback performs no DNS queries or template expansion. Host IDs keep readiness counts
separate even when two aliases share an address.

The board keeps four columns of milestones. Print the selectable log path above the live region once.
Keep the start time, elapsed time and plan position at the top. Show the task timer and pending count between two rules below
the milestones. The play and original task name sit on the left of the heading and the tag on the right. In a linear task, assign
each host a row on its first event and retain the row through its final result. Keep the module in place.
The latest loop item appears first in its host message and remains visible with the count at completion.
Messages fill the remaining width except for one column reserved to prevent wrapping.
A new task clears the batch. Redraw only changed lines,
compress the overview before hiding hosts and summarize overflow without rotating rows.

During repository downloads the interactive task table may sample the directory with a separate ad-hoc
`ansible` command. Restrict `du -sk` to active direct IPv4 members of `infra` from the same static Inventory.
Accept literal directory components only. Check the initial Inventory revision before each round and pass a private
temporary copy to the YAML inventory plugin. Skip sampling when the source changes or adjacent `host_vars` or
`group_vars` could change the meaning of that copy. A five-second budget limits a sampling round. Cancel it when the
task ends or the deployment stops. Consume only a numeric size matching the host and directory. Never mix
the side command's output with the playbook log or result. Missing samples leave the task timer running.
Show occupied MiB and the change since the first reading separately from plan progress.

The [output levels](/sty/#deploy-verbosity) build on the current task. Each quiet flag removes
another layer, starting with host rows, then the live board and finally the success recap.
Even at `-qqq`, report failed or unknown service checks. These alerts leave the deployment exit code intact.

Lay out the active task and hosts first. Use up to ten remaining lines for recent events (`-v`)
or native Ansible output (`-vv`). Save each validated item message as it arrives so the next
item can update the host row without changing earlier events. Forward each `v` to Ansible.
For text output, `-vvv` streams native diagnostics and `-vvvv` adds connection debugging.
Both behave like explicit `--progress=raw` and skip post-deployment service checks.
JSON and YAML keep the separate service checks and return a single `pig.sty.deploy/v1`
result without the transcript or its path.

The controller saves native stdout and stderr in one private file per run under
`~/.pig/logs/deploy/`. This also applies in quiet and structured modes. PIG checks ownership
and permissions, refuses symlinks in the log directories below the home directory and creates
each file with mode `0600`. A logging error leaves Ansible running and produces a warning in
text mode. Use [`--no-log`](/sty/#deploy-log) to disable this copy.

[Static deployment preview](/design/sty-deployment-flow/) reads the project, Inventory and playbook without a callback or log.
Only execution opens an event channel. Raw and structured modes observe the recap silently. A complete zero-host recap returns `200818` and exits 1.
Unavailable callbacks or incomplete observations preserve the Ansible outcome and never trigger a retry.

## Impact {#impact}

Operators can identify a slow replica directly. Screenshots and plain progress output can
now reveal host addresses and names. The transcript can contain credentials or Inventory
values. It stays separate from PIG's application log. Operators control retention and must
review the file before sharing it.
Only the explicitly requested native displays expose this content on the terminal.

Unknown plays use ordinals. Concurrent strategies show play-level activity.
The callback writes without blocking. Gaps in sequence numbers or a missing recap make
incomplete observations visible. Ansible failure fails the command. A complete recap reporting zero processed hosts also fails the command, even after a successful Ansible exit.
The recap separates failures from rescues and ignored errors.

The last observed readiness result per checked host can be summarized for primaries, replicas
and PgBouncer. A missing check contributes no result. These counts do not cover application
routing, replication health or subsequent changes to service availability. Report the
[post-deployment observations](/design/sty-deployment-flow/#contract) separately.

## Verification {#verification}

Run `PIG_TEST_ANSIBLE="$(command -v ansible-playbook)" go test -count=1 ./cli/sty -run TestDeployAnsible`
to check the event pipe and an actual local `du` sample. The fixtures cover rendered loop values, fixed package names
and a protected task. Check the measured size independently of the playbook exit code.

For the task table revision, run `go test ./cli/sty -run 'TestDeploy(TaskTable|Repo|Verbose)'`.
Check stable slots after out-of-order completions, loop items, retries, a smaller next task and short terminals.
With local connections, delay a download task and grow a test directory between samples. Verify that its
reported delta changes while the plan position and log path stay fixed.

Run `go test ./cli/sty ./cmd -run 'Deploy(DetailLevels|LevelPlans|ServiceOutputLevels|OutputLevels|PlainMilestones)'`
to check all eight levels, native arguments, planned checks, service alerts and structured output.
Compare the same frame at the default level, `-v` and `-vv` to verify that history never displaces
host rows on short terminals.

The [initial board](https://github.com/pgsty/pig/commit/f2c819a9da719765fa0f245a7dfb54a1bbc2d673)
used milestones alone. At [`8013a55`](https://github.com/pgsty/pig/commit/8013a55194571107df253461ba21ca295e9bf5b8),
run the local controller fixture with
`PIG_TEST_ANSIBLE="$(command -v ansible-playbook)" go test ./cli/sty -run '^TestDeployAnsibleCallback$' -count=1`.
It exercises plan positions, dynamic includes, loops, a missing host group, protected tasks,
ignored and rescued failures and an unhandled failure. Run `go test ./cli/sty ./cmd -run Deploy`
to check output levels, window bounds, log permissions and failure handling.
The controller fixture can run in a container using a test binary built with
`CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go test -c -o "$TMPDIR/sty.test" ./cli/sty`.

Linux arm64 container checks on 2026-12-12 used AlmaLinux 9 and 10 (2.14.18 and 2.16.19),
Ubuntu 24.04 and 26.04 (2.16.3 and 2.20.1) and Debian 12 and 13 (2.14.18 and 2.19.11).
Additional checks covered Rocky Linux 8 (2.16.3), Oracle Linux 7.9 (2.9.27), Debian 11 (2.10.17)
and Ubuntu 22.04 (2.12.0). The two oldest Ansible versions came from PyPI. Each controller ran
local fixtures with plain output and a pseudo-terminal. A macOS controller also ran Ansible
2.22.1. These checks cover the adapter and display on each OS.

The [host label change](https://github.com/pgsty/pig/commit/7d5f43321034b2fd2d94220fec6834af11848445)
adds tests for literal and aliased addresses, shared addresses, rejected labels and failure messages.
The updated callback fixture passed on Rocky Linux 8, 9 and 10, Debian 12 and 13, and Ubuntu
22.04, 24.04 and 26.04. The four-host display check used local tasks on Debian 13.

The [callback compatibility checks](https://github.com/pgsty/pig/commit/e3a8cebe66f6ca59f382f316580c56a30522f1b0)
covered those eight controllers plus Oracle Linux 7.9 and Debian 11. All ten passed the
default progress and host label tests with local tasks. With a custom stdout callback in
`ansible.cfg`, seven loaded both callbacks together. On Oracle Linux 7.9 (Ansible 2.9.27),
Debian 11 (2.10.17) and Ubuntu 22.04 (2.12.0), `ansible-config` could not return JSON.
PIG preserved the custom callback on all three. Setting `ANSIBLE_CALLBACK_PLUGINS` explicitly
enabled progress alongside it.

Run `go test ./cli/sty -run 'TestDeploy(CallbackSearchPath|ForwardsTermination|RecapWithInheritedPipe)'`
to check path handling, signal forwarding and the final recap independently of a live cluster.

## Status {#status}

Implemented and verified locally. The [release history](/release/) records which versions ship
this behavior.
