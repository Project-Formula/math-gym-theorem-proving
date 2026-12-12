import Foundation

namespace Expected

theorem constant_rounding {α : Type*} [Fintype α] [DecidableEq α] [Nonempty α]
    (F : OAI.TalagrandThreshold.Family α) (hF : F.Nonempty)
    (hnoempty : (∅ : Finset α) ∉ F) (r : ℝ) (hr0 : 0 < r) (hr1 : r ≤ 1)
    (hweak : OAI.TalagrandThreshold.WeaklySmall r F) :
    OAI.TalagrandThreshold.Small (r / ((25 : ℝ) * (512 : ℝ) ^ 4)) F := by
  sorry

end Expected
