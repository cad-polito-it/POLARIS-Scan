# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

# A design with sub-modules is flattened before the insertion, whether its top
# module is marked with the `top` attribute or not, and a warning says so: no
# flip-flop of a sub-module is left out of the chains in silence. REQ-IN-003
# and REQ-FF-003; #20 will keep the hierarchy.

import json
import logging
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(REPO_ROOT))
from chain import chain_scan

LIBERTY = """library (tiny) {
  cell (DFF) {
    ff (IQ, IQN) { next_state : "D"; clocked_on : "CK"; }
    pin (D)  { direction : input; }
    pin (CK) { direction : input; clock : true; }
    pin (Q)  { direction : output; function : "IQ"; }
  }
  cell (MUX2) {
    pin (A) { direction : input; }
    pin (B) { direction : input; }
    pin (S) { direction : input; }
    pin (Z) { direction : output; function : "((S & B) | (A & !S))"; }
  }
}
"""

LEAF = """module leaf (clk, d, q);
  input clk, d;
  output q;
  wire m;
  DFF la (.D(d), .CK(clk), .Q(m));
  DFF lb (.D(m), .CK(clk), .Q(q));
endmodule
"""

MID = """module mid (clk, d, q);
  input clk, d;
  output q;
  wire m;
  leaf v (.clk(clk), .d(d), .q(m));
  DFF mf (.D(m), .CK(clk), .Q(q));
endmodule
"""

TOP = """(* top = 1 *)
module dut (clk, a, y);
  input clk, a;
  output y;
  wire w;
  leaf u (.clk(clk), .d(a), .q(w));
  DFF rt (.D(w), .CK(clk), .Q(y));
endmodule
"""

TOP_TWICE = """(* top = 1 *)
module dut (clk, a, y);
  input clk, a;
  output y;
  wire w1, w2;
  leaf u1 (.clk(clk), .d(a), .q(w1));
  leaf u2 (.clk(clk), .d(w1), .q(w2));
  DFF rt (.D(w2), .CK(clk), .Q(y));
endmodule
"""

# name of the case: (netlist, flip-flops of the design, each by its path)
DESIGNS = {
    "used once": (LEAF + TOP, ["rt", "u.la", "u.lb"]),
    "used twice": (LEAF + TOP_TWICE, ["rt", "u1.la", "u1.lb", "u2.la", "u2.lb"]),
    "two levels": (LEAF + MID + TOP.replace("leaf u", "mid u"),
                   ["rt", "u.mf", "u.v.la", "u.v.lb"]),
    "ports by position": (LEAF + TOP.replace("(.clk(clk), .d(a), .q(w))", "(clk, a, w)"),
                          ["rt", "u.la", "u.lb"]),
}


def insert(tmp_path, netlist, n_chains=1):
    """Runs chain_scan() and returns the chains of the metadata and the scan netlist."""
    (tmp_path / "tiny.lib").write_text(LIBERTY)
    (tmp_path / "dut.v").write_text(netlist)
    scan = tmp_path / "dut.scan.v"
    chain_scan(str(tmp_path / "dut.v"), "clk", str(scan),
               liberty_path=str(tmp_path / "tiny.lib"), n_chains=n_chains)
    text = scan.read_text()
    metadata = json.loads(re.match(r"/\* POLARIS-Scan METADATA: '(.*)' END", text).group(1))
    return metadata.get("chains", [metadata]), text


def instances(text):
    """Pins of the cells of a netlist written by Yosys: {cell: {pin: net}}.
    The cell of a flattened sub-module has an escaped name, `\\u.la `."""
    found = {}
    for name, body in re.findall(r"^  \w+ (\S+) +\(\n(.*?)\n  \);", text, re.MULTILINE | re.DOTALL):
        pins = re.findall(r"^\s*\.(\w+)\((.*?)\),?$", body, re.MULTILINE)
        found[name.lstrip("\\")] = {pin: net.strip() for pin, net in pins}
    return found


def follow(text, chain):
    """Follows a chain in the netlist, from the scan input to the scan output."""
    cells = instances(text)
    net = chain["sin"]
    for ff in chain["order"]:
        pins = cells[ff["name"]]
        mux = next(p for p in cells.values() if p.get("Z") == pins["D"])
        assert mux.get("B") == net, f'{ff["name"]}: the multiplexer is not on the scan path'
        net = pins["Q"]
    assert re.search(rf"^\s*assign {re.escape(chain['sout'])} = {re.escape(net)} ?;", text, re.MULTILINE)


def flatten_warnings(caplog):
    return [r.getMessage() for r in caplog.records
            if r.levelno == logging.WARNING and "flattened" in r.getMessage()]


@pytest.mark.parametrize("n_chains", [1, 2])
@pytest.mark.parametrize("marked", [True, False], ids=["top marked", "top not marked"])
@pytest.mark.parametrize("design", DESIGNS)
def test_flip_flops_of_sub_modules_are_chained(tmp_path, caplog, design, marked, n_chains):
    netlist, flip_flops = DESIGNS[design]
    if not marked:
        netlist = netlist.replace("(* top = 1 *)\n", "")
    assert ("(* top = 1 *)" in netlist) == marked

    with caplog.at_level(logging.WARNING):
        chains, text = insert(tmp_path, netlist, n_chains)

    assert len(chains) == n_chains
    assert sorted(ff["name"] for chain in chains for ff in chain["order"]) == flip_flops
    for chain in chains:
        follow(text, chain)
    assert re.findall(r"^module (\w+)", text, re.MULTILINE) == ["dut"]
    assert len(flatten_warnings(caplog)) == 1


def structure(text):
    """Ports, cells and connections of a scan netlist, without the attributes."""
    return (re.findall(r"^module .*$", text, re.MULTILINE),
            sorted(re.findall(r"^  (\w+) (\S+) +\(\n(.*?)\n  \);", text, re.MULTILINE | re.DOTALL)),
            sorted(re.findall(r"^  assign .*$", text, re.MULTILINE)))


@pytest.mark.parametrize("design", DESIGNS)
def test_mark_on_the_top_module_makes_no_difference(tmp_path, design):
    netlist, _ = DESIGNS[design]
    (tmp_path / "marked").mkdir()
    (tmp_path / "plain").mkdir()
    _, marked = insert(tmp_path / "marked", netlist)
    _, plain = insert(tmp_path / "plain", netlist.replace("(* top = 1 *)\n", ""))

    assert len(structure(marked)[1]) == 2 * len(DESIGNS[design][1]) + 1
    assert structure(marked) == structure(plain)


def test_design_without_sub_modules_gets_no_warning(tmp_path, caplog):
    netlist = TOP.replace("leaf u (.clk(clk), .d(a), .q(w));", "DFF la (.D(a), .CK(clk), .Q(w));")
    assert "leaf" not in netlist

    with caplog.at_level(logging.WARNING):
        chains, text = insert(tmp_path, netlist)

    assert sorted(ff["name"] for ff in chains[0]["order"]) == ["la", "rt"]
    assert not flatten_warnings(caplog)
