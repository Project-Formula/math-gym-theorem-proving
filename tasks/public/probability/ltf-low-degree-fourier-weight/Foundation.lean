/-
SPDX-License-Identifier: Apache-2.0
Bare mathematical definitions for Fang--Wang, arXiv:2608.27908v2, Theorem 4.
Adapted from the fixed statement conventions documented in NOTICE/source.json.
This file contains no quantitative Fourier-weight theorem or proof assumption.
-/
import Mathlib.Algebra.BigOperators.Pi
import Mathlib.Data.Fintype.Pi
import Mathlib.Data.Real.Basic

noncomputable section
open scoped BigOperators

namespace LTFLowDegreeFourier

def cubeSign (b : Bool) : ℝ := if b then 1 else -1

def thresholdSign (t : ℝ) : ℝ := if 0 ≤ t then 1 else -1

def uniformAverage (n : ℕ) (f : (Fin n → Bool) → ℝ) : ℝ :=
  (∑ x, f x) / (2 : ℝ) ^ n

def fourierCoeff {n : ℕ} (f : (Fin n → Bool) → ℝ) (S : Finset (Fin n)) : ℝ :=
  uniformAverage n (fun x => f x * ∏ i ∈ S, cubeSign (x i))

def lowDegWeight {n : ℕ} (f : (Fin n → Bool) → ℝ) : ℝ :=
  fourierCoeff f ∅ ^ 2 + ∑ i, fourierCoeff f {i} ^ 2

def IsLTF {n : ℕ} (f : (Fin n → Bool) → ℝ) : Prop :=
  ∃ (w₀ : ℝ) (w : Fin n → ℝ),
    ∀ x, f x = thresholdSign (w₀ + ∑ i, w i * cubeSign (x i))

end LTFLowDegreeFourier
