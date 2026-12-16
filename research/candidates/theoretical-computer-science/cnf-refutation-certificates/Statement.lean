import Mathlib

namespace OpenCandidates.CnfRefutations

structure Machine (q a : ℕ) where
  start : Fin q
  blank : Fin a
  zero : Fin a
  one : Fin a
  distinct : blank ≠ zero ∧ blank ≠ one ∧ zero ≠ one
  action : Fin q → Fin a → Bool ⊕ (Fin q × Fin a × Fin 3)

structure Config (q a : ℕ) where
  state : Fin q
  head : ℤ
  tape : ℤ → Fin a

abbrev Run (q a : ℕ) := Bool ⊕ Config q a

def init {q a : ℕ} (M : Machine q a) (x : List Bool) : Run q a :=
  .inr ⟨M.start, 0, fun z =>
    if z < 0 then M.blank else
      match x[z.toNat]? with
      | none => M.blank
      | some b => if b then M.one else M.zero⟩

def advance {q a : ℕ} (M : Machine q a) : Run q a → Run q a
  | .inl b => .inl b
  | .inr c =>
    match M.action c.state (c.tape c.head) with
    | .inl b => .inl b
    | .inr (s, w, dir) =>
      .inr ⟨s, c.head + (dir.val : ℤ) - 1, Function.update c.tape c.head w⟩

def result {q a : ℕ} (M : Machine q a) (d : ℕ) (x : List Bool) : Run q a :=
  (advance M)^[(x.length + 2) ^ d] (init M x)

abbrev Lit := ℕ × Bool
abbrev Formula := List (List Lit)

def sat (F : Formula) : Prop :=
  ∃ v : ℕ → Bool, ∀ c ∈ F, ∃ l ∈ c, v l.1 = l.2

def encode (F : Formula) : List Bool :=
  F.flatMap fun c => (c.flatMap fun l =>
    [true] ++ List.replicate l.1 true ++ [false, l.2]) ++ [false]

def pairBits (x y : List Bool) : List Bool :=
  List.replicate x.length true ++ [false] ++ x ++ y

def statement : Prop :=
  ¬ ∃ (q a : ℕ) (M : Machine q a) (d k : ℕ), ∀ F : Formula,
    (¬ sat F) ↔ ∃ y : List Bool, y.length ≤ ((encode F).length + 2) ^ k ∧
      result M d (pairBits (encode F) y) = .inl true

end OpenCandidates.CnfRefutations
