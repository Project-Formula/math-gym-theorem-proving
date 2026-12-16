import Mathlib

namespace OpenCandidates.McspReduction

structure Machine (q a : ℕ) where
  start : Fin q
  blank : Fin a
  zero : Fin a
  one : Fin a
  distinct : blank ≠ zero ∧ blank ≠ one ∧ zero ≠ one
  action : Fin q → Fin a → Option (Fin q × Fin a × Fin 3 × Option Bool)

structure Config (q a : ℕ) where
  state : Fin q
  head : ℤ
  emitted : List Bool
  tape : ℤ → Fin a

abbrev Run (q a : ℕ) := List Bool ⊕ Config q a

def init {q a : ℕ} (M : Machine q a) (x : List Bool) : Run q a :=
  .inr ⟨M.start, 0, [], fun z =>
    if z < 0 then M.blank else
      match x[z.toNat]? with
      | none => M.blank
      | some b => if b then M.one else M.zero⟩

def advance {q a : ℕ} (M : Machine q a) : Run q a → Run q a
  | .inl b => .inl b
  | .inr c =>
    match M.action c.state (c.tape c.head) with
    | none => .inl c.emitted
    | some (s, w, dir, writeBit) =>
      .inr ⟨s, c.head + (dir.val : ℤ) - 1, c.emitted ++ writeBit.toList,
        Function.update c.tape c.head w⟩

abbrev Lit := ℕ × Bool
abbrev Formula := List (List Lit)

def sat (F : Formula) : Prop :=
  ∃ v : ℕ → Bool, ∀ c ∈ F, ∃ l ∈ c, v l.1 = l.2

def encode (F : Formula) : List Bool :=
  F.flatMap fun c => (c.flatMap fun l =>
    [true] ++ List.replicate l.1 true ++ [false, l.2]) ++ [false]

abbrev Input (n : ℕ) := Fin n → Bool

def rows : (n : ℕ) → List (Input n)
  | 0 => [Fin.elim0]
  | n + 1 => (rows n).map (Fin.cons false) ++ (rows n).map (Fin.cons true)

def instanceBits {n : ℕ} (s : ℕ) (f : Input n → Bool) : List Bool :=
  List.replicate n true ++ [false] ++ List.replicate s true ++ [false] ++ (rows n).map f

inductive Gate (n i : ℕ) where
  | bit (u : Fin n)
  | fixed (b : Bool)
  | neg (a : Fin i)
  | conj (a b : Fin i)
  | disj (a b : Fin i)

def evalGate {n i : ℕ} (x : Input n) (v : Fin i → Bool) : Gate n i → Bool
  | .bit u => x u
  | .fixed b => b
  | .neg a => !(v a)
  | .conj a b => v a && v b
  | .disj a b => v a || v b

def small {n : ℕ} (s : ℕ) (f : Input n → Bool) : Prop :=
  ∃ (g : ℕ) (_ : g ≤ s) (G : (i : Fin g) → Gate n i.val) (out : Fin g),
    ∀ x : Input n, ∃ t : Fin g → Bool,
      (∀ i, t i = evalGate x (fun j => t ⟨j.val, lt_trans j.isLt i.isLt⟩) (G i)) ∧
      t out = f x

def statement : Prop :=
  ∃ (q a : ℕ) (M : Machine q a) (d : ℕ), ∀ F : Formula,
    (∀ c ∈ F, c.length = 3) →
    ∃ (n s : ℕ) (f : Input n → Bool),
      (advance M)^[((encode F).length + 2) ^ d] (init M (encode F)) =
        .inl (instanceBits s f) ∧ (sat F ↔ small s f)

end OpenCandidates.McspReduction
