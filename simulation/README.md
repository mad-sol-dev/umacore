# Simulation of the module

[← Start page](../README.md) · [Documentation](../docs/README.md)

One memory cycle of both boards in the browser, built from the traced connections and the data sheets. Written by Claude with the maintainer, see [How this came about](../docs/how_this_came_about.md). It runs without the module and proves nothing about it: the results are *calculated*, and the cores in it are a simple model (*assumed*).

| Page | Content |
|---|---|
| [Interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) | block diagram, step by step: a word is read, held and written back, or a new one is written. Start here. One click opens [both boards beside it](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html?nets=1), with the active nets lit on the copper |
| [Simulation page](https://mad-sol-dev.github.io/umacore/simulation/sim_probe.html) | the same run signal by signal; a click on an edge shows what caused it and where each delay comes from |
| [Simulation from the netlist](netlist_simulation.md) | how it works, the times of one cycle, how to drive the module, what the factory changes did, data sheet values, limits |
| [Equations of the joined boards](module_equations.md) | generated check record, not one to read through |

From github.com, download [interactive_model.html](interactive_model.html) or [sim_probe.html](sim_probe.html) and open it in a browser; each works as a single file; only the pictures of the boards come from the web then.

The wiring comes from the two KiCad boards in [`kicad/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad). After a change there the scripts in [`tools/`](https://github.com/mad-sol-dev/umacore/tree/main/simulation/tools) of this folder bring the pages up to date and check them, see [checking it](netlist_simulation.md#checking-it).

What the markers (*measured*, *traced*, *calculated*, *assumed* …) stand for: [markers](../docs/README.md#markers).
