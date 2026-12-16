# A circuit lower bound for half-clique

An input encodes a simple undirected graph on *n* ≥ 4 labeled vertices, with one bit for each unordered pair of distinct vertices. The required output is 1 exactly when the graph contains a clique of size ⌊n/2⌋.

## Circuit model

A circuit has one output and a finite sequence of nodes. Each node may perform one of the following operations.

- Read an input bit or supply a Boolean constant.
- Apply AND or OR to two earlier nodes.
- Apply NOT to an earlier node.

Any node can feed arbitrarily many later nodes. There is no limit on the number of NOT gates. The size counts all nodes, including input and constant nodes. A different circuit may be chosen for each n.

Let C(n) be the minimum size of a circuit that gives the correct output on every graph with n vertices.

## Question

For every pair of nonnegative integers d and N, does there exist an integer n satisfying both inequalities?

> **n ≥ max{4, N}**  and  **C(n) > nᵈ**
