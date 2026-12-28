# Parcel Locker

GrabAir · AvisX · PTIT | GA06 · R0 | Preliminary layout, dimensions in mm.

![Assembled locker and cutaway](docs/GA06-Preview.png)

## What the locker does

The locker lets a sender drop off a parcel before the drone arrives and lets the recipient collect it after the drone leaves. Each station has six individually locked compartments and a rooftop landing pad.

- **Dispatch** – The sender deposits a parcel. A lift retrieves it, weighs it and raises it through the roof hatch for the drone to pick up.
- **Landing and transfer** – Once the rotors stop, four bars center the landing gear. The tray supports the parcel while the drone engages or releases its two hooks.
- **Delivery** – The lift stores the parcel in the assigned compartment. After the recipient scans a QR code and the app verifies it, the locker opens only that compartment.

The design limit is **2.5 kg per parcel, including packaging**. The locker reports compartment and transfer status to the fleet management system (FMS). The drone's payload limit must be verified separately.

[Download the offline 3D viewer](./Parcel-Locker.html) and open the saved HTML file in a WebGL2 desktop browser. Select a transfer direction and compartment, then press **Chạy**. Drag the timeline or orbit the assembly to inspect the fork, hatch and centering rails. The two skids represent the landing gear. Times are illustrative.

[BOX · CAD](BOX/CAD) · [BOX · PNG](BOX/IMG/BOX.png) · [BOM](docs/GA06-BOM.xlsx) · [Cabinet drawings](docs/GA06-Drawings.pdf) · [Wiring](docs/GA06-Wiring.pdf) · [Pi 4 and F411](edge/README.md) · [Interfaces](docs/interfaces.md)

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
├── BOX/
│   ├── CAD/              1:1 DXF and folded STEP
│   └── IMG/              Blank and folded views
├── cad/
│   ├── *.step            Cabinet and lift
│   └── DXF/              Sheet parts and reference views
├── docs/
│   ├── demo/             Five animated GIFs
│   ├── GA06-BOM.xlsx     Parts and fasteners
│   ├── GA06-Drawings.pdf A3 assembly and controls
│   ├── GA06-Wiring.csv   Signal assignments under review
│   └── interfaces.md     Drone and FMS handoff
├── src/
│   ├── spec.py           Dimensions and hole patterns
│   ├── layout.py         Assembly positions
│   ├── hardware.py       Fasteners and joints
│   ├── cad.py, dxf.py    CAD generators
│   ├── wiring.py         Signal map generator
│   ├── test.py           Sampled clearance checks
│   └── preview/          Offline viewer build
├── edge/                 Pi 4 LAN and USB bridge
├── controller/           F411 MicroPython bench firmware
└── tests/                Protocol and loopback checks
```

## Dimensions


| Item | R0 design basis |
| --- | --- |
| Cabinet body | 1450 W × 720 D × 1450 H |
| Roof | 1450 × 1100, top Z 1530, alignment rails up to Z 1553 |
| Compartments | A1–A3 and B1–B3, rail tops at Z 1160, 740 and 320, tray tops 3 mm higher |
| Parcel | 300 × 250 × 200, **2.5 kg maximum including packaging** |
| Weighing | One 5 kg load cell on the lift, including the tray and mounting hardware |
| Carton | 3 mm board, two opposed 46 × 14 slots with 3 mm corner radius |
| Mechanism | Vertical lift, two nested lateral stages, split hatch, two centering axes |

## BOX


[![BOX](BOX/IMG/BOX.png)](BOX/CAD/BOX.dxf)

![Folding the carton from the flat pattern](BOX/IMG/Fold.gif)

![Folded carton and bottom](BOX/IMG/Folded.png)

The blank is 493 × 1123 mm. Join the 35 mm tab, fold the notched flap first and both side flaps second. Bend the 86 mm tongue upright, rotate the last flap into the 96 mm notch, then reach through the open top and fold the tip over the first flap. The two scores are 10 mm apart. The nominal overlap is 22 mm with 1 mm clearance over the first flap.

Run `python coverage_check.py` in `src` to check the ideal hinge path and projected floor. Three corner reliefs and two slits leave about 45.55 mm² uncovered in the STEP layout. Select **Gấp hộp** in the viewer to inspect the 3 mm panels and idealized folds. Test a cut sample for bending, locking, slot tearing and load capacity before use.

## Models

![Fork entering the gap between the two stationary rails](docs/GA06-Fork.gif)

[![L17 carrier, carton footprint and fork clearance](docs/GA06-Tray.png)](cad/DXF/L17.dxf)

- [Cabinet assembly](cad/GA06-Assembly.step) · [Lift](cad/GA06-Lift.step) · [Carton](BOX/CAD/BOX.step)
- [Sheet layouts and reference views](cad/DXF) · [Carton net](BOX/CAD/BOX.dxf). Red CUT, blue CREASE, green TAP_M4 for pilot holes. Units are millimetres.

R0 is a layout for review. Motor, electronics and motion hardware are simplified envelopes. The roof interface, anchors, stops, interlocks, drive clearances, fastener lengths, guarding, structural loads and carton tear resistance require physical validation. Do not order production parts, lift overhead or fly using these drawings. No integrated charger.

## Rebuild

Use Python 3.11. In `src`, install `requirements.txt` in a virtual environment. Run `python cad.py`, `python dxf.py`, then `python test.py`. The last command checks bounding boxes at discrete poses and excludes listed mating pairs. It is not a continuous collision solver. In `src/preview`, use Node 22+, run `npm ci` and `node make.cjs`. Run `node test-motion.mjs` and `node sweep.mjs` to check the motion and the swept bounds of moving parts. The sweep treats the rack and pinion and the lead screw and nut as mating parts. Flex, tolerances and gear teeth are outside this model. The WebGL viewer uses Three.js under the MIT license embedded in the HTML file.

## Electrical interfaces

[Devboard pins](docs/F411-Pins.csv) · [Schematic](docs/GA06-Wiring.pdf) · [Pi 4 setup](edge/README.md) · [F411 firmware](controller/) · [Tests](tests/)

[![F411 header assignments](docs/wiring/01-F411.png)](docs/GA06-Wiring.pdf)

[LAN and USB](docs/wiring/02-Pi.png) · [Motor drivers](docs/wiring/03-Drivers.png) · [I/O expanders](docs/wiring/04-MCP23017.png) · [Field devices](docs/wiring/05-IO.png)

[Signal schedule](docs/GA06-Wiring.csv) · [STM32F411 alternate functions](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf) · [MCP23017](https://www.microchip.com/en-us/product/mcp23017) · [DRV8825](https://www.pololu.com/product/2133)

R0 is a proposed logical connection. HOLD requires hardware selection or verification. Rows may represent groups of signals. The schedule does not specify every conductor, terminal, fuse rating or safety circuit. Do not energize from this draft. Run `python wiring.py` in `src` to generate a local `wiring.csv` for review.

## Engineering review

[Detailed BOM and screw schedule](docs/GA06-BOM.xlsx) · [Team interfaces](docs/interfaces.md)

The assembly includes 300 reference screws on defined hole patterns. Additional mounts in the worksheet are provisional. These figures are not a procurement release.

[Drawings](docs/GA06-Drawings.pdf)

![Front, landing pad and rear](docs/GA06-Views.png)
