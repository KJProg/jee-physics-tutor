# demo_content.py
# ─────────────────────────────────────────────────────────────
# PURPOSE: Pre-loaded demo chapter so users can try the app
#          immediately without uploading anything.
#
# WHY THIS MATTERS FOR DEMO:
#   The biggest friction in demos is "upload a file first".
#   With this, anyone who lands on your Streamlit link can
#   start asking JEE questions within 5 seconds.
#
#   Content: Electrostatics Chapter (JEE Mains/Advanced)
#   This is original content, not copied from any textbook.
# ─────────────────────────────────────────────────────────────

DEMO_CHAPTER_TEXT = """
# ELECTROSTATICS — JEE PHYSICS

## Chapter Overview
Electrostatics is the study of electric charges at rest and the forces and fields they create.
This is one of the highest-weightage chapters in JEE Mains (3-4 questions every year) and 
a fundamental topic for JEE Advanced. Mastering this chapter unlocks Capacitors, Current 
Electricity, and Electromagnetic Induction.

---

## 1. Electric Charge

### What is Electric Charge?
Electric charge is a fundamental property of matter that causes it to experience electromagnetic forces.
There are two types of charge:
- Positive charge: protons carry +1.6 × 10⁻¹⁹ C
- Negative charge: electrons carry -1.6 × 10⁻¹⁹ C

### Properties of Charge
1. Charge is quantized: Q = ne, where n is an integer, e = 1.6 × 10⁻¹⁹ C
2. Charge is conserved: Total charge in an isolated system is always constant
3. Charge is additive: Total charge = algebraic sum of all individual charges
4. Charge is invariant: Same in all frames of reference (unlike mass)

Formula: Q = ne
• Q = total charge (Coulombs, C)
• n = number of electrons/protons (integer)
• e = elementary charge = 1.6 × 10⁻¹⁹ C

---

## 2. Coulomb's Law

### The Fundamental Law of Electrostatics
The force between two point charges is:
- Directly proportional to the product of the charges
- Inversely proportional to the square of the distance between them
- Along the line joining the two charges

Formula: F = k × q₁ × q₂ / r²

• F = electrostatic force (Newtons, N)
• k = Coulomb's constant = 9 × 10⁹ N·m²/C²
• q₁, q₂ = magnitudes of the two charges (Coulombs)
• r = distance between the charges (metres)

Also written as: F = q₁q₂ / (4πε₀r²)
where ε₀ = permittivity of free space = 8.85 × 10⁻¹² C²/N·m²

### Vector Form of Coulomb's Law
F₁₂ = k × q₁ × q₂ / r² × r̂₁₂
The direction r̂₁₂ is the unit vector from q₂ to q₁.
Like charges repel, unlike charges attract.

### JEE Important: Coulomb's Law vs Gravity
Both follow inverse square law. But:
- Electrostatic force >> Gravitational force (10³⁶ times stronger!)
- Gravity is always attractive; electrostatic can be attractive or repulsive
- Gravity depends on mass; electrostatic depends on charge

---

## 3. Electric Field

### Definition
Electric field at a point is the force per unit positive test charge placed at that point.

Formula: E = F / q₀

• E = electric field (N/C or V/m)
• F = force on test charge (N)
• q₀ = test charge (C) — always taken as positive and very small

### Electric Field due to a Point Charge
E = kQ / r²

• E = electric field (N/C)
• k = 9 × 10⁹ N·m²/C²
• Q = source charge (C)
• r = distance from source charge (m)
Direction: Away from positive charge, toward negative charge

### Electric Field Lines
Rules for drawing field lines:
1. Start from positive charge, end at negative charge
2. Never intersect each other
3. Number of lines ∝ magnitude of charge
4. Closer field lines = stronger field
5. Tangent at any point = direction of E at that point
6. Field lines are perpendicular to conducting surfaces

---

## 4. Electric Flux and Gauss's Law

### Electric Flux
Electric flux through a surface measures how many field lines pass through it.

Formula: Φ = E · A · cos θ = E⃗ · A⃗

• Φ = electric flux (N·m²/C or V·m)
• E = electric field magnitude (N/C)
• A = area of the surface (m²)
• θ = angle between E⃗ and the area vector A⃗ (normal to surface)

### Gauss's Law (Most Powerful Tool in Electrostatics!)
The total electric flux through any closed surface = charge enclosed / ε₀

Formula: ∮ E⃗ · dA⃗ = Q_enclosed / ε₀

This is MUCH easier than Coulomb's law for symmetric charge distributions.

### Applications of Gauss's Law

#### 1. Infinite Line Charge
E = λ / (2πε₀r)
• λ = linear charge density (C/m)
• r = perpendicular distance from the line

#### 2. Infinite Plane Sheet of Charge  
E = σ / (2ε₀)
• σ = surface charge density (C/m²)
• Note: E is the same everywhere! Independent of distance.

#### 3. Solid Conducting Sphere (radius R)
- Outside (r > R): E = kQ/r² (same as point charge)
- Inside (r < R): E = 0 (charge resides only on surface)
- On surface (r = R): E = kQ/R² = σ/ε₀

---

## 5. Electric Potential

### Definition
Electric potential at a point is the work done per unit positive charge in bringing a test
charge from infinity to that point WITHOUT acceleration.

Formula: V = W / q₀ = kQ / r

• V = electric potential (Volts, V = J/C)
• W = work done by external agent (J)
• q₀ = test charge (C)
• Q = source charge (C)
• r = distance from source (m)

Key: Potential is a SCALAR (no direction). This makes calculations much easier.

### Relationship Between E and V
E = -dV/dr    (in 1D)
E⃗ = -∇V       (in 3D, gradient of V)

This means:
- Field points from high potential to low potential
- Field is zero where potential is constant (equipotential surface)

### Equipotential Surfaces
- All points at same potential
- No work done moving charge along equipotential surface
- Always perpendicular to electric field lines
- For point charge: spherical equipotential surfaces

---

## 6. Potential Energy

### Potential Energy of a System of Charges
U = kq₁q₂ / r

• U = potential energy (Joules, J)
• k = 9 × 10⁹ N·m²/C²
• q₁, q₂ = the two charges (with sign!)
• r = distance between them (m)

Positive U = repulsion (like charges)
Negative U = attraction (unlike charges)

### Electron Volt (eV) — JEE Favourite
1 eV = energy gained by an electron through 1V potential difference
1 eV = 1.6 × 10⁻¹⁹ J

---

## 7. Conductors and Insulators

### Key Properties of Conductors in Electrostatics
1. E = 0 inside a conductor (always, in electrostatic equilibrium)
2. All charge resides on the outer surface
3. E is perpendicular to surface just outside
4. The entire conductor is at the same potential
5. Charge density is highest at sharp points (lightning rod principle)

### Electrostatic Shielding
A hollow conductor shields its interior from external electric fields.
This is why Faraday cages work (elevators, car interiors protect from lightning).

---

## Important Formulas Summary

| Concept | Formula | Key Note |
|---------|---------|----------|
| Coulomb's Law | F = kq₁q₂/r² | k = 9×10⁹ |
| Electric Field | E = kQ/r² | Vector |
| Electric Flux | Φ = EA cosθ | Scalar |
| Gauss's Law | ΦE = Q/ε₀ | For closed surface |
| Potential | V = kQ/r | Scalar, superposition applies |
| Potential Energy | U = kq₁q₂/r | Sign matters! |
| E and V relation | E = -dV/dr | Field = -gradient of V |

---

## JEE Previous Year Patterns

1. Coulomb's Law numericals with multiple charges (equilibrium problems)
2. Electric field on axis of ring, disc (important derivations)
3. Gauss's Law — finding E for symmetric distributions
4. Potential and energy of dipole
5. Motion of charge in uniform electric field (projectile analogy)
6. Work done moving charge between two points
"""

DEMO_SUMMARY = """
CHAPTER: Electrostatics (JEE Physics)

CORE TOPICS:
1. Electric Charge — quantization, conservation, additivity
2. Coulomb's Law — force between charges
3. Electric Field — due to point charge, field lines
4. Gauss's Law — flux, applications for symmetric distributions
5. Electric Potential — scalar quantity, relation with E field
6. Potential Energy — system of charges
7. Conductors in electrostatics — key properties

KEY FORMULAS:
• F = kq₁q₂/r² (Coulomb's Law, k = 9×10⁹)
• E = kQ/r² (Point charge field)
• ΦE = Q_enc/ε₀ (Gauss's Law)
• V = kQ/r (Electric potential)
• U = kq₁q₂/r (Potential energy)
• E = -dV/dr (E-V relationship)

LEARNING ROADMAP (in order):
1. Charge properties → 2. Coulomb's Law → 3. Electric Field → 
4. Field Lines → 5. Gauss's Law & Applications → 
6. Electric Potential → 7. E-V Relationship → 8. Conductors

JEE IMPORTANCE: ⭐⭐⭐⭐⭐ (4-5 questions every JEE Mains)
Most tested: Gauss's Law applications, E-V problems, Equilibrium of charges
"""

DEMO_SUGGESTIONS = [
    "Explain Coulomb's Law with a real-life example",
    "How does Gauss's Law make problems easier than Coulomb's Law?",
    "Two charges +3μC and -5μC are 30cm apart. Find the force between them."
]