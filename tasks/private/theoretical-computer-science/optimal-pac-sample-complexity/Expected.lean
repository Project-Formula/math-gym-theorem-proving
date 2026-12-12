-- License and attribution: see LICENSE and NOTICE.
import Foundation


namespace Expected
open _root_.OptimalPAC.SampleComplexity

namespace OptimalPAC.SampleComplexity

theorem sampleComplexity_le {X : Type*} [MeasurableSpace X] (C : Set (X → Bool))
    (hCm : ∀ h ∈ C, Measurable h) (hC3 : 3 ≤ C.encard) (d : ℕ) (hd : vcDim C = d)
    (hWB : WellBehaved C)
    (hL : ∃ L : List (X × Bool) → X → Bool, IsConsistentLearner C L ∧ LearnerMeasurable L)
    (ε δ : ℝ) (hε0 : 0 < ε) (hε1 : ε < 1) (hδ0 : 0 < δ) (hδ1 : δ < 1) :
    sampleComplexity C ε δ ≤ ((⌊1800 / ε * (d + Real.log (18 / δ))⌋₊ : ℕ) : ℕ∞) := by sorry

end OptimalPAC.SampleComplexity

end Expected
