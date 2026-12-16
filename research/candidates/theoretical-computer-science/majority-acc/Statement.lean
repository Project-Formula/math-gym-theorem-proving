import Mathlib

namespace OpenCandidates.MajorityACC

inductive Gate (n g : ℕ) where
  | bit (i : Fin n)
  | fixed (b : Bool)
  | neg (i : Fin g)
  | many (kind : Fin 3) (inputs : Finset (Fin g))

def valid {n g h : ℕ} (lv : Fin g → Fin (h+1)) (i : Fin g) : Gate n g → Prop
  | .bit _ | .fixed _ => True
  | .neg j => lv j < lv i
  | .many _ S => 0 < (lv i).val ∧ ∀ j ∈ S, lv j < lv i

def count {g : ℕ} (S : Finset (Fin g)) (t : Fin g → Bool) : ℕ :=
  (S.filter (fun j => t j = true)).card

def evalGate {n g : ℕ} (m : ℕ) (x : Fin n → Bool) (t : Fin g → Bool) :
    Gate n g → Bool
  | .bit i => x i
  | .fixed b => b
  | .neg j => !(t j)
  | .many k S =>
    if k = 0 then decide (count S t = S.card)
    else if k = 1 then decide (0 < count S t)
    else decide (count S t % m = 0)

def statement : Prop :=
  ∀ m : ℕ, 2 ≤ m → ∀ h d N : ℕ, ∃ n : ℕ, max 2 N ≤ n ∧
    ¬ ∃ (g : ℕ) (_ : g ≤ n ^ d) (G : Fin g → Gate n g) (out : Fin g)
        (lv : Fin g → Fin (h+1)),
      (∀ i, valid lv i (G i)) ∧ ∀ x : Fin n → Bool, ∃ t : Fin g → Bool,
        (∀ i, t i = evalGate m x t (G i)) ∧
        (t out = true ↔ n ≤ 2 * count Finset.univ x)

end OpenCandidates.MajorityACC
