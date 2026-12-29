# Requirements of POLARIS-Scan

What the tool does, in sentences that a test can check.

- Each requirement has a code, which never changes. A number is never used again.
- The status is `planned`, `implemented` or `withdrawn`. A planned requirement names its issue; a withdrawn one stays in the list. An implemented requirement that an open issue is going to change names that issue.
- A test cites the codes of the requirements it checks with the `req` marker of `pytest`. The marker comes with step 2 of #19: until then no test cites a code.
- The numbers `REQ-FF-002`, `REQ-VER-004` and `REQ-VER-006` are not used.

This version describes `main` at commit `977927a`. It was written by reading the code and by running the tool on the 53 cases at the end of the file, with Python 3.13, pyosys 0.60 and Verilator 5.054 on macOS. The cases use the NanGate 45 nm library; two of them use IHP SG13G2.

The evidence column says where a requirement comes from, until a test cites it: `file:line` points to the code at the commit above, and `cNN` is one of the cases.

The cases ran on macOS only, and the tool was started as `python polaris_scan.py` from a checkout. c01, c02 and c04 were also started with the installed command: the results are the same, except that c04 then ends as c03, because the model of the cells is looked for inside the installation.

## Command line

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-CLI-001 | The tool shall be started as `polaris-scan <file>`, where `<file>` is the configuration file. | implemented | `setup.py:43`, `polaris_scan.py:51` |
| REQ-CLI-002 | `-v` or `--version` shall print `POLARIS-Scan <version>` and end with exit code 0. | implemented | `polaris_scan.py:50`, c02 |
| REQ-CLI-003 | Without a configuration file the tool shall print the usage text and end with exit code 1. | implemented | `polaris_scan.py:55-57`, c01 |
| REQ-CLI-004 | When the command line is `polaris-scan <file>`, the exit code shall be 0 when the chains are inserted and the verification passes, and 1 in every other case. | implemented | `polaris_scan.py:91-97`, all the cases with a configuration file |

Note on REQ-CLI-004: a command line that `argparse` rejects, such as an unknown option, ends with exit code 2 (c50). The list does not promise it.

## Configuration file

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-CFG-001 | The configuration file shall be read one line at a time. A line holds one command: a name followed by its arguments, separated by blanks. Quotes group words as in a POSIX shell. | implemented | `parser.py:117-133`, c05, c30 |
| REQ-CFG-002 | Empty lines, and lines whose first character after the blanks is `#`, shall be ignored. | implemented | `parser.py:119-122`, c05 |
| REQ-CFG-003 | The commands shall be those of the table below. | implemented | `parser.py:58-115`, c05 |
| REQ-CFG-004 | When a command is given more than once, the last one shall be used. This holds for every command of the table. | implemented | `parser.py:58-99`, c39 |
| REQ-CFG-005 | `set_operation` shall be mandatory and shall accept only `chain`. | implemented | `parser.py:141-147`, c23, c23b, c39 |
| REQ-CFG-006 | `read_verilog` and `set_liberty` shall be mandatory. | implemented | `parser.py:150-151`, `parser.py:177-178`, c28 |
| REQ-CFG-007 | `set_n_chains` shall take an integer of at least 1. | implemented | `parser.py:94-99`, `parser.py:180-181`, c07, c08 |
| REQ-CFG-008 | Without `set_output_name` the scan netlist shall be written next to the input netlist. A final `.synth.v` or `.v` of the input name is replaced by `.scan.v`; any other name gets `.scan.v` added. | implemented | `parser.py:166-174`, c19 |
| REQ-CFG-009 | An error in the configuration shall end the run with a message on the standard error and exit code 1, before any file is written. The errors are: configuration file not found, quotes not closed, mandatory command missing, operation not supported, number of chains not valid. | implemented | `polaris_scan.py:95-97`, c07, c08, c23, c23b, c24, c28, c30 |
| REQ-CFG-010 | A relative path shall be taken from the directory where the tool is started, not from the directory of the configuration file. | implemented | `parser.py:58-77` (paths are passed on unchanged), c49 |

| Command | Argument | Default |
|---|---|---|
| `set_operation` | `chain` | mandatory |
| `read_verilog` | input netlist | mandatory |
| `set_liberty` | Liberty file of the library | mandatory |
| `set_clock` | net of the functional clock | `clk` |
| `set_n_chains` | number of chains | `1` |
| `set_output_name` | scan netlist | from the input name (REQ-CFG-008) |
| `set_work_dir` | directory of the report and of the work files | `log` |
| `set_sin`, `set_sout` | scan input and scan output port | `sin`, `sout` |
| `set_shift` | scan enable port | `shift` |
| `set_tck` | test clock port | `tck` |
| `set_test` | test mode port | `test` |

## Inputs

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-IN-001 | The design shall be a gate-level netlist in Verilog, in one file. | implemented | `chain.py:127-128` |
| REQ-IN-002 | The design shall be a netlist of cells of the given library. Logic that is not made of cells of the library, such as a continuous assignment with an operator, shall be mapped to cells of the library before the insertion. | implemented | `chain.py:171-180`, c26 |
| REQ-IN-003 | The top module shall be the one marked with the `top` attribute, or the only module of the file. Otherwise Yosys chooses it and the design is flattened. | implemented; to be changed by #20 | `chain.py:129-162`, c04, c12, c13 |
| REQ-IN-004 | The library shall be one Liberty file, plain or compressed with gzip. | implemented | `lib2flipflop.py:488-496`, c40 |

## Which cells are chained

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-FF-001 | A cell of the library shall be a chainable flip-flop when its Liberty description has all of these: an `ff` group; a clock that is one pin, active on the rising edge; a next state equal to one input pin (`D`); an output equal to the state (`Q`); no scan function. A cell marked `dont_use` that is already in the netlist is chainable too. | implemented | `lib2flipflop.py:516-530` |
| REQ-FF-003 | Every instance of a chainable cell in the top module shall be put in a chain. | implemented; to be changed by #20 | `chain.py:186-196`, c04 |
| REQ-FF-004 | Asynchronous set and reset pins of the chained flip-flops shall not be changed. | implemented | `chain.py:284-296`, c31 |
| REQ-FF-005 | A chainable flip-flop whose `Q` pin is not connected shall be chained all the same. | implemented | `chain.py:279-282`, c18 |
| REQ-FF-006 | Sequential cells of the library that are not chainable (latches, falling-edge flip-flops, others) shall stay in the netlist as they are, and a warning shall give their number. | implemented | `chain.py:199-214`, c35, c48 |
| REQ-FF-007 | A chainable flip-flop whose `D` or clock pin is not connected shall end the run with an error. | implemented | `chain.py:277-278`, c41 |
| REQ-FF-008 | When the top module has no chainable flip-flop the run shall end with an error and no netlist shall be written. | implemented | `chain.py:216-225`, c22, c27 |

Note on REQ-FF-006: on NanGate 45 nm a scan flip-flop that is already in the netlist does not stay as it is. It is taken for a plain flip-flop and it gets a multiplexer (c35): it is a defect, #17. On IHP SG13G2 it stays, with the warning (c48).

## Chains

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-CHAIN-001 | Each chained flip-flop shall get one 2:1 multiplexer cell of the library in front of `D`. With the scan enable at 0, `D` receives the net it had before; at 1 it receives the scan path. | implemented; to be changed by #17 | `chain.py:284-291`, c04 |
| REQ-CHAIN-002 | The multiplexer shall be a non-inverting 2:1 multiplexer of the library, recognised from the Liberty function of the cells with three inputs and one output, and not from its name. Among the cells not marked `dont_use`, the one with the smallest area is used. | implemented | `lib2flipflop.py:441-464`, `lib2flipflop.py:575-586`, c04 |
| REQ-CHAIN-003 | In a chain the scan path shall go from the scan input port to the first flip-flop, from the `Q` of each flip-flop to the next one, and from the `Q` of the last one to the scan output port. | implemented | `chain.py:268-304`, c04 |
| REQ-CHAIN-004 | With `set_n_chains N` the tool shall split the flip-flops into N chains of consecutive flip-flops. The lengths shall differ by one at most, and the longer chains shall come first. | implemented | `chain.py:88-94`, c06b, c43 |
| REQ-CHAIN-005 | When N is larger than the number of flip-flops, N shall become that number, with a warning. | implemented | `chain.py:228-231`, c06 |
| REQ-CHAIN-006 | The same input shall give the same order of the flip-flops in the chains on repeated runs. | implemented | `chain.py:186`, c20 |
| REQ-CHAIN-007 | The tool shall add these ports to the top module: scan input, scan enable, test clock and test mode as inputs, scan output as output. With N larger than 1 the scan input and scan output ports are numbered from 0 (`sin0`, `sout0`, and so on); the other three are shared. | implemented; to be changed by #18 | `chain.py:241-251`, c06b, c37 |
| REQ-CHAIN-008 | The cells and nets added by the tool shall have fixed names that start and end with `__`: `__clk_mux__`, `__clk_source__`, `__scan_mux_cell_<i>__`, `__scan_mux_<i>__`, `__scan_q_<i>__`. `<i>` counts the flip-flops along the chains, from 0. | implemented | `chain.py:254-286`, c04, c18 |

Note on REQ-CHAIN-008: the obligation is that what the tool adds can be told from the rest by its name. The names of the list change with #17 and #18.

## Clock

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-CLK-001 | The functional clock shall be one net of the top module, named by `set_clock`. When no net has that name the run shall end with an error. | implemented; to be changed by #18 | `chain.py:237-239`, c09 |
| REQ-CLK-002 | One 2:1 multiplexer, `__clk_mux__`, shall select the functional clock when the test mode port is 0 and the test clock when it is 1. Its output, `__clk_source__`, shall drive the clock pin of every chained flip-flop. | implemented; to be withdrawn by #18 | `chain.py:254-259`, `chain.py:296`, c04 |
| REQ-CLK-003 | Sequential cells that are not chained shall keep their clock. | implemented | `chain.py:293-296`, c35, c48 |

## Function of the circuit

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-FUN-001 | For a design where the clock port drives the clock pin of every flip-flop directly: with test mode and scan enable at 0, the scan netlist shall behave as the input netlist on the original ports, whatever the test clock and the scan inputs do. | implemented | by construction, from REQ-CHAIN-001 and REQ-CLK-002; the tool does not check it, and no case does: its test is the matter of #3 |

## Outputs

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-OUT-001 | The scan netlist shall be a Verilog file at the output path. Missing directories are created and an existing file is replaced. | implemented | `chain.py:310-311`, c19, c20 |
| REQ-OUT-002 | The first line of the scan netlist shall be a comment with the description of the chains in JSON: `/* POLARIS-Scan METADATA: '<json>' END POLARIS-Scan METADATA */`. Its fields are in the table below. | implemented; to be changed by #8 and #18 | `chain.py:317-327`, c04, c06b |
| REQ-OUT-003 | The scan netlist shall be written before the verification, and it shall stay when the verification fails or cannot run. | implemented | `polaris_scan.py:70-93`, c03, c25, c32 |
| REQ-OUT-004 | Yosys shall be able to read the scan netlist again, with the cells of the library as black boxes. | implemented | the 30 scan netlists of the cases |
| REQ-OUT-005 | Ports, nets and cells of the input netlist shall keep their names, and the cells shall keep their types. Two exceptions: in a flattened design the cells of the sub-modules take the path of their instance in front of the name (`u.la`); the cells made by the mapping of REQ-IN-002 have new names. | implemented | c04, c13, c26, c37 |
| REQ-OUT-006 | Attributes of the module, of the nets and of the cells of the input netlist shall be kept. | implemented | c44 |
| REQ-OUT-007 | A partial STIL (IEEE 1450) file shall be written next to the scan netlist, with the last suffix of its name replaced by `.stil`. It shall have the ports of the top module, one bit per signal, their groups, the chains with their flip-flops from scan input to scan output, the timing, and the procedures `load_unload` (test clock, test mode and scan enable at 1) and `capture` (functional clock, test mode and scan enable at 0). | implemented; to be changed by #18 | `stil.py`, `tests/test_stil.py` |
| REQ-OUT-008 | When the functional clock is not a one-bit input port of the top module, the STIL file shall not be written and a warning shall say so. | implemented | `chain.py`, `tests/test_stil.py` |

| Field | Content |
|---|---|
| `sin`, `sout` | scan input and scan output port of the first chain |
| `shift` | scan enable port |
| `internalCount` | number of chained flip-flops |
| `boundaryCount` | always 0 |
| `order` | all the chained flip-flops in chain order, each as `{"name": <instance>, "width": 1, "kind": "dff", "ordinal": 0}` |
| `chains` | only with more than one chain: for each chain its `sin`, `sout` and `order` |

The test clock, the test mode port and the functional clock are not in the metadata.

## Verification

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-VER-001 | After the insertion the tool shall simulate the scan netlist with Verilator. | implemented | `polaris_scan.py:81-93` |
| REQ-VER-002 | The simulation shall use a Verilog model of the cells of the library. The model is a file at a fixed path inside the installation, chosen from the text of the Liberty path: `15nm`, `45nm`, `130nm` or `sg13g2`. | implemented; to be changed by #6 | `verifier.py:52-73`, c04, c25 |
| REQ-VER-003 | Shift test. With test mode and scan enable at 1, an alternating pattern shall be shifted into every chain with the test clock and read at the scan outputs. A wrong bit shall fail the verification. | implemented | `verifier.py:176-230`, c04, c32 |
| REQ-VER-005 | Clock isolation test. With test mode and scan enable at 0, five pulses of the test clock shall leave every scan output as it was. | implemented; to be changed by #18 | `verifier.py:279-299` |
| REQ-VER-007 | A failed verification shall be written in the log and shall give exit code 1. | implemented | `polaris_scan.py:91-93`, c32 |
| REQ-VER-008 | The work files of the verification shall be in `<work_dir>/verilator_obj`. | implemented | `verifier.py:330`, c04 |

## Report

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-LOG-001 | The messages of the insertion and of the verification shall be written to `<work_dir>/polaris_scan.rpt` and to the standard error. The file is replaced at every run. | implemented | `log.py:33-46`, c04 |
| REQ-LOG-002 | The log shall name every chained flip-flop with its chain and with its index `<i>` of REQ-CHAIN-008. It shall give the number of flip-flops, the number and the lengths of the chains, the multiplexer cell, the warnings, the result of the verification, and a table of time and memory for each phase. | implemented | `chain.py:300`, `chain.py:330-332`, c06b, c43 |
| REQ-LOG-003 | `<work_dir>/profile.json` shall hold, for the phases `chain` and `verify`: wall time, CPU time of the tool and of its child processes, memory at the start, at the end and at the peak. | implemented | `profiling.py:173-177`, c04 |

## Installation

| Code | Requirement | Status | Evidence |
|---|---|---|---|
| REQ-ENV-001 | The tool shall be a Python package that installs the command `polaris-scan`. | implemented | `setup.py:33-46` |
| REQ-ENV-002 | To run, the tool shall need the Python bindings of Yosys (`pyosys`, version 0.60) and `psutil`, which the package declares as its dependencies, and Verilator, `make` and a C++ compiler. | implemented | `setup.py:37-40`, `chain.py:63`, `profiling.py:41`, `verifier.py:346-381`, `Dockerfile:37-43` |

## Limits

What the tool does not do today. A limit is not a requirement: an issue can lift it, and then the line goes away.

- Latches and falling-edge flip-flops are not chained (REQ-FF-006). #18 asks what to do with the falling edge.
- Cells with more than one bit are not chained: REQ-FF-001 asks for an `ff` group. No case covers them.
- The scan cells of the library are not used, and scan cells or scan chains that are already in the input are not recognised (#17).
- A cell cannot be left out of the chains on request (REQ-FF-003).
- A design with more than one clock is not handled (#18).
- The hierarchy of the design is not kept. A design with several modules is flattened; when its top module is marked with the `top` attribute it is not, and the flip-flops of the sub-modules are left out of the chains without a warning (REQ-IN-003, REQ-FF-003; c12, c13; #20).
- Asynchronous set and reset are not checked. A flip-flop whose set or reset is active during the shift breaks its chain, and only the verification can see it (c16, c32, c33, c34).
- The order of the flip-flops in a chain cannot be chosen (REQ-CHAIN-006).
- The number of the chains can be set, their maximum length cannot (REQ-CFG-007).
- The scan ports are always new ports: a port of the design cannot be used (REQ-CHAIN-007, c11).
- Tri-state buses and bidirectional ports are not handled during the shift. No case covers them.
- Timing is not checked: scan enable is an ideal net, and the hold time on the scan path is left to place and route.
- The verification cannot be turned off (REQ-VER-001).
- The model of the cells that the verification needs is not in the repository, and nothing writes it: from a clean clone the verification cannot run, and the run ends with exit code 1 (REQ-VER-002, c03; #6).
- The design is one Verilog file and the library is one Liberty file (REQ-IN-001, REQ-IN-004; #15).
- The STIL file has no patterns and no pseudo primary inputs and outputs, and it does not say which inputs are asynchronous sets or resets (REQ-OUT-007). There is no SCANDEF file.

Out of scope, with no date: test compression, self-test, core wrappers, clocks generated on the chip, test points, more than one test mode, boundary scan, scan styles other than the multiplexed flip-flop.

## Cases

Each case is a netlist written by hand and a configuration file. The cells are those of NanGate 45 nm, and of IHP SG13G2 in c47 and c48. The base netlist has three `DFF_X1` in a row, `ra`, `rb` and `rc`, on the clock `clk`.

The netlists and the configuration files of the cases are not in the repository: the table says what each one holds. They can become the first tests of #10.

The Liberty files are the ones that `scripts/get_libs.py` downloads. Except in c03, the model of the cells (REQ-VER-002) was written from the Liberty file with Yosys, with `read_liberty -ignore_miss_func` and `write_verilog -noattr`, and put where the tool looks for it; the Liberty file was at a path with `45nm` or `130nm` in it.

| Case | Input | Result |
|---|---|---|
| c01 | no argument | usage text, exit code 1 |
| c02 | `--version` | `POLARIS-Scan 0.1.0`, exit code 0 |
| c03 | base netlist, repository as cloned | scan netlist written, model of the cells not found, exit code 1 |
| c04 | base netlist | one chain `rc`, `rb`, `ra`; verification passes; exit code 0 |
| c05 | unknown command; text after an argument; command without argument; indented comment | exit code 0; the warning for the unknown command is on the standard error only |
| c06 | 5 chains for 3 flip-flops | 3 chains, with a warning |
| c06b | 2 chains for 3 flip-flops | lengths 2 and 1; ports `sin0`, `sin1`, `sout0`, `sout1` |
| c07 | `set_n_chains 0` | error, exit code 1, no file written |
| c08 | `set_n_chains abc` | error, exit code 1, no file written |
| c09 | `set_clock foo` | `Clock port 'foo' not found`, exit code 1 |
| c10 | netlist file missing | error of Yosys on the standard output, exit code 1 |
| c11 | the design has an input `test` | assertion of Yosys, exit code 1 |
| c11b | the design has a net `shift` | assertion of Yosys, exit code 1 |
| c12 | two modules, top marked `top`; two flip-flops in the sub-module, one in the top | one flip-flop chained, no warning; the verification does not build; exit code 1 |
| c13 | as c12, top not marked | flattened; three flip-flops chained; two clock warnings; exit code 0 |
| c14 | library without `MUX2_X1` and `MUX2_X2` | `KeyError` traceback, exit code 1 |
| c15 | one flip-flop on `clk`, one on a second port `clk2` | both on `__clk_source__`; one warning; verification passes; exit code 0 |
| c16 | a `DFFR_X1` whose reset pin is driven by a data input | test 1 fails, exit code 1 |
| c17 | an input port of 128 bits | the verification does not build, exit code 1 |
| c18 | flip-flops used through `QN` only | nets `__scan_q_<i>__` on `Q`; exit code 0 |
| c19 | netlist `sub/x.synth.v`, no output name, no work directory | `sub/x.scan.v` and `log/`; exit code 0 |
| c20 | c04 run twice | the two scan netlists are identical |
| c21 | netlist `my net.v` | Yosys looks for `my`; exit code 1 |
| c22 | one inverter, no flip-flop | `No flip-flop found`, exit code 1, no netlist |
| c23 | no `set_operation` | error, exit code 1 |
| c23b | `set_operation atpg` | error, exit code 1 |
| c24 | configuration file missing | error, exit code 1 |
| c25 | Liberty file at a path without the technology in it | scan netlist written; model of the cells not chosen; exit code 1 |
| c26 | an `assign` with `? :` in the netlist | mapped to `MUX2_X1`; chain order `ra`, `rb`; exit code 0 |
| c27 | flip-flops as an `always` block | `No flip-flop found`, exit code 1 |
| c28 | no `set_liberty` | error, exit code 1 |
| c29 | Liberty file missing | error in the report, exit code 1 |
| c30 | quotes not closed | error, exit code 1 |
| c31 | `DFFR_X1` with reset port `rst_n` | verification passes, exit code 0 |
| c32 | `DFFR_X1` with reset port `HRESETn` | test 1 fails, exit code 1 |
| c33 | `DFFR_X1` with reset port `arst_b` | test 1 fails, exit code 1 |
| c34 | `DFFS_X1` with set port `set` | test 1 fails, exit code 1 |
| c35 | a `DFF_X1`, a latch `DLH_X1`, a scan flip-flop `SDFF_X1` | latch left as it was, with a warning; `SDFF_X1` chained with a multiplexer; exit code 0 |
| c36 | one flip-flop on `clk`, one on `clk` through an inverter | both on `__clk_source__`; one warning; verification passes; exit code 0 |
| c37 | instances `\r[0]` and `\r[1]`; the five port names changed | exit code 0 |
| c38 | `set_sin scan` and `set_sout scan` | assertion of Yosys, exit code 1 |
| c39 | `set_operation chain chain`; `set_sin` and `set_n_chains` twice | the last ones are used; exit code 0 |
| c40 | Liberty file compressed with gzip | exit code 0 |
| c41 | a flip-flop without `D` | `rb: pin D or CK not connected`, exit code 1 |
| c42 | `set_clock q0`, a net that is not a port | chains inserted with three warnings; the verification does not build; exit code 1 |
| c43 | 7 flip-flops in 3 chains | lengths 3, 2 and 2 |
| c44 | attributes on the module, on a net and on a flip-flop | the three attributes are in the scan netlist; exit code 0 |
| c45 | the flip-flops receive `clk` through a `CLKBUF_X1` | both on `__clk_source__`, the buffer drives nothing; two warnings; verification passes; exit code 0 |
| c46 | `set lib <path>` and `set_liberty $lib` | warning for `set` on the standard error; file `$lib` not found; exit code 1 |
| c47 | SG13G2: two `sg13g2_dfrbp_1` and a `sg13g2_dfrbpq_1`, reset port `rst_n` | one chain with `sg13g2_mux2_1`; verification passes; exit code 0 |
| c48 | SG13G2: a `sg13g2_dfrbp_1`, a scan flip-flop `sg13g2_sdfrbp_1`, a latch `sg13g2_dlhq_1` | one flip-flop chained; the other two left as they were, with a warning; exit code 0 |
| c49 | base netlist and configuration file in `sub/`, with `read_verilog three.v`; tool started one directory above | Yosys does not find `three.v`; exit code 1 |
| c50 | `--bogus` | usage error of `argparse` on the standard error, exit code 2 |
