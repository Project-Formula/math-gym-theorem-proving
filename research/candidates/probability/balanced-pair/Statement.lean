import Mathlib

namespace OpenCandidates.BalancedPair

noncomputable def extensions {n : ℕ} (R : Fin n → Fin n → Prop) :
    Finset (Equiv.Perm (Fin n)) := by
  classical
  exact Finset.univ.filter (fun p => ∀ i j, R i j → p i < p j)

def statement : Prop :=
  ∀ (n : ℕ) (R : Fin n → Fin n → Prop),
    (∀ i, ¬ R i i) → (∀ i j k, R i j → R j k → R i k) →
    (∃ i j, i ≠ j ∧ ¬ R i j ∧ ¬ R j i) →
    let L := extensions R
    ∃ x y : Fin n, x ≠ y ∧
      let a := (L.filter (fun p => p x < p y)).card
      L.card ≤ 3 * a ∧ 3 * a ≤ 2 * L.card

end OpenCandidates.BalancedPair
