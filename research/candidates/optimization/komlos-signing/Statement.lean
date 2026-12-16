import Mathlib

namespace OpenCandidates.KomlosSigning

def statement : Prop :=
  ∃ C : ℝ, 0 < C ∧ ∀ m n : ℕ, 0 < m → 0 < n →
    ∀ A : Fin m → Fin n → ℝ, (∀ j, (∑ i, A i j ^ 2) ≤ 1) →
    ∃ s : Fin n → Bool, ∀ i, |∑ j, A i j * (if s j then 1 else -1)| ≤ C

end OpenCandidates.KomlosSigning
