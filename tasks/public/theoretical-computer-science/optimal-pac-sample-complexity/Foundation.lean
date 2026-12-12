-- License and attribution: see LICENSE and NOTICE.

import Mathlib
import Batteries.Tactic.Alias

section

open MeasureTheory

namespace OptimalPAC.SampleComplexity

def Shatters {X : Type*} (C : Set (X → Bool)) {k : ℕ} (x : Fin k → X) : Prop :=
  ∀ y : Fin k → Bool, ∃ h ∈ C, ∀ i, h (x i) = y i

noncomputable def vcDim {X : Type*} (C : Set (X → Bool)) : ℕ∞ :=
  ⨆ (k : ℕ) (_ : ∃ x : Fin k → X, Shatters C x), (k : ℕ∞)

def consistent {X : Type*} (C : Set (X → Bool)) (S : List (X × Bool)) : Set (X → Bool) :=
  {h | h ∈ C ∧ ∀ p ∈ S, h p.1 = p.2}

def labeled {X : Type*} (f : X → Bool) {m : ℕ} (x : Fin m → X) : List (X × Bool) :=
  List.ofFn (fun i : Fin m => (x i, f (x i)))

def ER {X : Type*} (h f : X → Bool) : Set X :=
  {x | h x ≠ f x}

noncomputable def er {X : Type*} [MeasurableSpace X] (P : Measure X) (h f : X → Bool) : ℝ :=
  (P (ER h f)).toReal

noncomputable def Log (z : ℝ) : ℝ :=
  Real.log (max z (Real.exp 1))

noncomputable def Log2 (z : ℝ) : ℝ :=
  Real.logb 2 (max z 2)

def IsConsistentLearner {X : Type*} (C : Set (X → Bool)) (L : List (X × Bool) → X → Bool) :
    Prop :=
  ∀ S, (consistent C S).Nonempty → L S ∈ consistent C S

def LearnerMeasurable {X : Type*} [MeasurableSpace X] (L : List (X × Bool) → X → Bool) : Prop :=
  ∀ k : ℕ, Measurable (fun p : (Fin k → X × Bool) × X => L (List.ofFn p.1) p.2)

def consistentBadEvent {X : Type*} [MeasurableSpace X] (C : Set (X → Bool)) (Q : Measure X)
    (f : X → Bool) (m : ℕ) (t : ℝ) : Set (Fin m → X) :=
  {z | ∃ h ∈ consistent C (labeled f z), t < er Q h f}

def doubleSampleEvent {X : Type*} (C : Set (X → Bool)) (f : X → Bool) (t : ℝ) (m : ℕ) :
    Set ((Fin m → X) × (Fin m → X)) :=
  {p | ∃ h ∈ C, (∀ i, h (p.1 i) = f (p.1 i)) ∧
    t * m / 2 ≤ ({i : Fin m | h (p.2 i) ≠ f (p.2 i)}.ncard : ℝ)}

def WellBehaved {X : Type*} [MeasurableSpace X] (C : Set (X → Bool)) : Prop :=
  ∀ f ∈ C, ∀ Q : Measure X, IsProbabilityMeasure Q → ∀ (m : ℕ) (t : ℝ),
    NullMeasurableSet (consistentBadEvent C Q f m t) (Measure.pi fun _ : Fin m => Q) ∧
    NullMeasurableSet (doubleSampleEvent C f t m)
      ((Measure.pi fun _ : Fin m => Q).prod (Measure.pi fun _ : Fin m => Q))

def majority {X : Type*} (hs : List (X → Bool)) : X → Bool :=
  fun x => decide (hs.countP (fun h => h x = false) ≤ hs.countP (fun h => h x = true))

noncomputable def sampleComplexity {X : Type*} [MeasurableSpace X] (C : Set (X → Bool))
    (ε δ : ℝ) : ℕ∞ :=
  ⨅ (m : ℕ) (_ : ∃ A : List (X × Bool) → X → Bool, (∀ S, Measurable (A S)) ∧
      ∀ P : Measure X, IsProbabilityMeasure P → ∀ f ∈ C,
        Measure.pi (fun _ : Fin m => P) {x | ε < er P (A (labeled f x)) f} ≤ ENNReal.ofReal δ),
    (m : ℕ∞)

end OptimalPAC.SampleComplexity
end
