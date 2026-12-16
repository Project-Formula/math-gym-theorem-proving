# The Fourier entropy–influence conjecture

Let n ≥ 1 and let f be any function from {−1, 1}ⁿ to {−1, 1}. Let X be uniform on the n-dimensional sign cube {−1, 1}ⁿ. For each subset S of the coordinates let

> a(S) = E[f(X) · χ(S, X)],

where χ(S, X) is the product of the coordinates of X indexed by S, with empty product 1.

Put p(S) = a(S)². Define the spectral entropy H and total influence I by summing over all subsets, including the empty subset.

> H = −∑(S) p(S) ln p(S)
>
> I = ∑(S) |S| · p(S)

A term with p(S) = 0 contributes zero to H.

## Question

Is there a real constant C > 0, independent of n and f, such that always

> H ≤ C · I?
