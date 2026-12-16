import Mathlib

namespace OpenCandidates.LogRank

inductive Protocol (m n : ℕ) where
  | leaf (v : Bool)
  | row (f : Fin m → Bool) (a b : Protocol m n)
  | col (f : Fin n → Bool) (a b : Protocol m n)

variable {m n : ℕ}

def output (i : Fin m) (j : Fin n) : Protocol m n → Bool
  | .leaf v => v
  | .row f a b => if f i then output i j b else output i j a
  | .col f a b => if f j then output i j b else output i j a

def cost : Protocol m n → ℕ
  | .leaf _ => 0
  | .row _ a b => 1 + max (cost a) (cost b)
  | .col _ a b => 1 + max (cost a) (cost b)

def statement : Prop :=
  ∃ C k : ℕ, 0 < C ∧ 0 < k ∧ ∀ m n : ℕ, 0 < m → 0 < n →
    ∀ M : Fin m → Fin n → Bool,
    let A : Matrix (Fin m) (Fin n) ℝ := Matrix.of (fun i j => if M i j then 1 else 0)
    ∃ T : Protocol m n, (∀ i j, output i j T = M i j) ∧
      cost T ≤ C * (1 + Nat.log 2 (A.rank + 1)) ^ k

end OpenCandidates.LogRank
