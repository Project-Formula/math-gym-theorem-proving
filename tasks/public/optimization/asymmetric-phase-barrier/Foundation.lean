import Mathlib

namespace AsymmetricPhaseBarrier

noncomputable section

open scoped Topology

def join (u v : ℝ) : ℝ :=
  (u + v + Real.sqrt (u ^ 2 + 6 * u * v + v ^ 2)) / 2

def Balanced (U : ℕ → ℝ) : Prop :=
  U 0 = 0 ∧ U 1 = 1 ∧ ∀ n : ℕ, 2 ≤ n →
    U n = join (U (n / 2)) (U ((n + 1) / 2))

def asymJoin (u w : ℝ) : ℝ :=
  (4 * u + w + Real.sqrt (w ^ 2 + 8 * u * w)) / 2

def OrderedBellman (U W : ℕ → ℝ) : Prop :=
  W 0 = 0 ∧ W 1 = 1 ∧ ∀ n : ℕ, 2 ≤ n →
    IsGreatest {v : ℝ | ∃ m : ℕ, 1 ≤ m ∧ m < n ∧
      v = asymJoin (U m) (W (n - m))} (W n)

def rho : ℝ := 1 + Real.sqrt 2

def logTwo (x : ℝ) : ℝ := Real.log x / Real.log 2

def exponent : ℝ := logTwo rho

def q : ℝ := 1 / exponent

def supportConstant : ℝ :=
  sSup {b : ℝ | ∃ u : ℝ, 0 < u ∧ b = ((asymJoin u 1) ^ q - 1) / u ^ q}

def RegularProfile (f : ℝ → ℝ) : Prop :=
  (∀ t, 0 < f t) ∧ (∀ t, f (t + 1) = f t) ∧
  ∃ L : ℝ, 0 ≤ L ∧ ∀ s t : ℝ, |f s - f t| ≤ L * |s - t|

def Tracks (W : ℕ → ℝ) (f : ℝ → ℝ) : Prop :=
  RegularProfile f ∧ ∀ ε : ℝ, 0 < ε → ∃ k₀ : ℕ, ∀ k : ℕ, k₀ ≤ k →
    ∀ n : ℕ, 2 ^ k ≤ n → n ≤ 2 ^ (k + 1) →
      |(n : ℝ) ^ exponent / W n - f (logTwo (n : ℝ))| < ε

def Cluster (a : ℕ → ℝ) : Set ℝ :=
  {z | ∃ n : ℕ → ℕ, StrictMono n ∧
    Filter.Tendsto (fun k => a (n k)) Filter.atTop (𝓝 z)}

end
end AsymmetricPhaseBarrier
