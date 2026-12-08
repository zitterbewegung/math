import Mathlib

/- Conditional metric consequences of the tree displacement lemma.
   The tree displacement lemma itself is an explicit hypothesis. -/
namespace FreeQuandleGeometry
variable {Q : Type*} [MetricSpace Q]

theorem unique_fixed_point (r : Q → Q) (t : Q)
    (h : ∀ s, dist s (r s) = 2 * dist s t) (s : Q) :
    r s = s ↔ s = t := by
  constructor
  · intro hs
    have hz : 2 * dist s t = 0 := by
      rw [← h s, hs, dist_self]
    exact dist_eq_zero.mp (by linarith)
  · intro hs
    subst s
    have hz := h t
    rw [dist_self, mul_zero] at hz
    exact (dist_eq_zero.mp hz).symm

theorem equidistant_pair (r : ℤ → Q → Q) (s t : Q)
    (hiso : ∀ k x y, dist (r k x) (r k y) = dist x y)
    (hadd : ∀ i j x, r i (r j x) = r (i + j) x)
    (hzero : ∀ x, r 0 x = x)
    (hdisp : ∀ k : ℤ, k ≠ 0 → dist s (r k s) = 2 * dist s t)
    (i j : ℤ) (hne : i ≠ j) :
    dist (r i s) (r j s) = 2 * dist s t := by
  rw [← hiso (-i) (r i s) (r j s), hadd, hadd]
  have hz : -i + i = 0 := by omega
  rw [hz, hzero]
  exact hdisp (-i + j) (by omega)
end FreeQuandleGeometry
