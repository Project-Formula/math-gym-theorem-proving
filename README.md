# Math Gym · Theorem Proving

Math Gym evaluates interactive theorem proving in Lean 4 on **15 research-level and classical problems**. A prover receives the formal goal and its definitions, works with the pinned Mathlib library, and submits a complete proof of the original theorem. An independent verifier checks each submission.

[All Math Gym benchmarks](https://project-formula.github.io/math-gym-lean-pages/benchmarks/index.html) · [Leaderboard](https://project-formula.github.io/math-gym-theorem-proving/leaderboard/)

## Solved problems · 15 official tasks

[Solved 15](suites/solved-15-v1.json) groups the original problems by their mathematical status at release. Each has a known solution. Individual models may still fail to prove it. The historical task packets and two-hour evaluation protocol are unchanged.

The benchmark began with a broader search across source theorems. We shortlisted 40 candidate problems, then selected the 15 below after a second round of assessment and model pilot runs. Each task links to a short background note, the frozen problem statement and Lean target, and the original source and license.

### Combinatorics

- [Chowla sumset bound](tasks/public/combinatorics/chowla-residue-sumsets/README.md)
- [Integral and fractional expectation thresholds](tasks/public/combinatorics/expectation-threshold-equivalence/README.md)
- [Talagrand discrete convexity](tasks/public/combinatorics/talagrand-discrete-convexity/README.md)
- [Stochastic domination after thinning](tasks/public/combinatorics/spread-thinning-domination/README.md)

### Optimization

- [Single quadratic constraint duality](tasks/public/optimization/quadratic-constraint-duality/README.md)
- [Asymmetric phase barrier](tasks/public/optimization/asymmetric-phase-barrier/README.md)
- [Exact time-uniform SGD rate frontier](tasks/public/optimization/exact-frontier/README.md)
- [Exact symmetric phase law](tasks/public/optimization/exact-symmetric-phase/README.md)
- [Four-point kernel rearrangement](tasks/public/optimization/kernel-rearrangement/README.md)
- [Optimal binary tree classification](tasks/public/optimization/optimal-tree-classification/README.md)
- [Gaussian oracle lower bound for SGD](tasks/public/optimization/sgd-gaussian-lower/README.md)

### Probability

- [Continuous-path Markov kernel](tasks/public/probability/continuous-markov-process/README.md)
- [Freedman martingale tail bound](tasks/public/probability/freedman-martingale-tail/README.md)
- [Low-degree Fourier weight of threshold functions](tasks/public/probability/ltf-low-degree-fourier-weight/README.md)

### Theoretical computer science

- [Optimal PAC sample complexity](tasks/public/theoretical-computer-science/optimal-pac-sample-complexity/README.md)

## Run the benchmark

The evaluation uses **Lean 4.33.1** and Mathlib at the revision pinned in [the protocol](eval/protocol.json). Each task is an independent attempt. The model has up to two hours, 128 responses, 512 tool calls, and 524,288 output tokens, including provider-reported reasoning tokens. A kernel-checked proof of the frozen target earns 100 points. A completed attempt without an accepted proof earns 0. Infrastructure failures remain unscored.

See the [evaluation guide](eval/README.md) for setup, model adapters, single-task runs, independent grading, and result collection. The guide distinguishes this source release from the archived environments used in the original evaluation.

## Optional peer review

The [blind Lean review pilot](harness/peer_review/README.md) scores archived submissions and unfinished drafts on four criteria. It reports four independent 1–10 ratings for each judge and task. The official benchmark is unchanged.

## Open conjectures · research track

The [campaign guide](harness/campaign/README.md) explains how to save intermediate Lean results, audit individual declarations and run the offline five-participant simulation. The [planned open suite](suites/open-10-v1.json) is still a draft. Its experimental scores are separate from the Solved 15 leaderboard.

## Attribution

See the task-specific LICENSE and NOTICE alongside each problem. The repository-level [LICENSE](LICENSE) covers the evaluation harness and Project Formula documentation. Cite **Project Formula, Math Gym: A Benchmark for Interactive Theorem Proving in Lean 4** and quote the release tag or commit used in your runs.
