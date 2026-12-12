-- License and attribution: see LICENSE and NOTICE.
import Foundation


namespace Expected
open _root_.FreedmanTail

open MeasureTheory
open scoped ENNReal

namespace FreedmanTail

theorem theorem_4_1_freedman_inequality {Ω : Type*} {mΩ : MeasurableSpace Ω} {μ : Measure Ω}
    [IsProbabilityMeasure μ] (F : Filtration ℕ mΩ) (X : ℕ → Ω → ℝ)
    (hX : ∀ k, Measurable[F (k + 1)] (X k))
    (hle : ∀ k, ∀ᵐ ω ∂μ, X k ω ≤ 1)
    (hdrift : ∀ k, μ⁻[fun ω => ENNReal.ofReal (X k ω) | F k]
      ≤ᵐ[μ] μ⁻[fun ω => ENNReal.ofReal (- X k ω) | F k])
    {a b : ℝ} (ha : 0 < a) (hb : 0 < b) :
    μ {ω | ∃ n, a ≤ partialSum X n ω ∧ varSum F μ X n ω ≤ ENNReal.ofReal b}
        ≤ ENNReal.ofReal ((b / (a + b)) ^ (a + b) * Real.exp a)
      ∧ (b / (a + b)) ^ (a + b) * Real.exp a ≤ Real.exp (-(a ^ 2) / (2 * (a + b))) := by sorry

end FreedmanTail

end Expected
