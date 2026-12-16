# Polynomial time for 3-SAT

Variables are indexed by the nonnegative integers. A literal (i, b) is true exactly when variable i has value b ∈ {0, 1}.

Encode it by a leading 1, then i copies of 1, then 0 and the bit b. Encode a clause by concatenating its literals followed by a single 0. Concatenate clauses to encode a formula. Clauses are disjunctions and the formula is their conjunction.

Each clause has exactly three literal occurrences. Repetitions are allowed. The empty formula is true.

Use one deterministic Turing machine with finitely many states and a finite tape alphabet, including distinct 0, 1 and blank symbols. The two-way infinite tape initially holds the input starting at cell zero and blanks elsewhere. The head starts at zero.

In one step the current state and scanned symbol determine either a halt with one output bit or a symbol to write, a next state and a head displacement in {−1, 0, 1}.

## Question

Is it true that no such machine with a fixed nonnegative integer d can decide all these formulas within the following step bound for input length L?

> (L + 2)ᵈ

The machine must halt with bit 1 for a satisfiable formula and bit 0 otherwise. Behavior on invalid encodings is unrestricted.
