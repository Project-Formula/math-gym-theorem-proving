-- License and attribution: see LICENSE and NOTICE.
import Foundation


namespace Expected
open _root_.ConvexOptimization

open scoped RealInnerProductSpace ENNReal
open MeasureTheory

theorem ConvexOptimization.single_constraint_quadratic_strong_duality {nn : ℕ}
    (A₀ A₁ : Matrix (Fin nn) (Fin nn) ℝ) (hA₀ : A₀.IsSymm) (hA₁ : A₁.IsSymm)
    (b₀ b₁ : Fin nn → ℝ) (c₀ c₁ : ℝ)
    (xh : Fin nn → ℝ) (hxh : quadForm A₁ b₁ c₁ xh < 0) (γ : ℝ) :
    (∀ x, quadForm A₁ b₁ c₁ x ≤ 0 → γ ≤ quadForm A₀ b₀ c₀ x) ↔
      ∃ lam : ℝ, 0 ≤ lam ∧
        (symQuadBlock A₀ b₀ (c₀ - γ) + lam • symQuadBlock A₁ b₁ c₁).PosSemidef := by
  sorry

end Expected
