import Foundation

open MeasureTheory ProbabilityTheory
open _root_.SgdGaussianLower

namespace Expected.SgdGaussianLower

theorem gaussian_oracle_lower :
    ∃ c : ℝ, 0 < c ∧
      ∀ (μ σ α : ℝ) (A : (n : ℕ) → (Fin n → ℝ) → ℝ) (ε : ℕ → ℝ),
        0 < μ → 0 < σ → 0 < α → α < 1 → (∀ n, Measurable (A n)) → (∀ n, 0 ≤ ε n) →
        (∀ θ ∈ Set.Icc (0 : ℝ) 1, ∀ N : ℕ,
          ENNReal.ofReal (1 - α) ≤ sampleLaw μ σ θ N (covered A ε μ θ N)) →
        ∀ m : ℕ, ∃ n : ℕ, m ≤ n ∧ 3 ≤ n ∧
          c * (σ ^ 2 * (1 - α) / μ) * (Real.log (Real.log (n : ℝ)) / (n : ℝ)) ≤ ε n := by
  sorry

end Expected.SgdGaussianLower
