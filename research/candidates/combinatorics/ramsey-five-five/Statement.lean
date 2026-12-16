import Mathlib

namespace OpenCandidates.RamseyFive

def statement : Prop :=
  ∀ c : Fin 43 → Fin 43 → Bool, (∀ i j, c i j = c j i) →
    ∃ S : Finset (Fin 43), S.card = 5 ∧ ∃ b : Bool,
      ∀ i ∈ S, ∀ j ∈ S, i ≠ j → c i j = b

end OpenCandidates.RamseyFive
