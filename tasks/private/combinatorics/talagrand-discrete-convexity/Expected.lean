import Foundation

namespace Expected

theorem corollary_1_3 : ∃ q : ℕ, 0 < q ∧ ∃ L : ℝ, 1 ≤ L ∧
    ∀ (N : ℕ), 1 ≤ N → ∀ (p : ℝ), 0 < p → p < 1 →
    ∀ D : OAI.TalagrandDiscreteConvexity.Family (Fin N),
      1 - 1 / (q : ℝ) ≤ OAI.TalagrandDiscreteConvexity.familyMeasure p D →
      OAI.TalagrandDiscreteConvexity.Small (Real.rpow p L)
        (OAI.TalagrandDiscreteConvexity.exceptional q D) := by
  sorry

end Expected
