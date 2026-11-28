---
title: Consistent hashing when the set of servers changes
date: 2026-11-27
tag: system-design
summary: Hash keys onto a ring so adding or removing a server moves only a small slice of the data, not the whole cache.
---

A cache that picks a server with `hash(key) % N` is simple until N changes. Add one machine and almost every key maps somewhere else. The fleet is healthy and the hit rate falls off a cliff, because the whole key space was reshuffled.

Consistent hashing puts servers and keys on the same ring. Hash the key to a position. Walk clockwise. The first server you meet owns that key. When a server joins, it takes only the arc between itself and the previous server. When a server leaves, the next one clockwise inherits that arc. Keys on the rest of the ring stay put. With N similar servers, about one Nth of the keys move.

Real machines are not identical, and a single point on the ring leaves unlucky gaps. The usual fix is virtual nodes: each physical server owns many points on the ring. More points make the split smoother, and a larger machine can be given a larger share by giving it more points.

Two limits are worth remembering. The ring balances how many keys each server owns, not how hot those keys are. One popular key still pins one server, no matter how even the ring looks. And consistent hashing does not, by itself, replicate anything. If a key should survive a dead server, store it on the next few servers clockwise and treat that replication factor as a separate decision.

Use this when membership of a cache or a storage tier changes and you cannot afford to move everything. It is not a substitute for thinking about hot keys.
