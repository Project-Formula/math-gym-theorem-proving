# Polynomial certificates of CNF unsatisfiability

Variables are indexed by the nonnegative integers. A literal (i, b) is true exactly when variable i has value b ∈ {0, 1}.

Encode it by a leading 1, then i copies of 1, then 0 and the bit b. Encode a clause by concatenating its literals followed by a single 0. Concatenate clauses to encode a formula. Clauses are disjunctions and the formula is their conjunction.

Clause widths are unrestricted. An empty clause is false and an empty formula is true.

Write x for the encoding of a formula F. A verifier receives a pair (x, y) where y is a binary certificate. Its tape input consists of |x| copies of 1, a 0, x and y, in that order.

Use one deterministic Turing machine with finitely many states and a finite tape alphabet, including distinct 0, 1 and blank symbols. The two-way infinite tape initially holds the input starting at cell zero and blanks elsewhere. The head starts at zero.

In one step the current state and scanned symbol determine either a halt with one output bit or a symbol to write, a next state and a head displacement in {−1, 0, 1}.

For fixed natural numbers d and k, count a certificate as accepted exactly when both conditions hold.

- |y| ≤ (|x| + 2)ᵏ.
- The verifier halts with 1 within (L + 2)ᵈ steps, where L is the number of bits in the encoded pair.

## Question

Is it true that there is no choice of verifier, d and k for which the following equivalence holds for every F?

> F is unsatisfiable ⇔ some certificate is accepted.
