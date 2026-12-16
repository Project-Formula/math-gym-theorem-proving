/- Candidate proposition only. No proof or benchmark acceptance is claimed. -/
import Mathlib

namespace OpenCandidates.DirectedTriangle

def outDegree {n : ℕ} (arc : Fin n → Fin n → Bool) (u : Fin n) : ℕ :=
  (Finset.univ.filter (fun v => arc u v = true)).card

def statement : Prop :=
  ∀ (n : ℕ), 1 ≤ n → ∀ (arc : Fin n → Fin n → Bool),
    (∀ u v, arc u v = true → arc v u = false) →
    (∀ u, n ≤ 3 * outDegree arc u) →
    ∃ a b c, a ≠ b ∧ b ≠ c ∧ c ≠ a ∧
      arc a b = true ∧ arc b c = true ∧ arc c a = true

end OpenCandidates.DirectedTriangle
