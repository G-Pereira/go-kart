# Kart motor mount

[Open the current FreeCAD assembly](kart-motor-mount.FCStd). It packages a QS165-50H drive on the CRG KT4 chassis. The cradle is one 12 mm plate with two 90° bends, a relieved drive side and an open cable exit. It bolts to the existing magnesium saddle through four round holes. The saddle and chassis are reference parts.

**Status: CAD review and supplier quoting.** The current geometry has passed the fit checks below. The earlier stress study flagged the saddle joint and predates the latest cut profile changes. Use this BOM for review and quotes until joint strength, fatigue and the shop flat pattern are verified.

## Using the assembly

- Edit **E1** (alias **D**) in **Drivetrain spreadsheet** to change the fore–aft axle spacing. The saved value is **220 mm**. The axle and both sprocket and chain layouts update on recompute. The spreadsheet is included in the assembly.
- Toggle **Drive54T** and **Drive44T** to compare the two rear sprockets. The current CAD chain envelopes clear the cradle by **5.0 mm** and **6.0 mm** respectively. The envelopes include design clearance and represent the chain path for interference checks.
- **Motor clocking → Angle** rotates the motor and its hole pattern around the shaft. The saved angle is **26°** from the original orientation. Check hole support and clearances again after a change.
- The rear axle is **Ø50 mm**, with its center **80 mm above the chassis tube centers**. The model uses Ø32 mm tubes. The bearing holders and silver bearing assemblies are approximate clearance references.

The saved geometry opens without another CAD file. Parametric recomputation uses the Python features in [design/](design/) and FreeCAD's sprocket generator. On this workstation the local KartDrive module loads the project scripts. To use the parametric file on another FreeCAD installation, make the `design/` directory available on FreeCAD's Python module path before opening the assembly. The current checkout can be verified on the configured Linux workstation with:

```sh
PYTHONDONTWRITEBYTECODE=1 /usr/bin/python motor-mount/design/validate_mount.py
```

## Material and finish

| Item | Specification |
| --- | --- |
| Cradle stock for quote | **12 mm S355MC cold-forming steel**, e.g. SSAB Domex 355MC, with material certificate. The CAD and earlier stress study identify the modeled stock as **12 mm AISI 304**. The S355MC recommendation is a procurement candidate. |
| Forming | Laser cut and press-brake form a single plate with two bends and a modeled **10 mm inside radius**. Confirm die setup, bend allowance, hole distortion and the developed relief with the shop. |
| Exterior coating for steel | Deburr and break exposed cut edges. Use a matched **zinc-rich epoxy powder primer and outdoor UV-resistant polyester powder topcoat** on steel prepared to the coating supplier's instructions. |
| Magnesium interface | Preserve the saddle's factory protection. Specify a thin corrosion barrier compatible with the saddle and capable of carrying clamp load. Keep thick decorative powder off critical bolt seats unless preload retention is verified. Protect the contact faces and check washer and shank interfaces. |

See the [shop quote brief](fabrication/material-and-finish-quote.txt) for finish and material supplier references.

## Bill of materials

Quantities are per kart. The sprocket options are alternatives. Reference dimensions describe the fit model and should be measured on the hardware before ordering.

| Qty | Item | Material or procurement note |
| ---: | --- | --- |
| 1 | Motor cradle | Custom folded 12 mm plate. S355MC quote candidate above. |
| 1 | Chassis saddle | Existing magnesium saddle. Verify alloy, hole construction and condition. |
| 1 | QS165-50H / QSD165D-50 motor | Existing 10 kW nominal motor. See the [QS specification and thread drawing](references/QSD165D-50%2010000W%20Mid-Mounted%20Motor%20Product%20Specification.pdf), pp. 2–3. |
| 1 | Motor pinion and retaining hardware | 14T, 12.7 mm pitch. Existing keyed Ø20 mm shaft land and M16 retaining thread. Use the motor's specified retention hardware. |
| 1 | Rear sprocket and carrier | **54T or 44T**, 12.7 mm pitch. Confirm the carrier interface on the existing Ø50 mm axle. Drawn sprockets are clearance models. |
| 1 | Drive chain | 428, 12.7 mm pitch. Establish link count, tension and adjustment range on the actual drivetrain. |
| 1 | Rear axle | Existing Ø50 mm kart axle. |
| 2 | Rear axle bearing and holder stations | Existing CRG parts. Model each with a Ø120 mm cassette and approx. Ø105 mm silver assembly. Confirm exact bearing part numbers against the kart. |
| 4 | M6 motor screws | QS hardware or matching head geometry and strength class in **zinc-flake-coated steel**. CAD clearance holes are Ø6.6 mm. |
| 4 | M8 motor screws | Same material and finish choice as M6. CAD clearance holes are Ø9 mm. |
| 4 | Cradle-to-saddle screws | The cradle has four Ø9 mm clearance holes. Use a **saddle-approved fastener system**. Class **8.8 zinc-flake-coated steel** is a quote option if the saddle has suitable steel inserts or uses through-bolts. Direct-thread magnesium requires a system approved for that alloy and joint. |
| As specified | Washers, sleeves or other joint isolation | Select with the saddle fastener system. Verify that the stack supports clamp load without excessive creep and protects the magnesium. |

Measure the usable thread depth and confirm pitch, engagement and screw length with the 12 mm grip before ordering. Use the motor and saddle fastening specifications for the selected finish and joint condition. Confirm whether the four saddle holes are bare magnesium threads, steel inserts or through-holes before setting torque.

## Evidence and history

- [analysis/](analysis/) holds the **V4 baseline** stress study. At 73 Nm with 44T it predicted 307 MPa near the front drive-side saddle bolt under bolt-region restraint. The 54T exploratory shock case reached 596 MPa. These results are sensitive to saddle restraint, and 73 Nm is a baseline since the QS specification lists a maximum above that value.
- [references/](references/) contains the supplier drawings and original CAD references. These CAD files are independent of the current assembly and are not production models.
- Git holds the earlier cradle revisions and retired exports. View the assembly history with `git log -- motor-mount/kart-motor-mount.FCStd`.
