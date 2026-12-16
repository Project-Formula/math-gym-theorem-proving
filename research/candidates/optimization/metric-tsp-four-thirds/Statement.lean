/- Candidate proposition only. No proof or benchmark acceptance is claimed. -/
import Mathlib

namespace OpenCandidates.MetricTsp

noncomputable section

abbrev Table (n : ℕ) := Fin n → Fin n → ℝ

def metricCosts {n : ℕ} (c : Table n) : Prop :=
  (∀ i, c i i = 0) ∧ (∀ i j, c i j = c j i) ∧
  (∀ i j, 0 ≤ c i j) ∧ (∀ i j k, c i k ≤ c i j + c j k)

def feasible {n : ℕ} (x : Table n) : Prop :=
  (∀ i, x i i = 0) ∧ (∀ i j, x i j = x j i) ∧
  (∀ i j, 0 ≤ x i j ∧ x i j ≤ 1) ∧ (∀ i, (∑ j, x i j) = 2) ∧
  (∀ S : Finset (Fin n), S.Nonempty → S ≠ Finset.univ →
    2 ≤ ∑ i ∈ S, ∑ j ∈ (Finset.univ \ S), x i j)

def nextIndex {n : ℕ} (i : Fin n) : Fin n :=
  ⟨(i.val + 1) % n, Nat.mod_lt _ (lt_of_le_of_lt (Nat.zero_le i.val) i.isLt)⟩

def tourCost {n : ℕ} (c : Table n) (p : Equiv.Perm (Fin n)) : ℝ :=
  ∑ i, c (p i) (p (nextIndex i))

def statement : Prop :=
  ∀ (n : ℕ), 3 ≤ n → ∀ (c x : Table n), metricCosts c → feasible x →
    ∃ p : Equiv.Perm (Fin n), 3 * tourCost c p ≤ 2 * ∑ i, ∑ j, c i j * x i j

end

end OpenCandidates.MetricTsp
