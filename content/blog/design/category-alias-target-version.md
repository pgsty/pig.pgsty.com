---
title: "Target PostgreSQL Versions for Category Aliases"
linkTitle: "Category Alias Target Versions"
date: 2026-11-06
lastmod: 2026-12-26
description: "Use the requested PostgreSQL major when dynamic category aliases select extension packages."
tags: [catalog, ext, install]
weight: 97
authors: [Vonng]
draft: false
---

> **Decision date:** 2026-11-06<br>
> **Status:** Target-major selection shipped in [v1.10.4](https://github.com/pgsty/pig/releases/tag/v1.10.4). Request-scoped category expansion shipped in [v1.12.0](https://github.com/pgsty/pig/releases/tag/v1.12.0).<br>
> **Platform defaults** Released in [v1.15.0](/release/pig-1.15.0/) on 2026-12-26.<br>
> **Current reference:** [`pig ext` category aliases](/ext/#category-aliases)<br>
> **Scope:** Dynamic `pgN-*` and `pgsql-*` category aliases that resolve extension package groups.

## Decision {#decision}

Stable category aliases use the requested PostgreSQL major when evaluating package visibility.
`pgN-<category>` takes the major from the alias, and `pgsql-<category> -v N` uses the same target
major. Package templates are rendered for that requested major after visibility is evaluated.

The catalog remains the source of package names and platform availability. This lets refreshed
metadata describe package splits and version-specific support without adding extension-specific
branches to the alias resolver. The current catalog describes EL PG14/15 pgaudit as
`pgaudit_14`/`pgaudit_15`, PostGIS 3.7 as `postgis37_N`, and the address-standardizer and
PG16+ Tiger Geocoder packages as separate entries.

The Beta PostgreSQL placeholder (`pg20`) keeps its compatibility rule: it borrows the latest stable
matrix (`19`) and retains PGDG-origin entries only, because the catalog does not yet have a matrix
row for that target. Following PostgreSQL 19 GA (see
[PostgreSQL 19 Lifecycle](/design/postgresql-19-lifecycle/)), PostgreSQL 19 uses its own native
matrix rows, unversioned aliases follow the selected major, and retired legacy majors
(`10–14`) fall back to non-fork `rpm_pg`/`deb_pg` catalog declarations once their matrix cells are
pruned.

## Context {#context}

Before this change, `pgsql-*` category aliases evaluated stable targets against the latest stable
catalog row. A command such as `pgsql-gis -v 14` could therefore include a package whose matrix
entry existed only for PG18, such as the Tiger Geocoder. The numbered form, `pg14-gis`, already
used the requested major and produced a different package group.

The same resolver also contained a hardcoded EL pgaudit rename for PG14 and PG15. That rename
reflected historical package names, while the current pgaudit recipes and catalog use
`pgaudit_$v`. Keeping the package rule in code made the alias result stale when the package
metadata was corrected.

## Alternatives considered {#alternatives}

- **Cache expanded groups across requests by catalog address.** Loading new rows into the same
  catalog keeps its address, so the next request can receive an obsolete package list.
  Reusing an expansion within one request needs no invalidation rule.
- **Keep the latest stable template for every `pgsql-*` alias.** Rejected because an explicit
  `-v N` must respect the requested PostgreSQL-major support matrix.
- **Add more extension-specific package exceptions.** Rejected because pgaudit and PostGIS
  package names and support rows are catalog data that can be rendered by the common resolver.
- **Use only RPM/DEB version metadata.** Rejected because the package matrix also records OS,
  architecture, source repository, hidden state, and unavailable cells.
- **Remove Beta borrowing.** Rejected because the current Beta target has no catalog row of its
  own; it continues to need a stable template with the existing PGDG-only restriction.

## Contract {#contract}

- Each install, extension operation, or repository import expands category aliases against its
  selected catalog. Reloading that catalog before the next request makes the new rows visible
  and drops removed rows from the next expansion.
- A stable `pgN-<category>` alias evaluates visibility against PostgreSQL major N.
- A stable `pgsql-<category>` alias evaluates visibility against the command's target version;
  an explicit `-v N` therefore has the same result as `pgN-<category>`.
- Command probing supplies the target first. A zero target inside the alias parser uses the platform default, PG 19 on most supported systems and PG 18 on EL 8. An explicitly numbered alias retains its major.
- Package templates are rendered for the requested target major. Visible leading non-contrib
  entries are deduplicated by rendered package name.
- On a known operating system, a missing matrix cell for an active major (`15–19`) remains
  unavailable. Retired legacy majors (`10–14`) use their matrix cells when present and fall back to
  non-fork `rpm_pg`/`deb_pg` declarations when a cached or custom catalog retains them (the embedded
  PG 15–19 catalog carries no PG 10–14 declarations). Existing unknown-OS metadata fallback behavior
  is unchanged.
- When a Beta target is active, it borrows the latest stable matrix and keeps only PGDG-origin
  entries. This is the sole stable-template borrowing exception.
- The configured OS repository must provide the package named by the catalog; the resolver does
  not migrate an already installed package between historical names.

## Consequences {#impact}

With the v1.10.4 catalog, `pig ext add pgsql-gis -v 14 --plan` and `pig ext add pg14-gis --plan` selected the same PG14 matrix. The PG 15–19 catalog has no PG14 category packages, so both forms now resolve to an empty set. With rows for PG14/15, the historical pgaudit rules produced `pgaudit_14` and `pgaudit_15` on EL. The PostGIS 3.7 catalog rows produce
`postgis37_N` plus the independent address-standardizer and PG16+ Tiger Geocoder packages where
the matrix says they are available.

The behavior is easier to refresh because package-specific naming lives in the catalog. Users still
need a repository containing the selected package, especially for the Pigsty-origin EL pgaudit
PG14/15 rows.

## Verification and evolution {#verification}

Source commit [`7c069dc`](https://github.com/pgsty/pig/commit/7c069dcdc47a9fb51acd56a06dd2a4132723e6dd)
adds regression coverage for the target-version, numbered-alias, default-version, Beta, and
future-major paths in `cli/ext/category_alias_test.go`. Embedded catalog tests in
`cli/ext/catalog_embedded_test.go` cover pgaudit across EL8/9/10 and both architectures, and
PostGIS, address-standardizer, and Tiger Geocoder package resolution across EL and Ubuntu PG14-18.
The catalog changes are in `cli/ext/assets/extension.csv`.

The committed source was checked with `git diff --check`, `go test -shuffle=on -count=1 ./...`,
`go vet ./...`, `go test -race -shuffle=on -count=1 ./cli/ext ./cli/install`, `staticcheck ./...`,
the configured complexity lint, and `deadcode ./...`. The [v1.10.4 tag](https://github.com/pgsty/pig/tree/v1.10.4) contains this implementation; the corresponding [release notes](/release/pig-1.10.4/) record its delivery.

## Current status {#status}

The 2026-12-26 default change applies to an unspecified target. Tests compare `pgsql-gis` on EL 8 with `pg18-gis` and keep explicitly selected versions independent of that default.

The target-version rule is part of v1.10.4. A subsequent change limits cached expansions to a
single request. Its tests reload the same catalog object and exercise concurrent readers of a
fixed catalog. [Source and tests](https://github.com/pgsty/pig/commit/afd874769c16224011ca84cbe7cdf20bfbc6a4c8) · [Current reference](/ext/#category-aliases)
