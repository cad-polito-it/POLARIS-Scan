# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

# A pin can be missing from an instance in two ways: left out, or written with
# an empty connection, as in `.Q()`. Both are a pin that is not connected:
# REQ-FF-005 for Q, REQ-FF-007 for D and the clock.

import json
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
    pin (QN) { direction : output; function : "IQN"; }
  }
  cell (MUX2) {
    pin (A) { direction : input; }
    pin (B) { direction : input; }
    pin (S) { direction : input; }
    pin (Z) { direction : output; function : "((S & B) | (A & !S))"; }
  }
}
"""

# The outputs come from QN, so a flip-flop can be without Q.
NETLIST = """(* top = 1 *)
module dut (clk, a, b, c, x, y, z);
  input clk, a, b, c;
  output x, y, z;
  wire q1, q2, q3;
  DFF f1 (.D(a), .CK(clk), .Q(q1), .QN(x));
  DFF f2 (.D(b), .CK(clk), .Q(q2), .QN(y));
  DFF f3 (.D(c), .CK(clk), .Q(q3), .QN(z));
endmodule
"""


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
    """Pins of the cells of a netlist written by Yosys: {cell: {pin: net}}."""
    found = {}
    for name, body in re.findall(r"^  \w+ (\S+) \(\n(.*?)\n  \);", text, re.MULTILINE | re.DOTALL):
        found[name] = dict(re.findall(r"^\s*\.(\w+)\((.+)\),?$", body, re.MULTILINE))
    return found


def follow(text, chain):
    """Follows a chain in the netlist, from the scan input to the scan output."""
    cells = instances(text)
    net = chain["sin"]
    for ff in chain["order"]:
        pins = cells[ff["name"]]
        mux = next(p for p in cells.values() if p.get("Z") == pins["D"])
        assert mux.get("A"), f'{ff["name"]}: the multiplexer has no functional input'
        assert mux.get("B") == net, f'{ff["name"]}: the multiplexer is not on the scan path'
        net = pins.get("Q")
        assert net, f'{ff["name"]}: Q is not connected'
    assert re.search(rf"^\s*assign {re.escape(chain['sout'])} = {re.escape(net)};", text, re.MULTILINE)


# With one flip-flop without Q the others are before and after it in a chain;
# with all of them without Q, the last one of every chain is without Q too.
@pytest.mark.parametrize("n_chains", [1, 2, 3])
@pytest.mark.parametrize("without_q", [["f2"], ["f1", "f2", "f3"]], ids=["one", "all"])
@pytest.mark.parametrize("q_pin", [".Q(), ", ""], ids=["empty", "left out"])
def test_flip_flop_without_q_is_chained(tmp_path, q_pin, without_q, n_chains):
    netlist = NETLIST
    for ff in without_q:
        netlist = netlist.replace(f".Q(q{ff[1]}), ", q_pin)
    assert netlist.count(".Q(q") == 3 - len(without_q)

    chains, text = insert(tmp_path, netlist, n_chains)
    assert len(chains) == n_chains
    assert sorted(ff["name"] for chain in chains for ff in chain["order"]) == ["f1", "f2", "f3"]
    for chain in chains:
        follow(text, chain)


@pytest.mark.parametrize("pins", [".D(), .CK(clk)", ".D(b), .CK()", ".CK(clk)", ".D(b)"],
                         ids=["empty D", "empty clock", "D left out", "clock left out"])
def test_flip_flop_without_d_or_clock_is_an_error(tmp_path, pins):
    netlist = NETLIST.replace(".D(b), .CK(clk)", pins)
    assert pins in netlist
    with pytest.raises(RuntimeError, match="f2: pin D or CK not connected"):
        insert(tmp_path, netlist)
