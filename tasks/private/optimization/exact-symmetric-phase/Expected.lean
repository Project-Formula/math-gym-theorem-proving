import Foundation

open scoped Topology
open _root_.ExactSymmetricPhase

namespace Expected.ExactSymmetricPhase

theorem phase_and_cluster_interval (U : ℕ → ℝ) (hU : Balanced U) :
    ∃ f : ℝ → ℝ, Interpolates U f ∧
      (∀ g : ℝ → ℝ, Interpolates U g → g = f) ∧
      IsGreatest (Set.range f) (f 0) ∧
      ∃ a b : ℝ, 0 < a ∧ a < b ∧
        Set.range (coefficientPhase f) = Set.Icc a b ∧
        Cluster (fun n : ℕ => (n : ℝ) ^ exponent / (2 * U n - 1)) =
          Set.range (coefficientPhase f) := by
  sorry

end Expected.ExactSymmetricPhase
