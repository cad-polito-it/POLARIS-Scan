# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

from pathlib import Path
import re
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from chain import chain_scan
from verifier import (
    find_missing_cell_models,
    generate_sim_models,
    run_verification,
)


MINI_LIB = """\
library(mini_test_lib) {
  cell(INV_X1) {
    area : 1.0;
    pin(A) { direction : input; }
    pin(ZN) { direction : output; function : "!A"; }
  }
  cell(MUX2_X1) {
    area : 2.0;
    pin(A) { direction : input; }
    pin(B) { direction : input; }
    pin(S) { direction : input; }
    pin(Z) { direction : output; function : "(!S & A) | (S & B)"; }
  }
  cell(DFF_X1) {
    area : 4.0;
    ff(IQ, IQN) {
      clocked_on : "CK";
      next_state : "D";
    }
    pin(CK) { direction : input; clock : true; }
    pin(D) { direction : input; }
    pin(Q) { direction : output; function : "IQ"; }
  }
  cell(DLH_X1) {
    area : 3.0;
    latch(IQ, IQN) {
      enable : "G";
      data_in : "D";
    }
    pin(G) { direction : input; }
    pin(D) { direction : input; }
    pin(Q) { direction : output; function : "IQ"; }
  }
  cell(CLKGATE_X1) {
    area : 2.5;
    clock_gating_integrated_cell : "latch_posedge";
    pin(CK) { direction : input; clock_gate_clock_pin : true; }
    pin(E) { direction : input; clock_gate_enable_pin : true; }
    pin(GCK) { direction : output; clock_gate_out_pin : true; }
  }
}
"""


@pytest.fixture
def mini_liberty(tmp_path: Path) -> Path:
    """Writes a self-contained Liberty file under an arbitrary directory path."""
    lib_path = tmp_path / "arbitrary_location" / "custom_cells.lib"
    lib_path.parent.mkdir(parents=True, exist_ok=True)
    lib_path.write_text(MINI_LIB, encoding="utf-8")
    return lib_path


def test_flipflop_chain_passes_from_arbitrary_liberty_path(
    tmp_path: Path, mini_liberty: Path
):
    """Runtime simulation models work for flip-flops using any Liberty path."""
    synth_v = tmp_path / "ff_design.synth.v"
    synth_v.write_text(
        """\
module ff_design(input clk, input d, output q);
  wire n1, n2;
  DFF_X1 u_ff0 (.CK(clk), .D(d), .Q(n1));
  INV_X1 u_inv (.A(n1), .ZN(n2));
  DFF_X1 u_ff1 (.CK(clk), .D(n2), .Q(q));
endmodule
""",
        encoding="utf-8",
    )

    scan_v = tmp_path / "ff_design.scan.v"
    work_dir = tmp_path / "work_ff"

    chain_scan(
        verilog_input=str(synth_v),
        clk_name="clk",
        chain_output=str(scan_v),
        liberty_path=str(mini_liberty),
    )
    res = run_verification(
        scan_verilog=str(scan_v),
        liberty_file=str(mini_liberty),
        work_dir=str(work_dir),
        clk_name="clk",
    )

    assert res.passed, f"Expected verification to pass: {res.error_message}\n{res.output_log}"
    assert res.total_ffs == 2
    assert (work_dir / "verilator_obj" / "cells_sim.v").is_file()


def test_latch_model_behaves_correctly_in_simulation(
    tmp_path: Path, mini_liberty: Path
):
    """Generated latch model has no posedge-None bug and simulates transparency and hold."""
    cells_sim = generate_sim_models(str(mini_liberty), tmp_path / "cells_sim.v")
    sim_text = cells_sim.read_text(encoding="utf-8")

    assert "module DLH_X1" in sim_text
    assert "posedge None" not in sim_text

    # Verify latch transparency (G=1) and hold (G=0) directly in Verilator.
    obj_dir = tmp_path / "latch_obj"
    obj_dir.mkdir(parents=True, exist_ok=True)
    cpp_path = obj_dir / "tb_latch.cpp"
    cpp_path.write_text(
        """\
#include <iostream>
#include "VDLH_X1.h"
#include "verilated.h"

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    VDLH_X1* dut = new VDLH_X1;

    // Transparent when G = 1: Q follows D = 1
    dut->G = 1; dut->D = 1; dut->eval();
    if (dut->Q != 1) { std::cerr << "FAIL: expected Q=1 when G=1,D=1\\n"; return 1; }

    // Hold when G = 0: Q stays 1 even when D drops to 0
    dut->G = 0; dut->D = 0; dut->eval();
    if (dut->Q != 1) { std::cerr << "FAIL: expected Q=1 (held) when G=0,D=0\\n"; return 1; }

    // Transparent again when G = 1: Q updates to D = 0
    dut->G = 1; dut->D = 0; dut->eval();
    if (dut->Q != 0) { std::cerr << "FAIL: expected Q=0 when G=1,D=0\\n"; return 1; }

    // Hold when G = 0: Q stays 0 even when D rises to 1
    dut->G = 0; dut->D = 1; dut->eval();
    if (dut->Q != 0) { std::cerr << "FAIL: expected Q=0 (held) when G=0,D=1\\n"; return 1; }

    delete dut;
    return 0;
}
""",
        encoding="utf-8",
    )

    p_ver = subprocess.run(
        [
            "verilator",
            "-Wno-fatal",
            "-Wno-lint",
            "--cc",
            str(cells_sim),
            "--top-module",
            "DLH_X1",
            "--exe",
            str(cpp_path),
            "--Mdir",
            str(obj_dir),
        ],
        capture_output=True,
        text=True,
    )
    assert p_ver.returncode == 0, f"Verilator failed on latch model:\n{p_ver.stderr}"

    p_make = subprocess.run(
        ["make", "-C", str(obj_dir), "-f", "VDLH_X1.mk", "VDLH_X1"],
        capture_output=True,
        text=True,
    )
    assert p_make.returncode == 0, f"Make failed on latch model:\n{p_make.stderr}"

    p_run = subprocess.run([str(obj_dir / "VDLH_X1")], capture_output=True, text=True)
    assert p_run.returncode == 0, f"Latch simulation failed:\n{p_run.stdout}\n{p_run.stderr}"

    # Also verify a scanned netlist containing an unscanned latch passes verification.
    synth_v = tmp_path / "ff_and_latch.synth.v"
    synth_v.write_text(
        """\
module ff_and_latch(input clk, input en, input d, output q_ff, output q_lat);
  DFF_X1 u_ff (.CK(clk), .D(d), .Q(q_ff));
  DLH_X1 u_lat (.G(en), .D(q_ff), .Q(q_lat));
endmodule
""",
        encoding="utf-8",
    )
    scan_v = tmp_path / "ff_and_latch.scan.v"
    work_dir = tmp_path / "work_latch"

    chain_scan(
        verilog_input=str(synth_v),
        clk_name="clk",
        chain_output=str(scan_v),
        liberty_path=str(mini_liberty),
    )
    res = run_verification(
        scan_verilog=str(scan_v),
        liberty_file=str(mini_liberty),
        work_dir=str(work_dir),
        clk_name="clk",
    )
    assert res.passed, f"Netlist with latch failed verification:\n{res.output_log}"


def test_broken_chain_fails_verification(tmp_path: Path, mini_liberty: Path):
    """A scan chain intentionally cut must fail Verilator verification."""
    synth_v = tmp_path / "broken.synth.v"
    synth_v.write_text(
        """\
module broken_design(input clk, input d, output q);
  wire n1;
  DFF_X1 u_ff0 (.CK(clk), .D(d), .Q(n1));
  DFF_X1 u_ff1 (.CK(clk), .D(n1), .Q(q));
endmodule
""",
        encoding="utf-8",
    )

    scan_v = tmp_path / "broken.scan.v"
    chain_scan(
        verilog_input=str(synth_v),
        clk_name="clk",
        chain_output=str(scan_v),
        liberty_path=str(mini_liberty),
    )

    # Break the chain by forcing sout to constant 0 (independent of FF ordering).
    original = scan_v.read_text(encoding="utf-8")
    broken, n_subs = re.subn(
        r"assign\s+sout\s*=\s*[^;]+;", "assign sout = 1'b0;", original
    )
    assert n_subs == 1, "Failed to inject chain break into scan netlist"
    scan_v.write_text(broken, encoding="utf-8")

    res = run_verification(
        scan_verilog=str(scan_v),
        liberty_file=str(mini_liberty),
        work_dir=str(tmp_path / "work_broken"),
        clk_name="clk",
    )
    assert not res.passed


def test_missing_cell_model_stops_and_names_cell(tmp_path: Path, mini_liberty: Path):
    """Instantiating a cell skipped by Yosys (e.g. clock gate) raises an error naming it."""
    synth_v = tmp_path / "cg.synth.v"
    synth_v.write_text(
        """\
module cg_design(input clk, input en, input d, output q);
  wire gclk;
  CLKGATE_X1 u_cg (.CK(clk), .E(en), .GCK(gclk));
  DFF_X1 u_ff (.CK(gclk), .D(d), .Q(q));
endmodule
""",
        encoding="utf-8",
    )

    scan_v = tmp_path / "cg.scan.v"
    chain_scan(
        verilog_input=str(synth_v),
        clk_name="clk",
        chain_output=str(scan_v),
        liberty_path=str(mini_liberty),
    )

    cells_sim = generate_sim_models(str(mini_liberty), tmp_path / "cg_cells_sim.v")
    assert find_missing_cell_models(str(scan_v), cells_sim) == ["CLKGATE_X1"]

    with pytest.raises(RuntimeError, match="CLKGATE_X1"):
        run_verification(
            scan_verilog=str(scan_v),
            liberty_file=str(mini_liberty),
            work_dir=str(tmp_path / "work_cg"),
            clk_name="clk",
        )


def test_missing_liberty_file_raises_file_not_found(tmp_path: Path):
    """Passing a non-existent Liberty file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        generate_sim_models(
            str(tmp_path / "nonexistent.lib"),
            tmp_path / "cells_sim.v",
        )
