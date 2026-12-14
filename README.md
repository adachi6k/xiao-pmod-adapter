# XIAO ESP32-C3 Pmod Adapter

A UART-oriented adapter connecting a Tang Primer 25K Pmod port to a Seeed Studio XIAO ESP32-C3. It uses the Digilent standard 2x6-pin connector with 2.54 mm pitch.

**Status: The A2 prototype has been tested on physical hardware and confirmed to work.**

![Component placement](xiao-pmod-adapter/output/jlcpcb/assembly-top.png)

## Design

- 35.00 x 18.12 mm, two layers, 1.6 mm FR-4.
- Right-angle male Pmod header facing left; pin 1 has a square pad and silkscreen marker.
- Removable XIAO on two 1x7 female sockets; USB-C faces outward to the right.
- JP1 disconnects Pmod 3.3 V power. Leave it open by default.
- C1/C2 decouple the XIAO-side supply; ground pours on both copper layers.
- Signal tracks: 0.25 mm. Power tracks: 0.50 mm. Vias: 0.70 mm diameter / 0.30 mm drill.

## Pin mapping

TX/RX names are from the Tang Primer (host) perspective.

| Pmod pin | Function | XIAO connection |
|---|---|---|
| 1 | CTS/GPIO | D1 / GPIO3 |
| 2 | Host TX to XIAO RX | D7 / GPIO20 |
| 3 | Host RX from XIAO TX | D6 / GPIO21 |
| 4 | RTS/GPIO | D2 / GPIO4 |
| 5 | GND | GND |
| 6 | 3.3 V | 3.3 V through JP1 |
| 7 | INT/GPIO | D3 / GPIO5 |
| 8 | RESET/GPIO | D4 / GPIO6 |
| 9 | GPIO | D5 / GPIO7 |
| 10 | GPIO | D10 / GPIO10 |
| 11 | GND | GND |
| 12 | 3.3 V | 3.3 V through JP1 |

Pins 6 and 12 are joined before a single JP1. Pin 8 connects to GPIO6, not the XIAO hardware reset input. Configure FPGA pin assignments and XIAO firmware separately.

## Files

- [KiCad project](xiao-pmod-adapter/xiao-pmod-adapter.kicad_pro), created with KiCad 10.0.6
- [Schematic PDF](xiao-pmod-adapter/output/schematic.pdf)
- [Routing PDF](xiao-pmod-adapter/output/routing.pdf)
- [JLCPCB manufacturing files](xiao-pmod-adapter/output/jlcpcb/)
- [Design review](xiao-pmod-adapter/DESIGN_REVIEW.txt)
- [Ordering settings and open questions](xiao-pmod-adapter/output/jlcpcb/ORDER_NOTES.txt)

Keep Adapter.pretty, Adapter.kicad_sym, and the library tables alongside the KiCad project.

## Assembly

JLCPCB assembles only C1 and C2 on Top. Hand-solder J1/J2/J3/JP1 and supply the XIAO module separately.

| Reference | Specification | Manufacturer part number | JLCPCB part |
|---|---|---|---|
| C1 | 10 uF / 16 V / X7R / 0805 | CCTC TCC0805X7R106K160FT | C380347 (Extended) |
| C2 | 100 nF / 50 V / X7R / 0603 | YAGEO CC0603KRX7R9BB104 | C14663 (Basic) |

Use Gerber.zip, BOM.csv, and CPL.csv to reorder. These are single-board files with a common bottom-left origin; CPL X increases rightward and Y upward. Check stock, pricing, and the manufacturer's assembly preview for each order.

## Verification and open questions

The project owner confirmed operation on the A2 prototype. The test setup and individual checks are undocumented.

Saved checks report zero ERC violations, zero DRC violations, and zero unconnected items. Schematic-to-PCB pad connectivity and manufacturing-to-CPL coordinates were also checked.

PMOD2 is the intended port, but the actual Dock revision is unknown. Verify Pmod-LCD and USB cable clearance, header dimensions, and clearance between the XIAO underside and capacitors on actual hardware.

External supply through the XIAO 3.3 V pin and the Primer's available current remain unverified. Keep JP1 open when using USB or battery power. JP1 is a disconnect, not reverse-current protection.

## Scripts

Scripts target KiCad Python on Windows and contain some local executable paths that require adjustment on other systems.

- `verify_design.py`: checks exported netlist connectivity and PCB geometry.
- `verify_jlcpcb.py`: checks BOM/CPL, paste centroids, drill coordinates, and outline.
- `prepare_jlcpcb.py`: updates C1/C2 procurement fields and regenerates manufacturing files, modifying the schematic, PCB, and exports.
- `route_board.py`: regenerates routing from the archived placement; it overwrites subsequent manual PCB edits.
- `build_design.py`: generates the initial design, with a guard against overwriting a routed project.

Commit your work before modifying the ordered design or rerunning generation scripts.

## References and attribution

- [Digilent Pmod specification](https://digilent.com/reference/_media/reference/pmod/pmod-interface-specification-1_3_0.pdf)
- [Seeed XIAO ESP32-C3](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/)
- [Tang Primer 25K documentation](https://dl.sipeed.com/shareURL/TANG/Primer_25K/02_Schematic)
- [KiCad library licensing](https://www.kicad.org/libraries/license/)

Footprints use or adapt KiCad standard libraries. The Pmod header derives from the standard 2x6 right-angle header with modified pad numbering and markings. Third-party materials retain their respective licenses.
