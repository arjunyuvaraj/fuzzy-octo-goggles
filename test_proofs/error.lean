-- ERROR: Ensure the code errors for inspections
theorem distribution (x y z : Prop) : (x ∧ (y ∨ z)) ↔ ((x ∧ y) ∨ (x ∧ z)) := by
    constructor
    -- FORWARD: (x ∧ (y ∨ z)) → ((x ∧ y) ∨ (x ∧ z))
    intro h
    rcases h with ⟨hx, hy | hz⟩
    left
    exact ⟨hx, hy⟩
    right
    exact ⟨hx, hz⟩
    -- BACKWARD: IN-COMPLETE
    -- intro h
    -- rcases h with ⟨hx, hy⟩ | ⟨hx, hz⟩
    -- exact ⟨hx, Or.inl hy⟩
    -- exact ⟨hx, Or.inr hz⟩
