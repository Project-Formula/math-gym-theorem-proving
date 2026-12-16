# A deterministic many-one reduction to minimum circuit size

## Source instances

Variables are indexed by the nonnegative integers. A literal (i, b) is true exactly when variable i has value b ∈ {0, 1}.

Encode it by a leading 1, then i copies of 1, then 0 and the bit b. Encode a clause by concatenating its literals followed by a single 0. Concatenate clauses to encode a formula. Clauses are disjunctions and the formula is their conjunction.

Each clause contains exactly three literal occurrences, allowing repetition. An empty formula is true.

## Target instances

Choose natural numbers n and s. Output n copies of 1 and a 0, then s copies of 1 and a 0, followed by the complete truth table of a Boolean function on n bits. Use lexicographic input order with 0 before 1, including the single empty input for n = 0.

The answer is 1 exactly when a circuit of at most s nodes computes this table. Nodes in order can read an input, give a constant, negate one earlier node or apply AND or OR to two earlier nodes. Count all nodes. Sharing is unrestricted and one node is designated as output.

## Reduction model

Use a single deterministic Turing machine with finitely many states, a two-way infinite tape and a finite alphabet containing distinct blank, 0 and 1 symbols. Put the input at cell zero onward with blanks elsewhere. Start at zero.

Each step, determined by state and scanned symbol, either halts or writes a symbol, moves by −1, 0 or 1, sets its next state and optionally appends one bit to a separate, initially empty, write-only output stream.

## Question

Is there a machine of this kind with a fixed nonnegative integer d that halts on every source instance of length L within

> (L + 2)ᵈ steps

and outputs one target instance whose answer is 1 exactly when the source formula is satisfiable?
