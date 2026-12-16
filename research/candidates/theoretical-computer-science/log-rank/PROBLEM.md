# The log-rank conjecture

Let M be a nonempty rectangular matrix with entries in {0, 1}. Write r for its rank over the real numbers and set

> b = 1 + ⌊log₂(r + 1)⌋.

Alice receives the row index and Bob the column index. Both know M. In a deterministic binary protocol tree, each internal node specifies one participant and a one-bit function of that participant's own index. The bit selects the outgoing branch. A leaf gives the common output. Cost is the largest number of bits on any root-to-leaf path.

## Question

Do there exist positive integers C and k such that for every such matrix there is a protocol computing every entry correctly with cost at most

> C · bᵏ?
