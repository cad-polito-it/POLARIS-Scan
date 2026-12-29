# Polaris-Scan v.0.1
<p align="center">
  <img src="polarisscan.png" alt="Polaris icon" width="500">
</p>

This guide provides instructions to install, configure, and run **Polaris-Scan**.

## Requirements

- **Docker** (recommended), **or**
- A local environment with **Python 3.10+**, **Verilator**, `make`, and a C++ compiler (e.g., `g++`).

## Installation

### With Docker

```bash
make build
make run
```

### Without Docker

```bash
pip install .
polaris-scan --version
```

Make sure `verilator`, `make`, and a C++ compiler are available in your `PATH`, as they are required for post-insertion verification.

## Technology Libraries

Technology libraries are **not** stored in this repository. Use the provided script to download supported open-source Liberty files from pinned commits into `Tech/`:

```bash
make get_libs
# or directly with Python (all, or a subset):
python3 scripts/get_libs.py
python3 scripts/get_libs.py nangate45
python3 scripts/get_libs.py sg13g2
```

| Library | Source | Tag / Commit | Licence |
| --- | --- | --- | --- |
| **NanGate 45 nm** | `The-OpenROAD-Project/OpenROAD-flow-scripts` | `26Q4` (`ecb3cfdeb1cafd5c096dc4b3700f97a50329509c`) | Apache 2.0 (distribution licence) |
| **IHP SG13G2** | `IHP-GmbH/IHP-Open-PDK` | `v.0.4.0` (`266cbed6138836b16a83e744709342574f2aedcc`) | Apache 2.0 |

* **NanGate 45 nm:** the header inside the `.lib` file mentions a licence agreement with restrictions, while the upstream OpenROAD distribution ships it with the Apache 2.0 text. The licence stated above is the one of the distribution.
* **IHP SG13G2:** this pinned version is newer than older 2024 snapshots; netlists synthesized with earlier versions should be regenerated.
* **Using a local library:** you can pass any Liberty file already on your machine via `set_liberty /path/to/your/library.lib`.

## Quick Start

1. **Download the libraries** (inside or outside Docker):
```bash
make get_libs
```


2. **Prepare a synthesized netlist** mapped to the chosen Liberty file (see [Input Netlist](https://www.google.com/search?q=%23input-netlist) below).
3. **Create a TCL configuration file** (e.g., `run_45nm.tcl`):
```tcl
set_operation chain
set_liberty Tech/Syn_libraries/nangate45/NangateOpenCellLibrary_typical.lib
read_verilog design_45nm.synth.v
set_output_name design_45nm.scan.v
set_work_dir log
set_clock clk
```


4. **Run Polaris-Scan:**
```bash
polaris-scan run_45nm.tcl
```



## Input Netlist

Polaris-Scan expects a structural Verilog netlist **already synthesized and mapped** to the standard cells defined in the Liberty file given with `set_liberty`.

If you are starting from RTL, you can produce a compatible netlist with Yosys:

```text
read_verilog <design.v>
hierarchy -check -top <top_module>
proc; opt; fsm; opt; memory; opt
techmap; opt
dfflibmap -liberty Tech/Syn_libraries/nangate45/NangateOpenCellLibrary_typical.lib
abc -liberty Tech/Syn_libraries/nangate45/NangateOpenCellLibrary_typical.lib
clean -purge
write_verilog -noattr <design_45nm.synth.v>
```

## Configuration

### Supported TCL Commands

#### Mandatory Commands

| Command | Description |
| --- | --- |
| `set_operation chain` | Defines the operation stage to execute (currently `chain`). |
| `read_verilog <file.synth.v>` | Path to the structural synthesized netlist. |
| `set_liberty <file.lib>` | Path to the Liberty standard cell library file. |

#### Optional Commands

| Command | Default | Description |
| --- | --- | --- |
| `set_clock <name>` | `clk` | Name of the primary functional clock port. |
| `set_n_chains <N>` | `1` | Number of parallel scan chains to insert. Flip-flops are balanced across chains to minimize shift depth. |
| `set_output_name <file>` | `<stem>.scan.v` | Destination path/filename for the generated scan netlist. |
| `set_work_dir <dir>` | `log` | Destination directory for logs and profiling reports. |
| `set_sin <name>` | `sin` | Base name for scan-in port(s) (`sin0`..`sin<N-1>` when `n_chains > 1`). |
| `set_sout <name>` | `sout` | Base name for scan-out port(s) (`sout0`..`sout<N-1>` when `n_chains > 1`). |
| `set_shift <name>` | `shift` | Name for the scan enable / shift control port. |
| `set_tck <name>` | `tck` | Name for the dedicated test clock port. |
| `set_test <name>` | `test` | Name for the test mode select port controlling the clock multiplexer. |

### Example: Multiple Scan Chains

To insert 4 parallel scan chains into a design:

```tcl
set_operation chain
set_liberty Tech/Syn_libraries/nangate45/NangateOpenCellLibrary_typical.lib
read_verilog design_45nm.synth.v
set_clock clk_i
set_n_chains 4
set_work_dir log

```

## Verification and Exit Codes

After every scan insertion, Polaris-Scan runs a **Verilator** simulation to verify the inserted scan chain(s). That check determines the exit code:

* `0`: insertion and verification passed.
* `1`: an error occurred or verification failed.

## Generated Outputs

Upon completion, Polaris-Scan produces:

* `<stem>.scan.v`: Structural Verilog netlist containing the stitched scan chain(s) and clock multiplexer (`__clk_source__ = test ? tck : clk`). The netlist begins with a self-describing JSON metadata header (`POLARIS-Scan METADATA`) recording the flip-flop order and port mappings.
* `<stem>.scan.stil`: Partial STIL (IEEE 1450) protocol for the ATPG, next to the netlist and with the same name: signals, signal groups (`_pi`, `_po`, `_io`, `_si`, `_so`, `_clk`), scan chains, timing, and the `load_unload` and `capture` procedures. The ATPG adds the patterns and, in place of the two `// POLARIS-Scan: pseudo ...` comments, the pseudo primary inputs and outputs. During `load_unload` it must hold asynchronous sets and resets inactive: the tool does not identify them. The file is not written when the clock is not an input port.
* `<work_dir>/polaris_scan.rpt`: Detailed execution log reporting detected flip-flop families, multiplexer selection, and chaining statistics.
* `<work_dir>/profile.json`: Performance metrics recording wall time, CPU time, and RSS peak memory consumption.
* `verilator_obj/`: Directory containing the compiled Verilator simulation objects generated during verification.

## Known Limits

- **Clock structures:** full handling of complex clock structures (such as clock gating, inverted clocks, divided clocks, and multiple clocks) is tracked in issue #8.
- **Libraries:** additional open-source libraries (e.g., ASAP7) are tracked in issue #2.
- **Verification:** equivalence checking and expanded verification coverage are tracked in issues #3 and #6.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or a pull request.

## License

The source code of this project is licensed under the **MIT License** (see the `LICENSE` file for details).

<p align="center">
  <strong>Politecnico di Torino</strong> - CAD &amp; Reliability Group<br>
  <a href="https://cad.polito.it">cad.polito.it</a>
</p>
