---
title: "Address the Pigsty intranet repository over HTTP"
linkTitle: "Intranet repository address"
date: 2026-12-03
lastmod: 2026-12-03
description: "The local module connects to an admin node over HTTP on EL and Debian. Offline bootstrap registers a directory on disk."
tags: [repo, catalog]
weight: 91
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-12-03<br>
> **Status** Implemented in source commit `1b6e677`.<br>
> **Current reference** [Adding repositories](/repo/#repo-add) and [offline bootstrap](/repo/#repo-boot).<br>
> **Scope** The repository address in `pig repo add` and `pig repo set`, including the built-in `local` module.

## Decision {#decision}

Use the same HTTP endpoint for the built-in `local` module on EL, Debian and Ubuntu. The caller supplies the admin node's IPv4 address with `-I` or `--admin-ip`. The default is `127.0.0.1`.

## Context {#context}

In v1.11.0 the EL catalog pointed to `file:///www/pigsty`. Its Debian counterpart contained the Pigsty template variable `${admin_ip}`. Ansible resolves that variable in a Pigsty deployment. Standalone PIG passed it through to APT, which tried to resolve the literal hostname. [EL catalog](https://github.com/pgsty/pig/blob/365bf1282fdb2319e2367740e792ba59bcc04d04/cli/repo/assets/repo.yml#L2) · [Debian catalog](https://github.com/pgsty/pig/blob/365bf1282fdb2319e2367740e792ba59bcc04d04/cli/repo/assets/repo.yml#L48)

## Alternatives {#alternatives}

A file URL on both platforms would require each client to have its own copy of the repository. Switching EL from file to HTTP only when the flag is present would give an explicit `-I 127.0.0.1` a different meaning from its default.

## Contract {#contract}

PIG matches catalog signing policy against the original definition and selects the regional URL. It replaces the literal `${admin_ip}` token before checking APT trust conflicts or writing the module file. Fixed URLs retain their configured addresses. The intranet entries use `trusted=yes` on APT and `gpgcheck=0` on EL.

`repo boot` registers the extracted directory through a file URL. It can run before an HTTP server is available. Both workflows write the same per-platform `local` module file.

## Impact {#impact}

On EL, `repo add local` writes the HTTP source from the built-in catalog. Without `-u`, this can run before the HTTP server starts. An existing catalog that explicitly names `file:///www/pigsty` keeps its filesystem source and its historical trust setting. To adopt the HTTP endpoint, replace that entry with the template or refresh a stock catalog after upgrading the CLI. Older PIG binaries lack the token expansion.

## Verification {#verification}

The focused tests and Linux acceptance binary use source revision `1b6e677a0e5502f50a78de3e2ea3c8999e4c47e1`.

```sh
go test ./cli/repo ./cmd -run 'Test(LocalRepoAdminIP|InvalidRepoAdminIP|RepoAdminIP)'
probe_dir=$(mktemp -d)
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -mod=readonly -o "$probe_dir/pig" .
```

With a Linux arm64 build, isolated Debian 12 and Rocky 9 clients ran `pig repo set local -I 127.0.0.2 --region default`. APT fetched the package index and DNF fetched primary metadata from that loopback address. Both clients produced identical files for the omitted address and an explicit `127.0.0.1`.

## Status {#status}

The implementation and native package-manager checks are complete. Published versions are listed in the [release notes](/release/).
