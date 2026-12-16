# A superpolynomial size lower bound for Frege proofs

Formulas are trees built from variables indexed by natural numbers, negation ¬ and implication →. A tautology evaluates to true under every Boolean assignment. Formula size counts variable and connective occurrences.

A proof is a finite sequence of formulas. Each line is an instance of one of the following three schemes, with A, B and C arbitrary formulas, or follows by modus ponens from two earlier lines A and A → B, yielding B.

- A → (B → A)
- (A → (B → C)) → ((A → B) → (A → C))
- (¬B → ¬A) → (A → B)

The last line is the conclusion. Earlier lines may be reused. Proof size is the sum of formula sizes over all lines.

## Question

For every natural number d, does some tautology T have no proof of size at most

> (size(T) + 2)ᵈ?
