# Majority versus constant-depth modular circuits

Fix a modulus m ≥ 2. On n input bits, a circuit is a finite acyclic network with one output and unrestricted sharing. Sources read a bit or give a Boolean constant. Other nodes are unary NOT gates or AND, OR and MOD m gates with any finite number of incoming wires.

Each predecessor of a gate occurs at most once. MOD m tests whether the number of true inputs is divisible by m. Empty AND and MOD m output 1 and empty OR outputs 0.

Size counts every node. Depth counts non-source gates on a longest path, including NOT. Majority outputs 1 when at least half of the bits are 1. Circuits may vary freely with n.

## Question

For every m ≥ 2 and natural numbers h, d and N, is there an n ≥ max{2, N} such that no circuit of depth at most h and size at most nᵈ computes majority correctly on all inputs?
