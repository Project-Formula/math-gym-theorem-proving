import Mathlib

namespace OpenCandidates.DirectedBP

inductive Node (n i : ℕ) where
  | halt (b : Bool)
  | ask (u v : Fin n) (lo hi : Fin i)

abbrev Input (n : ℕ) := Fin n → Fin n → Bool

def step {n i : ℕ} (x : Input n) (t : Fin i → Bool) : Node n i → Bool
  | .halt b => b
  | .ask u v lo hi => t (if x u v then hi else lo)

def reaches {n : ℕ} (x : Input n) : Prop :=
  ∃ s z : Fin n, s.val = 0 ∧ z.val + 1 = n ∧
    Relation.ReflTransGen (fun i j => x i j = true) s z

def statement : Prop :=
  ∀ d N : ℕ, ∃ n : ℕ, max 2 N ≤ n ∧
    ¬ ∃ (g : ℕ) (_ : g ≤ n ^ d) (B : (i : Fin g) → Node n i.val) (s : Fin g),
      ∀ x : Input n, ∃ t : Fin g → Bool,
        (∀ i, t i = step x (fun j => t ⟨j.val, lt_trans j.isLt i.isLt⟩) (B i)) ∧
        (t s = true ↔ reaches x)

end OpenCandidates.DirectedBP
