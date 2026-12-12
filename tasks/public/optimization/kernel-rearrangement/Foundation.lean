import Mathlib

namespace RecursiveRearrangement

noncomputable section

def join (u v : ℝ) : ℝ :=
  (u + v + Real.sqrt (u ^ 2 + 6 * u * v + v ^ 2)) / 2

def pairing (a b c d : ℝ) : ℝ := join (join a b) (join c d)

end
end RecursiveRearrangement
