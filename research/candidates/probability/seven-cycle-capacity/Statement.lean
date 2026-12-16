import Mathlib

namespace OpenCandidates.SevenCycle

abbrev Word7 (k : ℕ) := Fin k → Fin 7

def separated {k : ℕ} (x y : Word7 k) : Prop :=
  ∃ i, x i ≠ y i ∧ x i + 1 ≠ y i ∧ y i + 1 ≠ x i

noncomputable def theta : ℝ :=
  7 * Real.cos (Real.pi / 7) / (1 + Real.cos (Real.pi / 7))

def statement : Prop :=
  ∀ r : ℝ, 0 < r → r < theta → ∃ (k : ℕ) (_ : 1 ≤ k) (A : Finset (Word7 k)),
    (∀ x ∈ A, ∀ y ∈ A, x ≠ y → separated x y) ∧ r ^ k < (A.card : ℝ)

end OpenCandidates.SevenCycle
