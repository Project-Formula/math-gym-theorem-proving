import Mathlib

namespace OpenCandidates.FregeSize

inductive Formula where
  | var (i : ℕ)
  | neg (a : Formula)
  | imp (a b : Formula)

open Formula

def val (v : ℕ → Bool) : Formula → Bool
  | .var i => v i
  | .neg a => !(val v a)
  | .imp a b => !(val v a) || val v b

def weight : Formula → ℕ
  | .var _ => 1
  | .neg a => weight a + 1
  | .imp a b => weight a + weight b + 1

inductive Rule (L : List Formula) : Formula → Prop where
  | first (a b) : Rule L (imp a (imp b a))
  | second (a b c) : Rule L (imp (imp a (imp b c)) (imp (imp a b) (imp a c)))
  | third (a b) : Rule L (imp (imp (neg b) (neg a)) (imp a b))
  | mp (a b) : a ∈ L → imp a b ∈ L → Rule L b

def valid : List Formula → Prop
  | [] => True
  | a :: L => Rule L a ∧ valid L

def statement : Prop :=
  ∀ d : ℕ, ∃ T : Formula, (∀ v, val v T = true) ∧
    ∀ L : List Formula, valid (T :: L) → (weight T + 2) ^ d < ((T :: L).map weight).sum

end OpenCandidates.FregeSize
