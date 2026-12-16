# Fixed-parameter tractability of Set Cover

Let n, m and k be nonnegative integers. An instance has n elements and m indexed sets. The n by m binary incidence matrix has entry 1 exactly when the row element belongs to the column set. The answer is 1 if some choice of at most k columns has a 1 in every row and 0 otherwise.

Encode n, m and k in order, each by that many copies of 1 followed by one 0. Append the matrix bits in row-major order. Let L be the resulting length.

Use one deterministic Turing machine with finitely many states and a finite tape alphabet, including distinct 0, 1 and blank symbols. The two-way infinite tape initially holds the input starting at cell zero and blanks elsewhere. The head starts at zero.

In one step the current state and scanned symbol determine either a halt with one output bit or a symbol to write, a next state and a head displacement in {−1, 0, 1}.

## Question

Is it true that there is no choice of a single such machine, a total computable function f from nonnegative integers to nonnegative integers and a fixed nonnegative integer d for which the machine correctly decides all instances within

> (f(k) + 1) · (L + 2)ᵈ steps?

There is no requirement on malformed strings.
