# V2 motor cradle static stress screening

**Disposition: Do not release V2 for fabrication.** The static screening flags the drive-side chain relief where it meets the base bend.

The analyzed geometry is `kart-motor-mount-v2.FCStd` at 30° motor clocking and 220 mm axle spacing. The folded bracket is 5 mm AISI 304. Geometry SHA-256: `db502ad581e7b1779d8eb38681ab9205574a3353020fabdfdfcf5dccb1eb73af`.

## Model

- Three-dimensional linear elastic stress analysis of the exported solid. Gmsh tetrahedra with quadratic displacement interpolation in scikit-fem.
- Material inputs were 200 GPa elastic modulus, Poisson ratio 0.29 and 210 MPa 0.2% proof strength for hot-rolled 304 sheet or plate. [Outokumpu Core range datasheet](https://otke-cdn.outokumpu.com/-/media/files/products/core/outokumpu-core-range-datasheet.pdf).
- A 73 Nm shaft torque gives 2.56 kN chain tension difference at the 28.54 mm pitch radius. The assumed slack tension was 10% of that difference. Both sprocket tangent directions were taken from the assembly geometry.
- In-plane force and torque were distributed over the motor fixing bores using smooth bearing tractions. The chain plane is 6.40 mm outboard of the drive-side plate midplane. Motor reaction torque was split equally between plates for the main runs, with a drive-side-only sensitivity check. Motor mass was assumed to be 13 kg.
- Shock cases applied twice the chain load and shaft torque, plus 3g vertical motor acceleration. These are exploratory load cases. Kart shock loads and actual reverse or regenerative torque were unavailable.
- Base restraints were fixed bolt bores with small underside clamping regions, and a fully fixed underside as a separate rigid-seat idealization. Friction, preload, separation, the saddle, and individual fasteners were omitted. Force equilibrium was checked for every solve.

## Peak von Mises stress

The numbers below show linear elastic stress in MPa. Values above 210 MPa signal a need to resolve local yielding. They do not predict the actual post-yield stress or fracture load.

| Load case | Bolt regions fixed, coarse / finer | Full underside fixed, coarse / finer |
|---|---:|---:|
| 54T drive, 73 Nm | 1297 / 1441 | 288 / 346 |
| 44T drive, 73 Nm | 1366 / 1517 | 304 / 364 |
| 54T reverse, 73 Nm | 1060 / 1177 | 237 / 284 |
| 44T reverse, 73 Nm | 1130 / 1254 | 253 / 303 |
| 54T drive, 2× shock | 2603 / 2892 | 579 / 694 |
| 54T reverse, 2× shock | 2130 / 2363 | 477 / 571 |
| 54T drive, 73 Nm, all torque on drive side | 1413 / 1570 | 313 / 376 |
| 54T reverse, 73 Nm, all torque on drive side | 945 / 1048 | 213 / 255 |

The coarse mesh had 24,009 tetrahedra and many poor-quality elements. The finer mesh had 40,082 tetrahedra and was optimized with Netgen. The local peak is mesh and restraint sensitive. The screening decision relies on the location and persistence of the stress concentration, rather than a precise peak stress or safety factor.

With bolt-region restraint, the finer model’s worst main 73 Nm result was 44T at approximately XYZ (74.5, -621.8, 52.4) mm. The largest elastic drive-side motor-hole displacement across the main 73 Nm cases was 1.74 mm.

With fixed underside, the finer model’s worst main 73 Nm result was 44T at approximately XYZ (75.2, -621.7, 49.5) mm. The largest elastic drive-side motor-hole displacement across the main 73 Nm cases was 0.36 mm.

Fatigue life, permanent deformation and bolt integrity remain unverified. Any replacement should retain an effective load path around the drive-side bend, and be rechecked with the actual fastener preload and saddle contact.
