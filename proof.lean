partial def spin (n : Nat) : Nat := spin (n + 1)

#eval spin 0

theorem distribution (x y z : Prop) : (x ∧ (y ∨ z)) ↔ ((x ∧ y) ∨ (x ∧ z)) := by
constructor
    intro h
        rcases h with ⟨hx, hy | hz⟩
            exact Or.inl ⟨hx, hy⟩
            exact Or.inr ⟨hx, hz⟩
    intro h
        rcases h with ⟨hx, hy⟩ | ⟨hx, hz⟩
            exact ⟨hx, Or.inl hy⟩
            exact ⟨hx, Or.inr hz⟩
