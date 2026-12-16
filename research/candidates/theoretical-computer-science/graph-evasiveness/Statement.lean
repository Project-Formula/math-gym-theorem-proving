import Mathlib

namespace OpenCandidates.GraphEvasiveness

abbrev Graph (n : ℕ) := Fin n → Fin n → Bool

def simple {n : ℕ} (G : Graph n) : Prop :=
  (∀ i, G i i = false) ∧ (∀ i j, G i j = G j i)

inductive Tree (n : ℕ) where
  | leaf (v : Bool)
  | query (i j : Fin n) (h : i ≠ j) (a b : Tree n)

variable {n : ℕ}

def run (G : Graph n) : Tree n → Bool × ℕ
  | .leaf v => (v, 0)
  | .query i j _ a b =>
    let z := if G i j then run G b else run G a
    (z.1, z.2 + 1)

def statement : Prop :=
  ∀ n : ℕ, 2 ≤ n → ∀ P : Graph n → Bool,
    (∀ G, simple G → ∀ p : Equiv.Perm (Fin n), P (fun i j => G (p i) (p j)) = P G) →
    (∀ G H, simple G → simple H → (∀ i j, G i j = true → H i j = true) →
      P G = true → P H = true) →
    (∃ G H, simple G ∧ simple H ∧ P G ≠ P H) →
    ∀ T : Tree n, (∀ G, simple G → (run G T).1 = P G) →
      ∃ G, simple G ∧ n * (n - 1) / 2 ≤ (run G T).2

end OpenCandidates.GraphEvasiveness
