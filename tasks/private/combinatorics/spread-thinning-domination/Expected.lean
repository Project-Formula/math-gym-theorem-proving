import Foundation

namespace Expected

theorem domination_after_thinning
    (n : ℕ) (t q p : ℝ) (ν : SpreadThinning.Cube n → ℝ)
    (ht0 : 0 < t) (ht1 : t < 1) (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1)
    (hν : SpreadThinning.probabilityLaw ν) (hs : SpreadThinning.qSpread q ν)
    (hcondition : t * q * (1 - p) ≤ p * (1 - t))
    (U : Set (SpreadThinning.Cube n)) (hU : SpreadThinning.isUpward U) :
    SpreadThinning.thinningEvent ν t U ≤ SpreadThinning.productEvent p U := by
  sorry

end Expected
