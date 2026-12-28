# Parcel Locker

GrabAir · AvisX · PTIT | GA06 · R0 | Preliminary layout, dimensions in mm.

[Download the offline 3D viewer](./Parcel-Locker.html) and open the saved HTML file in a WebGL2 desktop browser. Select a compartment to inspect the lift, select the carton for the two hook slots, or inspect the electronics. All viewer code is embedded.

[Carton drawings](docs/carton) · [Flat DXF](cad/DXF/BX1-Net.dxf) · [BOM](docs/GA06-BOM.xlsx) · [Team interfaces](docs/interfaces.md)

## Demo

[Dispatch](#dispatch) · [Delivery](#delivery) · [Centering](#landing-gear-centering) · [Project structure](#project-structure)

### Dispatch

![Sender places the parcel in A3 and closes the door](docs/demo/01-drop-off.gif)

![The lift collects the parcel and raises it to the drone](docs/demo/02-locker-to-drone.gif)

### Delivery

![The tray supports the parcel as the drone releases it](docs/demo/03-drone-to-locker.gif)

![The recipient collects the parcel and closes B2](docs/demo/04-pick-up.gif)

### Landing gear centering

![Opposing bars align the landing gear along X and Y](docs/demo/05-centering.gif)

The animations show the intended sequence at reduced speed. They illustrate the mechanism and do not represent measured cycle times.

## Project structure

```text
parcel-locker/
├── README.md             Overview and motion demos
├── Parcel-Locker.html    Offline interactive 3D model
├── cad/
│   ├── *.step            Cabinet, lift and carton
│   └── DXF/              Sheet parts and carton net
├── docs/
│   ├── carton/           Flat pattern and seam details
│   ├── demo/             Five animated GIFs
│   ├── GA06-BOM.xlsx     Parts and fasteners
│   └── interfaces.md     Drone and FMS handoff
├── src/
│   ├── spec.py           Dimensions and hole patterns
│   ├── layout.py         Assembly positions
│   ├── hardware.py       Fasteners and joints
│   ├── cad.py, dxf.py    CAD generators
│   ├── test.py           Sampled clearance checks
│   └── preview/          Offline viewer build
└── THREE-LICENSE.txt
```

## Dimensions


| Item | R0 design basis |
| --- | --- |
| Cabinet body | 1450 W × 720 D × 1450 H |
| Roof | 1450 × 1100, top Z 1530, alignment rails up to Z 1553 |
| Compartments | A1–A3 and B1–B3, shelf surfaces at Z 1160, 740 and 320 |
| Parcel | 300 × 250 × 200, **4 kg gross target** |
| Carton | 3 mm board, two opposed 46 × 14 slots, R3 |
| Mechanism | Vertical lift, two nested lateral stages, split hatch, two centering axes |

## Carton · BX1

Blank W × L **443 × 1123 mm** · Folded W × L × H **250 × 300 × 200 mm** · 35 mm glue or stitch tab.

[![Carton net with two slots and side joint](docs/carton/BX1-Net.png)](docs/carton/)

[Vector PDF](docs/carton/BX1-Dieline.pdf) · [1:1 print](docs/BX1-Print-1to1.pdf) · [SVG](cad/BX1-Net.svg) · [Slot and joint dimensions](docs/carton/BX1-Details.png)

## Models

- [Cabinet assembly](cad/GA06-Assembly.step) · [Lift](cad/GA06-Lift.step) · [Carton](cad/BX1-Carton.step)
- [Sheet layouts and reference views](cad/DXF) · [Carton net](cad/DXF/BX1-Net.dxf). Red CUT, blue CREASE, green TAP_M4 for pilot holes. Units are millimetres.

R0 is a layout for review. Motor, electronics and motion hardware are simplified envelopes. The roof interface, anchors, stops, interlocks, drive clearances, fastener lengths, guarding, structural loads and carton tear resistance require physical validation. Do not order production parts, lift overhead or fly using these drawings. No integrated charger.

## Rebuild

Use Python 3.11. In `src`, install `requirements.txt` in a virtual environment. Run `python cad.py`, `python dxf.py`, then `python test.py`. The last command checks bounding boxes at discrete poses and excludes listed mating pairs. It is not a continuous collision solver. In `src/preview`, use Node 22+, run `npm ci` and `node make.cjs`. The WebGL viewer uses Three.js under the included MIT license.

## Engineering review

[Detailed BOM and screw schedule](docs/GA06-BOM.xlsx) · [Team interfaces](docs/interfaces.md)

The assembly includes 300 reference screws on defined hole patterns. Additional mounts in the worksheet are provisional. These figures are not a procurement release.
