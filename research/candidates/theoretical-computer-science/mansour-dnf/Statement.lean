import Mathlib

namespace OpenCandidates.MansourDNF

abbrev Point (n : ℕ) := Fin n → Bool

noncomputable def coeff {n : ℕ} (f : Point n → ℝ) (S : Finset (Fin n)) : ℝ :=
  (∑ x : Point n, f x * ∏ i ∈ S, (if x i then (1 : ℝ) else -1)) / (2 : ℝ)^n

abbrev Term (n : ℕ) := Finset (Fin n × Bool)

noncomputable def value {n : ℕ} (D : Finset (Term n)) (x : Point n) : ℝ :=
  if ∃ T ∈ D, ∀ l ∈ T, x l.1 = l.2 then 1 else -1

def statement : Prop :=
  ∀ ε : ℝ, 0 < ε → ε < 1 → ∃ d : ℕ, ∀ n s : ℕ, 1 ≤ n → 2 ≤ s →
    ∀ D : Finset (Term n), D.card ≤ s →
    ∃ A : Finset (Finset (Fin n)), A.card ≤ s ^ d ∧
      (∑ S ∈ Finset.univ \ A, (coeff (value D) S)^2) ≤ ε

end OpenCandidates.MansourDNF
