import Foundation


open _root_.OptimalCompositionTrees

namespace Expected.OptimalCompositionTrees

theorem classify_optimal_trees (t : Tree) :
    (∀ s : Tree, leaves s = leaves t → value s ≤ value t) ↔ admissible t := by
  sorry

end Expected.OptimalCompositionTrees
