# The four-thirds conjecture for metric TSP

Consider a complete undirected graph on *n* ≥ 3 vertices. Each edge e has a nonnegative cost c(e). The costs are symmetric and satisfy the triangle inequality. Distances from a vertex to itself are zero, and distinct vertices may also have distance zero.

## Subtour relaxation

Assign a real weight x(e) to each edge e, subject to three conditions.

- **Edge bounds.** Every edge satisfies 0 ≤ x(e) ≤ 1.
- **Degree constraints.** The weights of the edges incident to each vertex sum to 2.
- **Cut constraints.** For every nonempty proper subset S of the vertices, the total weight of the edges with exactly one endpoint in S is at least 2.

Let L(x) be the sum of c(e) · x(e) over all edges, counting each undirected edge once.

## Question

For every such choice of costs and feasible weights, is there a tour T that visits each vertex exactly once, returns to its starting vertex, and satisfies the following bound?

> **cost(T) ≤ (4/3) · L(x)**
