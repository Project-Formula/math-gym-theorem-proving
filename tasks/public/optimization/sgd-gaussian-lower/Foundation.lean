import Mathlib

open MeasureTheory ProbabilityTheory

namespace SgdGaussianLower
noncomputable section

def sampleLaw (μ σ θ : ℝ) (N : ℕ) : Measure (Fin N → ℝ) :=
  Measure.pi (fun _ : Fin N => gaussianReal (μ * θ) (Real.toNNReal (σ ^ 2)))

def prefixData {n N : ℕ} (hn : n ≤ N) (y : Fin N → ℝ) : Fin n → ℝ :=
  fun i => y ⟨i.val, lt_of_lt_of_le i.isLt hn⟩

def covered (A : (n : ℕ) → (Fin n → ℝ) → ℝ) (ε : ℕ → ℝ) (μ θ : ℝ) (N : ℕ) :
    Set (Fin N → ℝ) :=
  {y | ∀ (n : ℕ) (hn : n ≤ N), 0 < n →
    μ / 2 * (A n (prefixData hn y) - θ) ^ 2 ≤ ε n}

end
end SgdGaussianLower
