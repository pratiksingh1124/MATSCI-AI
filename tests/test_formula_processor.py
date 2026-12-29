import pytest

from utils.formula_processor import FormulaError, parse_formula, parse_formula_details


@pytest.mark.parametrize("formula,expected", [
    ("Si", {"Si": 1.0}),
    ("GaAs", {"As": 0.5, "Ga": 0.5}),
    ("TiO2", {"O": 2 / 3, "Ti": 1 / 3}),
    ("Ge2Sb2Te5", {"Ge": 2 / 9, "Sb": 2 / 9, "Te": 5 / 9}),
    ("Ca(OH)2", {"Ca": 0.2, "H": 0.4, "O": 0.4}),
])
def test_parse_formula(formula, expected):
    assert parse_formula(formula) == pytest.approx(expected)


def test_formula_details_report_atom_count_and_fractions():
    details = parse_formula_details("LiFePO4")
    assert details["total_atoms"] == 7
    assert details["counts"] == {"Fe": 1, "Li": 1, "O": 4, "P": 1}
    assert sum(details["fractions"].values()) == pytest.approx(1)


@pytest.mark.parametrize("formula", ["", "Xx", "TiO0", "(Si", "Si)", "2Si", "Si+O", "Na..2O"])
def test_reject_invalid_formula(formula):
    with pytest.raises(FormulaError):
        parse_formula(formula)
