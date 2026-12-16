import Mathlib

namespace OpenCandidates.InfluentialVariable

abbrev Point (n : ℕ) := Fin n → Bool

noncomputable def coeff {n : ℕ} (f : Point n → ℝ) (S : Finset (Fin n)) : ℝ :=
  (∑ x : Point n, f x * ∏ i ∈ S, (if x i then (1 : ℝ) else -1)) / (2 : ℝ)^n

def statement : Prop :=
  ∃ (c : ℝ) (k : ℕ), 0 < c ∧ 0 < k ∧
    ∀ n d : ℕ, 1 ≤ n → 1 ≤ d → ∀ f : Point n → ℝ,
      (∀ x, |f x| ≤ 1) → (∀ S, d < S.card → coeff f S = 0) →
      let V := ∑ S : Finset (Fin n), if S.Nonempty then (coeff f S)^2 else 0
      ∃ i : Fin n, c * (V / d) ^ k ≤
        ∑ S : Finset (Fin n), if i ∈ S then (coeff f S)^2 else 0

end OpenCandidates.InfluentialVariable
