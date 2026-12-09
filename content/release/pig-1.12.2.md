---
title: "pig v1.12.2"
linkTitle: "v1.12.2"
date: 2026-12-09
description: "Citus configuration on PG 19, IvorySQL 19 on EL 8, updated Pigsty package groups, and seven extension version changes."
tags: [catalog, repo, sty, build]
weight: -4
authors: [Vonng]
draft: false
release_url: https://github.com/pgsty/pig/releases/tag/v1.12.2
---

PIG v1.12.2 can generate a PostgreSQL 19 Citus inventory and select the IvorySQL 19 package on EL 8. The bundled catalogs also update the package groups used by Pigsty and add the PGDG 19 non-free repository for x86_64 hosts on EL 9 and 10. [Full changes since v1.12.1](https://github.com/pgsty/pig/compare/v1.12.1...v1.12.2)

## Pigsty configuration {#templates}

`pig sty conf ha/citus -v 19` keeps Citus packages, preload entries, and database extension declarations in the generated inventory. The PG 19 configuration step still removes optional TimescaleDB packages and declarations. This affects inventory generation. Use `pig ext avail` to check package availability separately.

When you pass `-v`, PIG checks the named template before selecting an IP address or running the SSH/sudo preflight. The accepted majors depend on the template:

| Template | Accepted PostgreSQL majors |
|:---|:---|
| `fat`, `rich`, `vibe`, `docker`, `supabase`, `app/supa`, `fork/pgsql`, `demo/demo`, `demo/saas` | 15–18 |
| `ha/citus`, `build/oss` | 15–19 |
| `app/jumpserver` | 16–19 |
| `pg19` | 19 |
| `demo/kernel` | Omit `-v`. Each cluster declares its own major. |

An IvorySQL template that declares PG 19 also accepts `-v 18` to select the PG 18 bundle. [Pigsty configuration](/sty/)

## Kernel packages and builds {#kernels}

- `pig install ivorysql18` selects `ivorysql-18` and `ivorysql-18-contrib`. `pig install ivorysql19` selects the single `ivorysql-19` package, which includes contrib. The unnumbered `ivorysql` alias follows the selected PostgreSQL major.
- On EL 8, `pig ext avail` shows IvorySQL 19 on x86_64 and aarch64. Standard PostgreSQL packages on EL 8 still stop at PG 18. Preview the native package selection with `pig install ivorysql19 --plan`.
- `pig build get ivorysql` selects the IvorySQL 6.0 source for PG 19. The numbered recipes for PG 15, 16, 17, and 18 select IvorySQL 2.3, 3.4, 4.6, and 5.6 respectively. PG 19 source targets are also available as `babelfish-19` (7.0.0 alpha1) and `pgedge-19`. [Build reference](/build/)

## Repositories and package groups {#packages}

The `extra` module adds `pgdg19-nonfree` on EL 9 and EL 10 x86_64. On those hosts, `pig repo info pgdg19-nonfree` shows the definition and `pig repo add extra -u` enables the module and refreshes the package metadata. [Repository reference](/repo/)

Pigsty inventories can use `node-package1`, `node-package2`, `node-package3`, `infra-package`, `infra-addons`, `extra-modules`, and `pgsql-utility` directly as PIG package aliases. The common node group adds `wg`. The common infrastructure lists switch from Certbot and its nginx plugin to `lego`. EL 7 keeps its own package lists. `openbao` and `kes` move from `infra` to `infra-extra`. To inspect the changes for your host before installation, run `pig install node infra-package --plan`.

## Extension catalog {#catalog}

The two bundled copies of `cli/ext/assets/extension.csv` at `v1.12.1` and `v1.12.2` contain the same 632 extension names and IDs. Comparing rows by ID gives 30 changed records, seven of which changed their `version` field. RPM and DEB package versions are listed separately where they differ. [v1.12.2 extension catalog](https://github.com/pgsty/pig/blob/v1.12.2/cli/ext/assets/extension.csv)

| Extension | v1.12.1 | v1.12.2 | Package details |
|:---|:---|:---|:---|
| `db2_fdw` | 18.2.0 | 19.0.0 | Adds PG 19 RPM support. Requires the IBM Db2 client. |
| `edtf_postgres` | 2.0.0 | 2.0.1 | RPM and DEB 2.0.1 |
| `pg_search` | 0.27.1 | 0.28.0 | Adds PG 19. The package drops its pgvector dependency and still requires OpenBLAS. |
| `pg_turbovec` | 2.17.0 | 2.17.1 | RPM and DEB 2.17.1 |
| `plpgsql_check` | 2.11 | 2.12 | RPM 2.12.1, DEB 2.11.1 |
| `redis_fdw` | 2.0 | 2.1 | RPM and DEB package version 3.0.0 |
| `vector` (pgvector) | 0.8.7 | 1.0.0 | RPM 1.0.0, DEB 0.8.7 |

## Upgrading from v1.12.1 {#upgrade}

Run `sudo pig update -v 1.12.2` on Linux and check `pig version`. If you use cached catalogs, back up any edits to `~/.pig/extension.csv` and `~/.pig/repo.yml`. To refresh the catalogs, run `pig ext reload` and `pig repo reload` as the account that uses each cache. Both commands overwrite their cached files. [Installation](/install/) · [Extension catalog](/ext/#ext-reload) · [Repository catalog](/repo/#repo-reload)

Source builds require Go 1.27.5. Release builds use GoReleaser 2.20.5. The Debian 13 Dockerfile requests the published 1.12.2 DEB by default. To build the image against another published version, pass `--build-arg PIG_VERSION=<version>`.

## SHA-256 checksums {#checksums}

```checksums
0f78caba50bb930a7973132d4005f6901fd04ce7ae291a386859358591ea28f3  pig-1.12.2-1.aarch64.rpm
040e2bcb65b68c16135c114bb4a56ac91b6dead9c10e95729f244266664a5e17  pig-1.12.2-1.x86_64.rpm
86b8cb6263a791f07d3e048924873f1770b9a7c65e23ce8f7acf56fe6c99b9db  pig-v1.12.2.darwin-amd64.tar.gz
1639e7052861a5e8de317627639620ab037b5e7f4b061c381ac6c6e6507410b7  pig-v1.12.2.darwin-arm64.tar.gz
701c452c94339d00f6d2571650b259f8b4f3b0b366556166a2ce779bd036aebe  pig-v1.12.2.linux-amd64.tar.gz
a69109e0c2774be82351b6a8e59b5697b3b636a81d050f3174dc4163d977718d  pig-v1.12.2.linux-arm64.tar.gz
490a08727aa82f6d73075d9bb8c51f248eaa75881d914bb21a6e8e49359926ce  pig_1.12.2-1_amd64.deb
58ce39765223dee5a30729e45246e8e2d8e6959f8f20742e6022e655ad85bc77  pig_1.12.2-1_arm64.deb
```

[Download the SHA-256 manifest](https://github.com/pgsty/pig/releases/download/v1.12.2/checksums.txt)

{{< release-card >}}
