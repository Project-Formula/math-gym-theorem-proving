-- License and attribution: see LICENSE and NOTICE.
import Foundation


namespace Expected
open _root_.Chowla
open scoped Pointwise

namespace Chowla

theorem chowla {m : ℕ} (hm : 0 < m) {A B : Finset (ZMod m)}
    (hA : A.Nonempty) (hB : B.Nonempty) (hcard : A.card + B.card ≤ m)
    (hunit : ∀ b ∈ B, ∀ b' ∈ B, b ≠ b' → IsUnit (b - b')) :
    A.card + B.card - 1 ≤ (A + B).card := by
  sorry

end Chowla

end Expected
