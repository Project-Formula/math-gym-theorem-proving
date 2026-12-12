import Mathlib
import Batteries.Tactic.Alias

section
/- BEGIN PublicCoverDefinitions -/

namespace OAI

/-!
# Containment covers and expectation thresholds

Both costs use budget one half. Fractional coefficients are indexed by every
subset of the ground set, without a support-size bound. The empty subset is
included, and ordinary natural powers give `p^0 = 1`, including at zero.
-/

namespace TalagrandThreshold

open scoped BigOperators

abbrev Family (α : Type*) := Finset (Finset α)

variable {α : Type*} [Fintype α] [DecidableEq α]

noncomputable section

def cost (p : ℝ) (G : Family α) : ℝ := ∑ S ∈ G, p ^ S.card

def Covers (G F : Family α) : Prop := ∀ H ∈ F, ∃ S ∈ G, S ⊆ H

def Small (p : ℝ) (F : Family α) : Prop :=
  ∃ G : Family α, Covers G F ∧ cost p G ≤ 1 / 2

def fracCost (p : ℝ) (g : Finset α → ℝ) : ℝ :=
  ∑ S : Finset α, g S * p ^ S.card


end
end TalagrandThreshold
end OAI

/- END PublicCoverDefinitions -/
end

section
/- BEGIN UnrestrictedDefinitions -/

open scoped BigOperators

namespace OAI.TalagrandThreshold

variable {α : Type*} [Fintype α] [DecidableEq α]

noncomputable section

/-- The paper's fractional-cover condition: arbitrary nonnegative coefficients,
including the coefficient of the empty set. There is no upper weight bound. -/
def UnrestrictedFractionalCover (F : Family α) (g : Finset α → ℝ) : Prop :=
  (∀ S, 0 ≤ g S) ∧ ∀ H ∈ F, 1 ≤ ∑ S ∈ H.powerset, g S

/-- Weak smallness with the paper's budget one half and unrestricted weights. -/
def WeaklySmall (r : ℝ) (F : Family α) : Prop :=
  ∃ g : Finset α → ℝ, UnrestrictedFractionalCover F g ∧ fracCost r g ≤ 1 / 2

end

end OAI.TalagrandThreshold

/- END UnrestrictedDefinitions -/
end
