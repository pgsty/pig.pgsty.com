---
title: Release Notes
linkTitle: Release
description: Release notes for every pig version
weight: 40
type: blog
version_shared: true
icon: fa-solid fa-tags
sidebar_root_for: self
sidebar_root_link_self: true
toc_root: true
blog_index: table
blog_index_toggle: true
images: [/images/pig-release.webp]
outputs:
  - HTML
  - RSS
  - print
  - markdown
cascade:
  type: blog
  images: [/images/pig-release.webp]
  outputs:
    - HTML
    - print
    - markdown
  params:
    sidebar_menu_foldable: false
    sidebar_menu_compact: false
    sidebar_expand_levels: 3
---

The latest stable version is [v{{< param version >}}](/release/pig-{{< param version >}}/).

Release notes for every published `pig` version, newest first. Find the packages and any published checksums on the corresponding [GitHub release page](https://github.com/pgsty/pig/releases).

See [Installation](/install/) for upgrade commands and platform-specific instructions.
