---
title: 发布注记
linkTitle: 发布
description: pig 每个版本的发布注记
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

最新稳定版本是 [v{{< param version >}}](/zh/release/pig-{{< param version >}}/)。

`pig` 每个已发布版本的发布注记，从新到旧。各版的安装包见 [GitHub 发布页](https://github.com/pgsty/pig/releases)，提供校验文件的版本也会在该页列出。

升级方法与各平台安装说明见 [安装文档](/zh/install/)。
