import Mathlib

namespace OpenCandidates.HadamardOrders

def statement : Prop :=
  ∀ m : ℕ, 1 ≤ m → ∃ H : Fin (4*m) → Fin (4*m) → ℤ,
    (∀ i j, H i j = -1 ∨ H i j = 1) ∧
    ∀ i j, i ≠ j → (∑ k, H i k * H j k) = 0

end OpenCandidates.HadamardOrders
