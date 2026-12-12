import Mathlib

namespace ExactSymmetricPhase

noncomputable section

open scoped Topology

def join (u v : ℝ) : ℝ :=
  (u + v + Real.sqrt (u ^ 2 + 6 * u * v + v ^ 2)) / 2

def Balanced (U : ℕ → ℝ) : Prop :=
  U 0 = 0 ∧ U 1 = 1 ∧ ∀ n : ℕ, 2 ≤ n →
    U n = join (U (n / 2)) (U ((n + 1) / 2))

def rho : ℝ := 1 + Real.sqrt 2

def logTwo (x : ℝ) : ℝ := Real.log x / Real.log 2

def exponent : ℝ := logTwo rho

def RegularProfile (f : ℝ → ℝ) : Prop :=
  (∀ t, 0 < f t) ∧ (∀ t, f (t + 1) = f t) ∧
  ∃ L : ℝ, 0 ≤ L ∧ ∀ s t : ℝ, |f s - f t| ≤ L * |s - t|

def Interpolates (U : ℕ → ℝ) (f : ℝ → ℝ) : Prop :=
  RegularProfile f ∧ ∀ n : ℕ, 1 ≤ n →
    U n = (n : ℝ) ^ exponent * f (logTwo (n : ℝ))

def coefficientPhase (f : ℝ → ℝ) (t : ℝ) : ℝ := 1 / (2 * f t)

def Cluster (a : ℕ → ℝ) : Set ℝ :=
  {z | ∃ n : ℕ → ℕ, StrictMono n ∧
    Filter.Tendsto (fun k => a (n k)) Filter.atTop (𝓝 z)}

end
end ExactSymmetricPhase
