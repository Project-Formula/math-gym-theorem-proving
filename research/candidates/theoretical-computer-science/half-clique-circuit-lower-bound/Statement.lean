/- Candidate proposition only. No proof or benchmark acceptance is claimed. -/
import Mathlib

namespace OpenCandidates.HalfClique

abbrev Edge (n : ℕ) := {p : Fin n × Fin n // p.1 < p.2}

inductive Gate (n i : ℕ) where
  | input (e : Edge n)
  | fixed (b : Bool)
  | neg (a : Fin i)
  | conj (a b : Fin i)
  | disj (a b : Fin i)

structure Circuit (n g : ℕ) where
  gate : (i : Fin g) → Gate n i.val
  output : Fin g

def step {n i : ℕ} (x : Edge n → Bool) (prev : Fin i → Bool) : Gate n i → Bool
  | .input e => x e
  | .fixed b => b
  | .neg a => !(prev a)
  | .conj a b => prev a && prev b
  | .disj a b => prev a || prev b

def hasClique {n : ℕ} (x : Edge n → Bool) : Prop :=
  ∃ S : Finset (Fin n), S.card = n / 2 ∧
    ∀ e : Edge n, e.val.1 ∈ S → e.val.2 ∈ S → x e = true

def computes {n g : ℕ} (C : Circuit n g) : Prop :=
  ∀ x : Edge n → Bool, ∃ t : Fin g → Bool,
    (∀ i : Fin g, t i = step x (fun j : Fin i.val => t ⟨j.val, lt_trans j.isLt i.isLt⟩)
      (C.gate i)) ∧ (t C.output = true ↔ hasClique x)

def statement : Prop :=
  ∀ d N : ℕ, ∃ n : ℕ, max 4 N ≤ n ∧
    ∀ g : ℕ, g ≤ n ^ d → ∀ C : Circuit n g, ¬ computes C

end OpenCandidates.HalfClique
