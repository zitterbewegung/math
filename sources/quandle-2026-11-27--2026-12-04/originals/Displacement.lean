import Mathlib

namespace FreeQuandleGeometry

/-- A rooted tree encoded by its first-branch function and the distance
    formula for vertices in distinct branches. The branch function is
    only used away from the root. -/
theorem tree_displacement {V : Type*} [MetricSpace V]
    (v : V) (f : V → V) (branch : V → V)
    (hfix : f v = v)
    (hiso : ∀ x y, dist (f x) (f y) = dist x y)
    (hbranch : ∀ x, x ≠ v → branch (f x) = f (branch x))
    (hmoved : ∀ x, x ≠ v → f (branch x) ≠ branch x)
    (hsplit : ∀ x y, x ≠ v → y ≠ v → branch x ≠ branch y →
      dist x y = dist x v + dist v y)
    (x : V) : dist x (f x) = 2 * dist x v := by
  by_cases hx : x = v
  · subst x
    rw [hfix, dist_self, mul_zero]
  · have hy : f x ≠ v := by
      intro he
      have hd := hiso x v
      rw [he, hfix, dist_self] at hd
      exact hx (dist_eq_zero.mp hd.symm)
    have hb : branch x ≠ branch (f x) := by
      rw [hbranch x hx]
      exact Ne.symm (hmoved x hx)
    have hd := hiso v x
    rw [hfix] at hd
    rw [hsplit x (f x) hx hy hb, hd, dist_comm v x]
    ring

end FreeQuandleGeometry
