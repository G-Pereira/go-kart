# GreenMobi electric kart

GreenMobi is an electric kart project based on the CRG KT4 chassis. It brings together a VESC-controlled QS165-50H motor, a chain-driven rear axle, battery management, and a steering-wheel headunit. A DC/DC converter derives the headunit’s 24 V supply from the traction battery. The headunit architecture includes CAN communication with the drivetrain, RTK GNSS, a Wi-Fi link to the pits, and Bluetooth voice for the driver.

![Top-down kart with callouts for the steering-wheel display, track positioning, battery monitoring, pit connectivity, electric drivetrain, and driver voice](docs/kart-architecture.svg)

[Editable draw.io diagram](docs/kart-architecture.drawio)

## Repository map

| Path | Contents |
| --- | --- |
| [motor-mount/](motor-mount/README.md) | Current FreeCAD motor-mount assembly, chain clearance studies, and fabrication BOM. |
| [cad/](cad/) and [sprocket calculations](sprocket-calculations.ods) | Chassis and drivetrain CAD reference files and gearing worksheet. |
| [greenmobi-bms](greenmobi-bms) | Battery management submodule. |
| [greenmobi-drive](greenmobi-drive) | Motor controller submodule. |
| [greenmobi-headunit](greenmobi-headunit) | Steering-wheel carrier, display and power design, and headunit architecture. |

The motor mount is at CAD review and supplier quoting. The headunit has a KiCad schematic and CM5 connector placement. PCB routing and full-system bring-up are pending.

After cloning, initialize the linked projects.

```sh
git submodule update --init --recursive
```
