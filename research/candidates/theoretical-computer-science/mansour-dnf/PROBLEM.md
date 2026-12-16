# Mansour’s conjecture for DNF formulas

Let n ≥ 1 and s ≥ 2 be integers. A term is a conjunction of tests of the form “coordinate i equals a specified sign”. A DNF formula is a disjunction of at most s terms. The empty conjunction is true and the empty disjunction false. Let f be 1 on satisfying inputs and −1 elsewhere.

Let X be uniform on the n-dimensional sign cube {−1, 1}ⁿ. For each subset S of the coordinates let

> a(S) = E[f(X) · χ(S, X)],

where χ(S, X) is the product of the coordinates of X indexed by S, with empty product 1.

## Question

For every real ε with 0 < ε < 1, is there a natural number d depending only on ε such that every such n, s and formula admit a collection A of at most sᵈ coordinate subsets satisfying

> ∑(S ∉ A) a(S)² ≤ ε?
