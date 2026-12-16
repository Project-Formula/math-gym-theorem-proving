# Evasiveness of monotone graph properties

Consider a simple undirected graph on n ≥ 2 labeled vertices. A Boolean property is invariant under relabeling, never changes from 1 to 0 when edges are added, and attains both values.

A deterministic decision tree queries one unordered pair of distinct vertices at each internal node, follows the branch for the presence or absence of that edge, and outputs one bit at a leaf. Repeated queries are allowed. Cost on a graph counts all queries made before reaching its leaf.

## Question

For every such property and every tree computing it correctly on every graph, must some graph incur at least

> n(n − 1)/2 queries?
