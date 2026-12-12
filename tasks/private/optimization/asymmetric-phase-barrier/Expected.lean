import Foundation

open scoped Topology
open _root_.AsymmetricPhaseBarrier

namespace Expected.AsymmetricPhaseBarrier

theorem strict_phase_separation (U W : ℕ → ℝ)
    (hU : Balanced U) (hW : OrderedBellman U W) :
    ∃ f : ℝ → ℝ, Tracks W f ∧
      (∀ g : ℝ → ℝ, Tracks W g → g = f) ∧
      ∃ m M : ℝ, IsLeast (Set.range f) m ∧ IsGreatest (Set.range f) M ∧
        (∃ δ : ℝ, 0 < δ ∧ ∀ t, supportConstant ^ (-exponent) + δ ≤ f t) ∧
        m < M ∧
        Cluster (fun n : ℕ => (n : ℝ) ^ exponent / W n) = Set.Icc m M := by
  sorry

end Expected.AsymmetricPhaseBarrier
