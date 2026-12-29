# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

# The files are checked with the STIL parser of Semi-ATE (GPLv2), a dependency
# of these tests only: pip install pytest lark Semi-ATE-STIL

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stil import PPI_GROUPS_MARK, PPI_SIGNALS_MARK, port_bits, stil_protocol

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

NETLIST = r"""(* top = 1 *)
module dut (clk, d, \en.a , q, z);
  input clk;
  input [2:0] d;
  input \en.a ;
  output [5:4] q;
  output z;
  wire \r[0] ;
  DFF \r[0]_reg (.D(d[0]), .CK(clk), .Q(\r[0] ));
  DFF f1 (.D(d[1]), .CK(clk), .Q(q[4]));
  DFF f2 (.D(d[2]), .CK(clk), .Q(q[5]));
  DFF f3 (.D(\en.a ), .CK(clk), .Q(z));
  DFF f4 (.D(\r[0] ), .CK(clk), .Q());
endmodule
"""


def check(path):
    """Parses the file, syntax and semantics, and returns the parser."""
    pytest.importorskip("lark")
    module = pytest.importorskip("Semi_ATE.STIL.parsers.STILParser")
    parser = module.STILParser(str(path))
    parser.parse_syntax()
    assert parser.tree is not None, parser.err_msg
    parser.parse_semantic()   # errors are only stored in err_msg
    assert parser.is_parsing_done and not parser.err_msg, parser.err_msg
    return parser


def names(text, group):
    """Signals of a group, as written in the file."""
    m = re.search(rf"^  {group} = '(.*?)';", text, re.MULTILINE | re.DOTALL)
    return re.findall(r'"([^"]*)"', m.group(1)) if m else None


def cells(text):
    return [re.findall(r'"([^"]*)"', m) for m in re.findall(r"ScanCells(.*?);", text, re.DOTALL)]


def insert(tmp_path, n_chains, clk_name="clk", netlist=NETLIST):
    pytest.importorskip("pyosys")
    from chain import chain_scan

    (tmp_path / "tiny.lib").write_text(LIBERTY)
    (tmp_path / "dut.v").write_text(netlist)
    scan = tmp_path / "dut.scan.v"
    chain_scan(str(tmp_path / "dut.v"), clk_name, str(scan),
               liberty_path=str(tmp_path / "tiny.lib"), n_chains=n_chains)
    metadata = json.loads(re.match(r"/\* POLARIS-Scan METADATA: '(.*)' END", scan.read_text()).group(1))
    return metadata, tmp_path / "dut.scan.stil"


def test_port_bits():
    assert port_bits("a", 1) == ["a"]
    assert port_bits("q", 2, 4) == ["q[5]", "q[4]"]


@pytest.mark.parametrize("n_chains", [1, 2])
def test_chain_scan_writes_the_protocol(tmp_path, n_chains):
    metadata, path = insert(tmp_path, n_chains)
    text = path.read_text()
    check(path)

    chains = metadata.get("chains", [metadata])
    assert len(chains) == n_chains
    assert cells(text) == [[ff["name"] for ff in c["order"]] for c in chains]
    assert re.findall(r"ScanLength (\d+);", text) == [str(len(c["order"])) for c in chains]

    assert names(text, "_pi") == ["d[2]", "d[1]", "d[0]", "en.a"]
    assert names(text, "_po") == ["q[5]", "q[4]", "z"]
    assert names(text, "_si") == [c["sin"] for c in chains]
    assert names(text, "_so") == [c["sout"] for c in chains]
    assert names(text, "_clk") == ["clk", "tck"]

    # the parser does not count the values inside Procedures
    assignments = re.findall(r"(_\w+)=([#01X]+);", text)
    assert {g for g, _ in assignments} == {"_pi", "_po", "_si", "_so", "_clk"}
    assert all(len(values) == len(names(text, g)) for g, values in assignments)

    signals = re.search(r"^Signals \{(.*?)^\}", text, re.MULTILINE | re.DOTALL).group(1)
    listed = re.findall(r'^  "([^"]*)" ', signals, re.MULTILINE)
    grouped = [n for g in ("_pi", "_po", "_si", "_so", "_clk") for n in names(text, g)]
    assert sorted(listed) == sorted(grouped + ["test", "shift"])


def test_clock_that_is_not_a_port_gives_no_protocol(tmp_path):
    netlist = NETLIST.replace("wire \\r[0] ;", "wire \\r[0] ; wire ck; assign ck = clk;")
    (tmp_path / "dut.scan.stil").write_text("from a previous run")
    _, path = insert(tmp_path, 1, clk_name="ck", netlist=netlist)
    assert not path.exists()


def test_design_with_only_the_clock_and_a_bidirectional_port(tmp_path):
    ports = [("clk", "In"), ("pad", "InOut"), ("sin", "In"), ("shift", "In"),
             ("tck", "In"), ("test", "In"), ("sout", "Out")]
    chains = [{"sin": "sin", "sout": "sout", "order": [{"name": "ff"}]}]
    text = stil_protocol(ports, chains, "clk", "tck", "test", "shift")
    path = tmp_path / "t.stil"
    path.write_text(text)
    check(path)
    assert names(text, "_pi") is None and names(text, "_po") is None
    assert names(text, "_io") == ["pad"]


def test_atpg_can_add_ppi_ppo_and_patterns(tmp_path):
    _, path = insert(tmp_path, 2)
    text = path.read_text()
    ffs = [ff for chain in cells(text) for ff in chain]
    group = " + ".join(f'"{ff}"' for ff in ffs)
    text = text.replace(PPI_SIGNALS_MARK, "\n".join(f'"{ff}" Pseudo;' for ff in ffs))
    text = text.replace(PPI_GROUPS_MARK, f"_ppi = '{group}'; _ppo = '{group}';")
    text += """
PatternBurst burst { PatList { pat; } }
PatternExec { PatternBurst burst; }
Pattern pat {
  W _default_WFT_;
  Call load_unload { "sin0"=010; "sin1"=11; }
  Call capture { _pi=0101; _po=HLX; }
  Call load_unload { "sout0"=HLH; "sout1"=LL; }
}
"""
    path.write_text(text)
    parser = check(path)
    assert {"_ppi", "_ppo"} <= set(parser.all_signal_groups)
