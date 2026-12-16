import Mathlib

namespace OpenCandidates.LonelyRunner

def statement : Prop :=
  ∀ k : ℕ, 1 ≤ k → ∀ v : Fin k → ℤ, (∀ i, v i ≠ 0) →
    ∃ t : ℝ, ∀ (i : Fin k) (z : ℤ), 1 ≤ ((k : ℝ) + 1) * |t * (v i : ℝ) - z|

end OpenCandidates.LonelyRunner
