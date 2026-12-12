import Mathlib

namespace OptimalCompositionTrees

noncomputable section

def join (u v : ℝ) : ℝ :=
  (u + v + Real.sqrt (u ^ 2 + 6 * u * v + v ^ 2)) / 2

inductive Tree where
  | leaf
  | node (left right : Tree)

def leaves : Tree → ℕ
  | .leaf => 1
  | .node l r => leaves l + leaves r

def value : Tree → ℝ
  | .leaf => 1
  | .node l r => join (value l) (value r)

def admissibleSplit (m n : ℕ) : Prop :=
  m = n ∨ ∃ k r : ℕ, 1 ≤ r ∧
    ((m = 2 ^ k * r ∧ n = 2 ^ k * (r + 1)) ∨
     (n = 2 ^ k * r ∧ m = 2 ^ k * (r + 1)))

def admissible : Tree → Prop
  | .leaf => True
  | .node l r => admissibleSplit (leaves l) (leaves r) ∧ admissible l ∧ admissible r

end
end OptimalCompositionTrees
