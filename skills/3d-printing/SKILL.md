---
name: 3d-printing
description: "Design 3D-printable parts and assemblies, and model them in FreeCAD, Blender, SketchUp, SOLIDWORKS, Autodesk Inventor, Rhino, OpenSCAD, or other CAD software. Use when asked to model a part for printi"
version: 1.0.0
author: GitHub, Inc.
license: MIT
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "github/awesome-copilot"
  upstream_commit: 1ce755abcc76d8139848ccb1b6a5f4674e8b09bc
  upstream_path: skills/3d-printing/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; external sends, publishing, spend and account/cloud changes Hughes-approved, keys via vault never printed, no invented data.

# 3D Printing

Design parts that print, fit, and fasten, model them in the CAD program at hand, and turn them into G-code that is checked for one named printer before anyone prints it. The same rules carry a printed prototype toward injection molding, metal, or ceramic production.

## When to Use This Skill

- Model a part, a set of parts, or an enclosure for 3D printing, in a CAD program or from code.
- Size gaps so parts slide, turn, snap, or press together straight off the print bed.
- Add a hole for a fastener: clearance hole, heat-set insert, tapped hole, printed thread, nut pocket, or screw boss.
- Export STL or 3MF, check a mesh, or slice one or more models into one G-code file.
- Choose a process, printer, slicer, or material, or read a G-code file.
- Choose or set up a print host (OctoPrint, Klipper with Moonraker and Mainsail or Fluidd, PrusaLink, Duet Web Control), match the G-code to it, or upload a checked file to OctoPrint or Moonraker.
- Design a prototype that will later be injection molded, cast, machined, or fired.

## Workflow

1. **Requirements.** Ask for what is missing: what the part does, the parts it mates with, loads and temperatures, quantity, the process and printer (bed size, nozzle, firmware), the material, and the user's CAD program. G-code works only on the printer it was made for, so never guess the printer.
2. **Process.** FDM for most prototypes and fixtures; resin (SLA, MSLA) for fine detail; SLS or MJF for nylon parts that need no supports; metal powder bed fusion for metal parts. Each process sets its own gaps and minimum sizes.
3. **Sizes.** Take fits, holes, and fastener sizes from the tables here and in the references. Keep standard values as published.
4. **Model.** Use the user's CAD program (see Modeling Route by Program). Work in millimeters. Model each part as one closed solid.
5. **Export.** Binary STL or 3MF in millimeters for printing; STEP for exchange with other CAD programs. STL has no units; 3MF stores units and can hold several placed parts.
6. **Check the mesh** with `scripts/check-stl.py`: closed (every edge shared by exactly two faces), normals outward (a cavity's inner surface faces into the cavity), one shell per part with no two shells touching or crossing and no shell crossing itself, no face with zero area, the size as designed, inside the build volume.
   For mating parts, measure critical features on the exported STL. `--size` checks the bounding box. Two holes on the same Y at X = −20.04 and +20.04 mm each sit within 0.05 mm of their nominal positions (−20 and +20 mm), yet their 40.08 mm spacing fails a 40 ± 0.05 mm requirement. If the spacing is wrong, correct the model and export again. Report any dimension you cannot verify.
7. **Slice.** Run a slicer from its command line with the printer's profile. Use a previously nonexistent output path for each run and require that this invocation creates a non-empty file before checking it; an old G-code file must not stand in for a failed slice. Several parts can share one plate and one G-code file.
8. **Check the G-code** with `scripts/check-gcode.py`, which runs the list in Slicing to G-code, then hand the file to the person with its output. When the user asks, upload it to their print host with the start option off, and start it only as Print Hosts allows.

Safety rules:

- Never send G-code commands to a printer. Upload a checked file to a print host only when the user asks, with the start option off, and call only the host calls listed in `references/print-hosts.md`. Start a print only when the user's own instructions say to print that file on that printer and every item in that file's Starting a Print holds; otherwise a person starts it.
- Never write part G-code by hand. G-code drives heaters and motors; only a slicer with the printer's profile makes it.
- Never invent temperatures or add commands that change firmware settings. Temperatures come from the printer and filament profile.

## Fits and Clearances

Gaps are between two surfaces. A pin in a hole has the gap on both sides, so the hole diameter is the pin diameter plus twice the gap.

| Process | Moving and print-in-place parts (mm) | Other fits (mm) | Thinnest wall (mm) | Holes and openings (mm) |
| --- | --- | --- | --- | --- |
| FDM, 0.4 mm nozzle | At least 0.3 (Prusa); 0.5 (University of Zurich guide) | No general value; print a test | One perimeter, about 0.45, does not print; 0.8 recommended | Features and holes at least 2.0 |
| SLA | 0.5 (Hubs); 0.4 on a Formlabs Form 4 | Assembly 0.2, push fit 0.1 (Hubs) | Not given | Drain holes at least 3.5 |
| SLS, PA12 | Running clearance 0.3 | Not given | 0.8 | Escape holes at least 3.5 |
| MJF | Print-in-place at least 0.7, or 0.3 when walls are under 3 | Assembled after printing 0.4 | Not given | Not given |

On FDM printers:

- Vertical holes print undersized by an amount that depends on the printer, material, and settings. For a hole that matters, print a test coupon with the same settings and measure it. Then model the hole larger by the shortfall, or set the slicer's hole compensation: `xy_hole_compensation` in OrcaSlicer, `hole_xy_offset` in Cura. PrusaSlicer's `xy_size_compensation` grows or shrinks the whole outline, so it changes outside sizes too. For a critical hole, print it undersized and drill it to size.
- The first layer spreads (elephant's foot), which narrows holes at the bed and makes mating faces bind. Chamfer the bed edge of holes and mating faces, or set `elefant_foot_compensation` (PrusaSlicer and OrcaSlicer spell it that way) or a negative `xy_offset_layer_0` (Cura).
- Curved surfaces export as facets and can print as polygons. Export with a fine enough mesh that round holes and pins stay round.

## Holes and Fasteners in Printed Parts

| Method | Use it when | Size it (mm unless marked) |
| --- | --- | --- |
| Clearance hole | The screw passes through this part | ISO 273 fine, medium, coarse: M3 3.2, 3.4, 3.6; M4 4.3, 4.5, 4.8; M5 5.3, 5.5, 5.8. FDM holes print small, so start from medium. Inch: close or free drill, such as #27 (0.1440 in) or #25 (0.1495 in) for #6 |
| Heat-set insert | Metal threads that survive many assemblies | Hole from the insert maker's sheet. CNC Kitchen M3: hole 4.0, wall around it at least 1.6, blind depth at least the insert length plus 1 |
| Tapped hole | A few assemblies; tap after printing | Tap drill: M3 2.5, M4 3.3, M5 4.2, M6 5.0. Print enough perimeters that the tap cuts solid plastic |
| Printed thread | Large coarse threads: caps, knobs, fit tests | M8 or larger with a 0.4 mm nozzle; see the next section |
| Hex nut pocket | Strong metal threads without an insert tool | ISO 4032 across flats plus the gap on each side (M3 5.5, M4 7.0, M5 8.0), depth at least the nut height (M3 2.4, M4 3.2, M5 4.7) |
| Thread-forming screw into a boss | Molded-style parts with few reassemblies | Pilot hole about 0.8 x d (0.70 to 0.85 x d by resin), boss outside diameter about 2 x d, engagement at least 2 x d, a counterbore at the top so the boss does not crack |

A socket head cap screw (ISO 4762) counterbore is the head diameter plus twice the gap, at least the head height deep (heads: M3 5.5 x 3, M4 7.0 x 4, M5 8.5 x 5). Tables from M2 to M16 and #0 to 1-1/2 inch are in `references/fasteners-and-threads.md`.

## Printing a Bolt and a Threaded Hole

The pattern for any printed thread pair, such as a bolt and a base block with a threaded hole:

- **Size.** Threads under about M5 do not print well with a 0.4 mm nozzle. Use M8 or larger with the coarse pitch: M8 x 1.25, M10 x 1.5, M12 x 1.75.
- **Clearance.** Choose a diametral clearance and split it between the parts. Start at 0.6 mm: the bolt 0.3 mm under nominal and the hole 0.3 mm over. That leaves 0.3 mm on each side measured radially, but only about 0.15 mm measured square to the 60-degree flanks. The FreeCAD Fasteners workbench 3D-printer defaults (screw 0.99 d - 0.05, nut 1.03 d + 0.10) come to 0.63 mm at M12. It is a starting value 

> Continued in references/overflow.md.
