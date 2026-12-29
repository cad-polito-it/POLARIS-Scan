# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

# Partial STIL (IEEE 1450) protocol of a scan netlist: everything up to
# Procedures. The ATPG completes it with PatternBurst, PatternExec and Pattern.
#
# Pseudo primary inputs/outputs are left to the ATPG. STIL allows only one
# Signals block, so the file has two marker comments that the ATPG can replace:
#   PPI_SIGNALS_MARK  inside Signals:      "<cell>" Pseudo;
#   PPI_GROUPS_MARK   inside SignalGroups: _ppi = '...'; _ppo = '...';
# The flip-flops, from scan-in to scan-out, are in the ScanCells of each chain.

PPI_SIGNALS_MARK = "// POLARIS-Scan: pseudo signals"
PPI_GROUPS_MARK = "// POLARIS-Scan: pseudo signal groups"


def port_bits(name, width, start_offset=0):
    """Names of the bits of a port, from the highest index to the lowest."""
    if width == 1:
        return [name]
    return [f"{name}[{i}]" for i in reversed(range(start_offset, start_offset + width))]


def stil_protocol(ports, chains, clk_name, tck_name, test_name, shift_name):
    """Returns the text of the partial STIL file.

    ports:  (bit name, direction) of the top module, direction being "In",
            "Out" or "InOut".
    chains: chains_meta of chain_scan(), each chain listed from sin to sout.
    """
    sins = [c["sin"] for c in chains]
    souts = [c["sout"] for c in chains]
    clocks = [clk_name, tck_name]
    control = {*sins, *souts, *clocks, test_name, shift_name}

    def functional(direction):
        return [n for n, d in ports if d == direction and n not in control]

    groups = {
        "_pi": functional("In"),
        "_po": functional("Out"),
        "_io": functional("InOut"),
        "_si": sins,
        "_so": souts,
        "_clk": clocks,
    }
    groups = {g: names for g, names in groups.items() if names}   # no empty groups in STIL

    def fill(group, value):
        """`group=value...;` with one value per signal, nothing without the group."""
        return f"{group}={value * len(groups[group])}; " if group in groups else ""

    attributes = {**dict.fromkeys(sins, " { ScanIn; }"), **dict.fromkeys(souts, " { ScanOut; }")}
    out = ["STIL 1.0;", "", "Signals {"]
    out += [f'  "{n}" {d}{attributes.get(n, ";")}' for n, d in ports]
    out += [f"  {PPI_SIGNALS_MARK}", "}", "", "SignalGroups {"]
    for group, names in groups.items():
        expr = " +\n    ".join(f'"{n}"' for n in names)
        out.append(f"  {group} = '{expr}';")
    out += [f"  {PPI_GROUPS_MARK}", "}", "", "ScanStructures {"]
    for i, chain in enumerate(chains):
        out += [
            f'  ScanChain "chain{i}" {{',
            f'    ScanLength {len(chain["order"])};',
            f'    ScanIn "{chain["sin"]}";',
            f'    ScanOut "{chain["sout"]}";',
            "    ScanInversion 0;",
            f'    ScanMasterClock "{tck_name}";',
            "    ScanCells",
            *(f'      "{ff["name"]}"' for ff in chain["order"]),
            "    ;",
            "  }",
        ]
    out += ["}", ""]

    # Inputs change at 0 ns, outputs are compared at 40 ns, clocks rise at 50 ns:
    # in the shift, sout is compared before the edge that moves the chain.
    drive = "01ZN { '0ns' D/U/Z/N; }"
    compare = "LHTX { '0ns' X; '40ns' L/H/T/X; }"
    waves = {"_pi": drive, "_po": compare, "_io": f"{drive} {compare}", "_si": drive, "_so": compare}
    out += ["Timing {", "  WaveformTable _default_WFT_ {", "    Period '100ns';", "    Waveforms {"]
    out += [f"      {g} {{ {w} }}" for g, w in waves.items() if g in groups]
    out += [f'      "{n}" {{ 01 {{ \'0ns\' D/U; }} }}' for n in (test_name, shift_name)]
    out += [
        "      _clk { 01P { '0ns' D/U/D; '50ns' D/U/U; '80ns' D/U/D; } }",
        "    }", "  }", "}", "",
        "Procedures {",
        "  load_unload {",
        "    W _default_WFT_;",
        f'    C {{ "{test_name}"=1; "{shift_name}"=1; {fill("_clk", "0")}}}',
        f'    Shift {{ V {{ {fill("_si", "#")}{fill("_so", "#")}"{tck_name}"=P; }} }}',
        "  }",
        "  capture {",
        "    W _default_WFT_;",
        f'    C {{ "{test_name}"=0; "{shift_name}"=0; {fill("_clk", "0")}{fill("_si", "0")}{fill("_so", "X")}}}',
        f'    V {{ {fill("_pi", "#")}{fill("_io", "#")}{fill("_po", "#")}}}',
        f'    V {{ {fill("_po", "X")}"{clk_name}"=P; }}',
        "  }",
        "}", "",
    ]
    return "\n".join(out)
