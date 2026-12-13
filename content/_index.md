---
title: "PIG: PostgreSQL package manager"
linkTitle: "PIG v1.14"
description: "PIG is a PostgreSQL extension package manager: resolve and install PostgreSQL 15-19 and cataloged extension packages on EL, Debian, and Ubuntu with one self-contained CLI."
weight: 1
type: home
manual_link: /docs/
cascade:
  # 只把 type: docs 洒到普通页与栏目上。分类法（tags / categories / authors）
  # 的列表页与词条页也是 home 的后代，如果一起被染成 docs，就会落到
  # OINK 的 docs/list.html，丢掉 term 页自己的标题与博客行样式。
  - target:
      kind: '{page,section}'
    type: docs
---

PIG is a command-line package manager for PostgreSQL and its extensions. It selects native package names for your operating system, CPU architecture, and PostgreSQL major version, then uses `apt` or `dnf` to install them.

Start with the [Getting Started](/start/) tutorial, read [why pig exists](/intro/), or jump
straight to [installation](/install/).
