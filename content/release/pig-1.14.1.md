---
title: "pig v1.14.1"
linkTitle: "v1.14.1"
date: 2026-12-16T09:39:32+08:00
description: "Check recovery targets, detect YAML type changes, preview deployment scope and inspect Pigsty downloads."
tags: [inventory, sty, ext, pitr]
weight: -7
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.14.1
---

PIG v1.14.1 rejects ambiguous transaction IDs before recovery, catches more changes in Pigsty inventories and reports which Pigsty archive a download selected. [Changes since v1.14.0](https://github.com/pgsty/pig/compare/v1.14.0...v1.14.1)

## Check recovery targets {#recovery}

[`pig pb restore`](/v1.14/pb/#pb-restore) and [`pig pitr`](/v1.14/pitr/#recovery-target) now require a decimal `--xid` from `1` to `4294967295` without leading zeros. PostgreSQL can interpret `02000` as octal and stop at transaction **1024**. For transaction **2000**, use `--xid 2000`.

Check scripts that pad transaction IDs and review the plan again before running a restore. If you previously used a padded ID, check the recovery log and the restored data to confirm where replay stopped. PIG also reports failures to write PITR guidance.

## Review inventory changes {#inventory}

- [`pig inv diff`](/v1.14/inventory/#inv-diff) detects changes in YAML key types, including inside lists. Changing the integer key `6379` to the string key `"6379"` now appears in the diff.
- Shell completion suggests unambiguous selectors from local YAML. If two keys share a spelling, edit the parent mapping. An explicitly empty selector exits with code 2.
- `pig inv edit`, `pig inv cmdb dump` and `pig sty conf` recheck the destination before replacing a file. If another writer changed it, review the current copy before retrying. Command metadata now classifies `cmdb dump` as an action.

## Preview deployments and inspect downloads {#sty}

[Module commands](/v1.14/ops/) and service checks include groups declared alongside `all`. [`pig sty deploy --plan`](/v1.14/sty/#sty-deploy) shows `deferred` when it cannot reliably determine the direct play targets. [`pig sty conf`](/v1.14/sty/#sty-conf) validates the complete inventory before writing it. The `-s` flag and `build/*` templates skip both local and admin-address SSH and sudo probes. `pig sty setup -s` still prepares the controller.

[`pig sty get`](/v1.14/sty/#sty-get) downloads the latest release when you omit the version. In JSON and YAML, `sty list` and `sty get` report the version list source in `data.result.source` and selected releases in `data.result.releases`. For mirror downloads, read each release's `download_url`. The local archive path is in `data.result.path` for `sty get`.

## Packages and upgrade {#upgrade}

The [embedded catalog](/v1.14/ext/#catalog-count) now has 637 entries. It adds `pg_pinecone` 0.15.0 for PostgreSQL 17–19 on supported platforms, with `vector` as a dependency. PIG loads the catalog on demand, aligns package aliases with Pigsty and uses HTTPS for the PGDG APT repository.

On Linux hosts with an RPM or DEB installation, run `sudo pig update -v 1.14.1`, then check `pig version`. A cached catalog may still show an older count. Back up local changes before running [`pig ext reload`](/v1.14/ext/#ext-reload) as the account that uses PIG. See the [installation guide](/v1.14/install/).

## SHA-256 checksums {#checksums}

```checksums
49c79191cb5b1e0bfe84fced8c1fa6b570d16b466bd32c7fbe1f45eaf77a4bbc  pig-1.14.1-1.aarch64.rpm
ab6d5efeed4c4ad823288614615672ffaa4f79e4b8969cb370f747c391dc84dd  pig-1.14.1-1.x86_64.rpm
55e6b45f7eb60fe0e4ae94ae3bc15cc8e5174b36932a1a0524475fb60b00fd20  pig-v1.14.1.darwin-amd64.tar.gz
481ea3f24c20de188fe7fbcd443b0bc442c4192acb788fff62d8d2a41aabc551  pig-v1.14.1.darwin-arm64.tar.gz
1a74a753cb324e6b32fe6338b7bb51c3a860db31142f1006c646eeda4112f1e0  pig-v1.14.1.linux-amd64.tar.gz
60fe782f731787f30e1cb2380e49809840d0fe48a2c3a4e84784ab218765c3cd  pig-v1.14.1.linux-arm64.tar.gz
c9170d639747bebacef07e8bbaeec42c787cc1b8eee75356cd7911be92a291d6  pig_1.14.1-1_amd64.deb
32f225cd7eade1fbfde260d0d823b7638704cb2d6399a18d9385c5638366d9cf  pig_1.14.1-1_arm64.deb
```

[Download the SHA-256 manifest](https://github.com/pgsty/pig/releases/download/v1.14.1/checksums.txt)

{{< release-card >}}
