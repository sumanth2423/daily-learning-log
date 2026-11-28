---
title: How a B-tree keeps a database index shallow
date: 2026-11-28
tag: databases
summary: Databases group many keys onto one page so a lookup stays a few reads deep, even when the table is huge.
---

A binary search tree is a fine way to search data that already lives in memory. Each comparison throws away half of what remains, and a balanced tree of a million keys is about twenty steps deep. That cost is almost invisible when every node sits a cache line away.

Disk and SSD do not work like that. Storage is read in pages, often 4 KB or 16 KB, and the expensive part is fetching a page, not comparing two keys once the page is in memory. A binary tree turns one lookup into about twenty random page reads. Most of each page is wasted: a node holds one key and two child pointers, and the rest of the page is empty.

A B-tree spends the page. An internal node stores as many sorted keys and child pointers as will fit, so one page read gives the search a fanout of a few hundred instead of two. Height is a logarithm with that large base. A table with hundreds of millions of rows is typically three or four levels tall. The top of the tree stays in memory, and a point lookup becomes one or two real storage reads plus a short scan of the leaf page.

Leaves point at their neighbors, so a range query finds the first matching key and then walks pages in order. That is the shape of a typical index scan: one descent, then sequential leaves.

Writes are the trade. Inserting a key into a full leaf splits the page, and the split can climb toward the root. One logical insert can dirty several pages. Databases accept that write amplification because reads dominate most workloads, and because a deep tree of tiny nodes would make those reads much worse.

The idea worth keeping is the page, not the split rules. Group keys so one I/O throws away almost all of the search space. The cost you are paying is the height of the tree.
