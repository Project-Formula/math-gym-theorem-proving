-- License and attribution: see LICENSE and NOTICE.

import Mathlib
import Batteries.Tactic.Alias

section

open scoped RealInnerProductSpace ENNReal
open MeasureTheory

namespace ConvexOptimization

def quadForm {nn : ℕ} (F : Matrix (Fin nn) (Fin nn) ℝ)
    (g : Fin nn → ℝ) (h : ℝ) (x : Fin nn → ℝ) : ℝ :=
  x ⬝ᵥ F.mulVec x + 2 * (g ⬝ᵥ x) + h

def symQuadBlock {nn : ℕ} (F : Matrix (Fin nn) (Fin nn) ℝ)
    (g : Fin nn → ℝ) (h : ℝ) : Matrix (Fin nn ⊕ Unit) (Fin nn ⊕ Unit) ℝ :=
  Matrix.fromBlocks F (fun i _ => g i) (fun _ j => g j) (fun _ _ => h)

end ConvexOptimization
end
