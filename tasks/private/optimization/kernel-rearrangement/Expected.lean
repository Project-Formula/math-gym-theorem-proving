import Foundation


open _root_.RecursiveRearrangement

namespace Expected.RecursiveRearrangement

theorem full_rearrangement (a b c d : ℝ)
    (ha : 0 ≤ a) (hab : a ≤ b) (hbc : b ≤ c) (hcd : c ≤ d) :
    pairing a b c d ≤ pairing a c b d ∧
    pairing a c b d ≤ pairing a d b c ∧
    (pairing a b c d = pairing a c b d ↔ b = c ∨ a * d = b * c) ∧
    (pairing a c b d = pairing a d b c ↔ a = b ∨ c = d) := by
  sorry

end Expected.RecursiveRearrangement
