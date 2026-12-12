import Mathlib
import Batteries.Tactic.Alias
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Algebra.BigOperators.Field
import Mathlib.Data.Fintype.Pi
import Mathlib.Analysis.Real.Sqrt
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.GCongr
import Mathlib.Tactic.Push
import Mathlib.Tactic.Convert
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

section

/-
Public mathematical definitions only. Draft interface, not a reference answer.
Based on Fang–Wang arXiv:2609.18458v2, Definition 1.1 and equation (1.2).
-/

open scoped BigOperators

noncomputable section

namespace SpreadThinning

abbrev Cube (n : ℕ) := Fin n → Bool

def productWeight {n : ℕ} (s : ℝ) (x : Cube n) : ℝ :=
  ∏ i, if x i then s else 1 - s

def average {n : ℕ} (s : ℝ) (f : Cube n → ℝ) : ℝ :=
  ∑ x, productWeight s x * f x

def cubeSubset {n : ℕ} (x y : Cube n) : Prop :=
  ∀ i, x i = true → y i = true

def meet {n : ℕ} (x y : Cube n) : Cube n :=
  fun i => x i && y i

def isUpward {n : ℕ} (U : Set (Cube n)) : Prop :=
  ∀ ⦃x y : Cube n⦄, cubeSubset x y → x ∈ U → y ∈ U

noncomputable def eventIndicator {n : ℕ} (U : Set (Cube n)) (x : Cube n) : ℝ := by
  classical
  exact if x ∈ U then 1 else 0

def probabilityLaw {n : ℕ} (ν : Cube n → ℝ) : Prop :=
  (∀ x, 0 ≤ ν x) ∧ ∑ x, ν x = 1

def contains {n : ℕ} (I : Finset (Fin n)) (x : Cube n) : Prop :=
  ∀ i ∈ I, x i = true

noncomputable def qSpread {n : ℕ} (q : ℝ) (ν : Cube n → ℝ) : Prop := by
  classical
  exact ∀ I : Finset (Fin n), (∑ x, if contains I x then ν x else 0) ≤ q ^ I.card

noncomputable def productEvent {n : ℕ} (p : ℝ) (U : Set (Cube n)) : ℝ :=
  average p (eventIndicator U)

noncomputable def thinningEvent {n : ℕ} (ν : Cube n → ℝ) (t : ℝ)
    (U : Set (Cube n)) : ℝ :=
  ∑ j, ν j * average t (fun x => eventIndicator U (meet j x))

end SpreadThinning
end
