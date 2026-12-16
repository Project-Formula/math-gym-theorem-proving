import Mathlib

namespace OpenCandidates.UnionClosed

def statement : Prop :=
  ∀ (n : ℕ) (F : Finset (Finset (Fin n))),
    (∃ A ∈ F, A.Nonempty) →
    (∀ A ∈ F, ∀ B ∈ F, A ∪ B ∈ F) →
    ∃ i : Fin n, F.card ≤ 2 * (F.filter (fun A => i ∈ A)).card

end OpenCandidates.UnionClosed
