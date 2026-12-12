import Mathlib

open Filter MeasureTheory Set
open scoped BigOperators Topology

namespace UniformExactFrontier

noncomputable section

/-- Values at zero are immaterial. The decay condition is at integer infinity. -/
def IsProfile (h : ℕ → ℝ) : Prop :=
  (∀ n, 0 < n → 0 < h n) ∧
  (∃ n₀ : ℕ, ∀ i j, n₀ ≤ i → i ≤ j → h i ≤ h j) ∧
  Tendsto (fun n : ℕ => h n / Real.sqrt n) atTop (𝓝 0)


/-- j = 0 here corresponds to the first term at 2¹ in the paper. -/
def DyadicSummable (h : ℕ → ℝ) : Prop :=
  Summable (fun j : ℕ => 1 / (h (2 ^ (j + 1))) ^ 2)


/-- Test the two conditional moment assumptions on every past-measurable event.
Integrability is explicit since the Bochner integral is total in Lean. -/
def NoiseConditions {Ω E : Type*} [MeasurableSpace Ω] [NormedAddCommGroup E]
    [NormedSpace ℝ E] [CompleteSpace E] [MeasurableSpace E]
    (μ : Measure Ω) (F : ℕ → MeasurableSpace Ω) (Z : ℕ → Ω → E) (σ : ℝ) : Prop :=
  Monotone F ∧ (∀ t, F t ≤ ‹MeasurableSpace Ω›) ∧
  ∀ t, @Measurable Ω E (F (t + 1)) _ (Z t) ∧ Integrable (Z t) μ ∧
    Integrable (fun ω => Real.exp (‖Z t ω‖ ^ 2 / σ ^ 2)) μ ∧
    ∀ A : Set Ω, @MeasurableSet Ω (F t) A →
      (∫ ω in A, Z t ω ∂μ) = 0 ∧
      (∫ ω in A, Real.exp (‖Z t ω‖ ^ 2 / σ ^ 2) ∂μ) ≤
        Real.exp 1 * (μ A).toReal


def SmoothConvex {E : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]
    [CompleteSpace E] (f : E → ℝ) (g : E → E) (L : ℝ) : Prop :=
  ConvexOn ℝ Set.univ f ∧ (∀ x, HasGradientAt f (g x) x) ∧
  ∀ x y, ‖g x - g y‖ ≤ L * ‖x - y‖


/-- The schedule and constant are chosen outside the quantifiers over runs.
Each run supplies its actual sequence of gradient errors. -/
def UniformBound (η h : ℕ → ℝ) (L R σ α C : ℝ) : Prop :=
  ∀ (E Ω : Type) [NormedAddCommGroup E] [InnerProductSpace ℝ E] [CompleteSpace E]
    [TopologicalSpace.SeparableSpace E] [MeasurableSpace E] [BorelSpace E]
    [MeasurableSpace Ω] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (F : ℕ → MeasurableSpace Ω) (f : E → ℝ) (g : E → E) (x₀ xstar : E)
    (X Z : ℕ → Ω → E),
    SmoothConvex f g L → (∀ x, f xstar ≤ f x) → ‖x₀ - xstar‖ ≤ R →
    NoiseConditions μ F Z σ → (∀ t, @Measurable Ω E (F t) _ (X t)) →
    (∀ ω, X 0 ω = x₀) →
    (∀ t ω, X (t + 1) ω = X t ω - η t • (g (X t ω) + Z t ω)) →
    1 - α ≤ (μ {ω | ∀ n : ℕ, 0 < n →
      f (X n ω) - f xstar ≤ C * min 1 (h n / Real.sqrt n)}).toReal

end
end UniformExactFrontier
