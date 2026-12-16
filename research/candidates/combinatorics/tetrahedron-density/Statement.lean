import Mathlib

namespace OpenCandidates.Tetrahedron

def statement : Prop :=
  ∀ ε : ℝ, 0 < ε → ∃ N : ℕ, 4 ≤ N ∧ ∀ n : ℕ, N ≤ n →
    ∀ H : Finset (Finset (Fin n)), (∀ e ∈ H, e.card = 3) →
      (∀ S : Finset (Fin n), S.card = 4 →
        ∃ e : Finset (Fin n), e ⊆ S ∧ e.card = 3 ∧ e ∉ H) →
      (H.card : ℝ) ≤ (5 / 9 + ε) * (n.choose 3 : ℝ)

end OpenCandidates.Tetrahedron
