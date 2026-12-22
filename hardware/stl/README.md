# Printable body and arms

This directory contains the printable binary STL models for the Face Hugger Fan
assembly, supporting both the original **NVIDIA DGX Spark** (`150 × 150 × 50.5 mm`)
and the **MSI EdgeXpert MS-C931** (`151 × 151 × 52.0 mm`):

- [face-hugger-fan-dgx-spark-body.stl](face-hugger-fan-dgx-spark-body.stl) —
  shared fan body / shroud (fits both NVIDIA DGX Spark and MSI EdgeXpert MS-C931)
- [face-hugger-fan-dgx-spark-arms.stl](face-hugger-fan-dgx-spark-arms.stl) —
  arm set for the original **NVIDIA DGX Spark**
- [face-hugger-fan-msi-edgexpert-arms.stl](face-hugger-fan-msi-edgexpert-arms.stl) —
  drop-in arm set for the **MSI EdgeXpert MS-C931** (plugs into the unmodified
  original body)
- [generate_msi_arms.py](generate_msi_arms.py) — parametric generator and 3D
  clearance verifier (`trimesh` + `shapely`) for the MSI EdgeXpert arms

![Assembled fit preview: original body with MSI EdgeXpert MS-C931 arms](preview-msi-edgexpert-fit.png)

## Why MSI EdgeXpert MS-C931 uses its own arms (same body)

The original fan body's flat front mating rim (`157.7 × 55.5 mm` outer,
`147.0 × 45.4 mm` inner air opening) already seals cleanly around all four
sides of both the NVIDIA DGX Spark (`150.0 × 50.5 mm`) and the MSI EdgeXpert
MS-C931 (`151.0 × 52.0 mm`), and matches the Noctua NF-A14 PWM (`124.5 × 124.5 mm`
mounting holes).

However, the original DGX Spark arm set has a `149.47 mm` inner shaft gap and
`142.18 mm` reach from the body's front mating face to the rear hook (fitted to
the NVIDIA DGX Spark's recessed front/rear bezels). The MSI EdgeXpert MS-C931
has flat front and rear panels at `151.0 × 151.0 mm`. The MSI arm set keeps the
exact front lug interface for the unmodified body slots, then steps outward to
a **`151.60 mm` inner width** and extends to **`151.50 mm` reach** with an
`8.0 mm` rear corner hook that stays clear of the rear I/O ports.

## File checks

| File | Binary STL triangles | File size | Geometry extents (X × Y × Z) |
| --- | ---: | ---: | ---: |
| Body (shared) | 12,554 | 627,784 bytes | 117.39 × 157.70 × 103.55 mm |
| Arms (NVIDIA DGX Spark) | 1,732 | 86,684 bytes | 165.10 × 161.52 × 5.66 mm |
| Arms (MSI EdgeXpert MS-C931) | 520 | 26,084 bytes | 173.57 × 163.60 × 5.26 mm |

All three files have internally consistent binary STL sizes and use millimetres
(STL stores unitless coordinates; do not rescale in the slicer). Both the body
and the MSI arms are watertight with zero non-manifold edges; the original DGX
Spark arms have 2 tiny non-manifold pinch edges at the inner front-lug corners
that modern slicers repair automatically.

SHA-256 checksums:

```text
9c1f025c2a4f044e721fbc4a8768e0ce10d8e4b5323c02de7012720d822ea69a  face-hugger-fan-dgx-spark-body.stl
e7a46a85c022b9e21589a93c3937379717238a1be09f6edae005b530b0292813  face-hugger-fan-dgx-spark-arms.stl
4cb711ab72da70612f541e36c72506e078f30a368eb896f845b8eb87a3e7b635  face-hugger-fan-msi-edgexpert-arms.stl
```

## Printing and assembly notes

- **What to print:**
  - For **NVIDIA DGX Spark**: print `face-hugger-fan-dgx-spark-body.stl` + `face-hugger-fan-dgx-spark-arms.stl`.
  - For **MSI EdgeXpert MS-C931**: print `face-hugger-fan-dgx-spark-body.stl` + `face-hugger-fan-msi-edgexpert-arms.stl`.
- **Material:** PETG, ASA, or ABS is recommended over PLA because the shroud
  sits directly against a warm chassis. Use ≥ 3 perimeters and 20–25% infill
  (100% walls/perimeters on the arms for spring stiffness).
- **Orientation & supports:**
  - **Body:** lay the **tilted fan-mount face flat on the build plate** (largest
    flat contact area, ~75.6 cm²) or the **front mating face down** (~15.2 cm²,
    lowest total overhang), with light tree supports on build plate only.
  - **MSI arms:** already exported flat on `Z = 0` (`5.26 mm` tall) — prints
    completely **support-free** (~12 g, ~20 min).
- **Adjusting fit tolerances:** if your printer runs tight or loose, edit
  `CLEAR_W`, `CLEAR_D`, or `CLEAR_SLOT_Z` at the top of
  [generate_msi_arms.py](generate_msi_arms.py) and re-run it.
- **Safety checks before use:**
  - verify imported scale (`124.5 × 124.5 mm` fan hole spacing) in the slicer;
  - keep printed parts and fasteners clear of the fan blades and chassis vents;
  - protect the Pico W antenna from nearby metal and dense wiring; and
  - treat the assembly as a prototype that requires inspection before each use.

The models are distributed under the repository's MIT License.
