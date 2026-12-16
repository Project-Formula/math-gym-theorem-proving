import Mathlib

namespace OpenCandidates.TuzaCover

abbrev Sub (n : ℕ) := Finset (Fin n)

def triangle {n : ℕ} (E : Finset (Sub n)) (T : Sub n) : Prop :=
  T.card = 3 ∧ ∀ e : Sub n, e ⊆ T → e.card = 2 → e ∈ E

def statement : Prop :=
  ∀ (n : ℕ) (E : Finset (Sub n)), (∀ e ∈ E, e.card = 2) →
    ∃ P C : Finset (Sub n),
      (∀ T ∈ P, triangle E T) ∧
      (∀ T ∈ P, ∀ U ∈ P, T ≠ U → (T ∩ U).card ≤ 1) ∧
      C ⊆ E ∧ (∀ T, triangle E T → ∃ e ∈ C, e ⊆ T) ∧
      C.card ≤ 2 * P.card

end OpenCandidates.TuzaCover
