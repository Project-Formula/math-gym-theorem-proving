import Mathlib

namespace OpenCandidates.SetCoverFPT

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

def unary (n : ℕ) : List Bool := List.replicate n true ++ [false]

def input {n m : ℕ} (A : Fin n → Fin m → Bool) (k : ℕ) : List Bool :=
  unary n ++ unary m ++ unary k ++
    (List.finRange n).flatMap (fun i => (List.finRange m).map (A i))

def cover {n m : ℕ} (A : Fin n → Fin m → Bool) (k : ℕ) : Prop :=
  ∃ S : Finset (Fin m), S.card ≤ k ∧ ∀ i, ∃ j ∈ S, A i j = true

def statement : Prop :=
  ¬ ∃ (q a : ℕ) (M : Machine q a) (f : ℕ → ℕ) (_ : Computable f) (d : ℕ),
    ∀ n m k : ℕ, ∀ A : Fin n → Fin m → Bool,
      let x := input A k
      ∃ b : Bool, (advance M)^[(f k + 1) * (x.length + 2) ^ d] (init M x) = .inl b ∧
        (b = true ↔ cover A k)

end OpenCandidates.SetCoverFPT
