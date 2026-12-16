/- Candidate proposition only. No proof or benchmark acceptance is claimed. -/
import Mathlib

namespace OpenCandidates.LtfBks

noncomputable section

def signBit (b : Bool) : ℝ := if b then 1 else -1

def threshold {n : ℕ} (b : ℝ) (w : Fin n → ℝ) (x : Fin n → Bool) : ℝ :=
  if 0 ≤ b + ∑ i, w i * signBit (x i) then 1 else -1

def mean {n : ℕ} (f : (Fin n → Bool) → ℝ) : ℝ :=
  (∑ x, f x) / (2 : ℝ) ^ n

def weight {n : ℕ} (f : (Fin n → Bool) → ℝ) : ℝ :=
  (mean f) ^ 2 + ∑ i : Fin n, (mean (fun x : Fin n → Bool => f x * signBit (x i))) ^ 2

def statement : Prop :=
  ∀ (n : ℕ) (b : ℝ) (w : Fin n → ℝ), 2 / Real.pi ≤ weight (threshold b w)

end

end OpenCandidates.LtfBks
