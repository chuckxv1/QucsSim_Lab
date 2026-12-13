from motor_qt import compilar_netlist_multi

def _write(tmp_path):
    p = tmp_path / "t.cir"
    p.write_text("* hi\nV1 in 0 DC 5\nR1 in out 1000\nC1 out 0 10u\n.tran 1m 10m\n.end\n")
    return str(p)

def test_component_substitution(tmp_path):
    code = compilar_netlist_multi(_write(tmp_path), [{"modo": "COMPONENTE", "elem": "R1", "val": 2000}])
    assert ".param p_0 = 2000" in code
    assert "R1 in out {p_0}" in code
    assert ".control" not in code

def test_ac_frequency_substitution(tmp_path):
    p = tmp_path / "a.cir"
    p.write_text("V1 in 0 SIN(0 5 50)\nR1 in out 1000\n.end\n")
    code = compilar_netlist_multi(str(p), [{"modo": "AC", "elem": "V1", "val": 440}])
    assert "{p_0}" in code
