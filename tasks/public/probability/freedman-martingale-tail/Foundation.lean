-- License and attribution: see LICENSE and NOTICE.

import Mathlib
import Batteries.Tactic.Alias

section

namespace FreedmanTail

def partialSum {Ω : Type*} (X : ℕ → Ω → ℝ) (n : ℕ) (ω : Ω) : ℝ :=
  ∑ i ∈ Finset.range n, X i ω

end FreedmanTail
end

section

open MeasureTheory
open scoped ENNReal

namespace FreedmanTail

noncomputable def condVarE {Ω : Type*} {mΩ : MeasurableSpace Ω} (m : MeasurableSpace Ω)
    (μ : Measure[mΩ] Ω) (Y : Ω → ℝ) : Ω → ℝ≥0∞ :=
  fun ω => μ⁻[fun ω => ENNReal.ofReal (Y ω ^ 2) | m] ω
    - ENNReal.ofReal (((μ⁻[fun ω => ENNReal.ofReal (Y ω) | m] ω).toReal
        - (μ⁻[fun ω => ENNReal.ofReal (- Y ω) | m] ω).toReal) ^ 2)

end FreedmanTail
end

section

open MeasureTheory
open scoped ENNReal

namespace FreedmanTail

noncomputable def varSum {Ω : Type*} {mΩ : MeasurableSpace Ω} (F : Filtration ℕ mΩ)
    (μ : Measure Ω) (X : ℕ → Ω → ℝ) (n : ℕ) (ω : Ω) : ℝ≥0∞ :=
  ∑ i ∈ Finset.range n, condVarE (F i) μ (X i) ω

end FreedmanTail
end
