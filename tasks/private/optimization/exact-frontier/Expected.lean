import Foundation

open Filter MeasureTheory Set
open scoped BigOperators Topology
open _root_.UniformExactFrontier

namespace Expected.UniformExactFrontier

theorem exact_time_uniform_frontier (L : ℝ) (hL : 0 < L)
    (h : ℕ → ℝ) (hh : IsProfile h) :
    (∃ η : ℕ → ℝ, (∀ t, 0 ≤ η t) ∧
      ∀ R σ α : ℝ, 0 < R → 0 < σ → 0 < α → α < 1 →
      ∃ C : ℝ, 0 < C ∧ UniformBound η h L R σ α C) ↔
    DyadicSummable h := by
  sorry

end Expected.UniformExactFrontier
