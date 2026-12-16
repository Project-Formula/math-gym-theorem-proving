import Mathlib

namespace OpenCandidates.FourierEntropy

abbrev Point (n : ℕ) := Fin n → Bool

noncomputable def coeff {n : ℕ} (f : Point n → ℝ) (S : Finset (Fin n)) : ℝ :=
  (∑ x : Point n, f x * ∏ i ∈ S, (if x i then (1 : ℝ) else -1)) / (2 : ℝ)^n

noncomputable def mass {n : ℕ} (f : Point n → Bool) (S : Finset (Fin n)) : ℝ :=
  (coeff (fun x => if f x then 1 else -1) S)^2

def statement : Prop :=
  ∃ C : ℝ, 0 < C ∧ ∀ n : ℕ, 1 ≤ n → ∀ f : Point n → Bool,
    (∑ S : Finset (Fin n), -(mass f S) * Real.log (mass f S)) ≤
      C * ∑ S : Finset (Fin n), (S.card : ℝ) * mass f S

end OpenCandidates.FourierEntropy
