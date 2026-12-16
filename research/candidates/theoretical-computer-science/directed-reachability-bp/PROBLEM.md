# Branching programs for directed reachability

For n ≥ 2 let the input be the n by n Boolean adjacency matrix of a directed graph on vertices 0 through n − 1. Loops are allowed. The answer is 1 exactly when n − 1 is reachable from 0.

A deterministic branching program is an ordered list of nodes with a designated start. A node either returns a constant bit or tests one matrix entry and moves to one of two strictly earlier nodes according to its value. Entries may be tested repeatedly. Different paths may share nodes. Size counts all nodes. No uniformity is required.

## Question

For every pair of natural numbers d and N, is there some n ≥ max{2, N} such that every branching program correct on all inputs has size greater than nᵈ?
