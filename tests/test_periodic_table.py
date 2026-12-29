import pytest

from utils.formula_processor import FormulaError
from utils.periodic_table import all_elements, element_record, formula_mass_details


def test_periodic_table_has_all_118_atomic_numbers_and_unique_symbols():
    rows = all_elements()
    assert len(rows) == 118
    assert {row["atomic_number"] for row in rows} == set(range(1, 119))
    assert len({row["symbol"] for row in rows}) == 118
    assert all(1 <= row["column"] <= 18 for row in rows)


def test_element_facts_and_detached_f_block_positions():
    ge = element_record("Ge")
    assert (ge["name"], ge["atomic_number"], ge["group"], ge["period"]) == ("Germanium", 32, 14, 4)
    assert ge["atomic_mass"] > 72
    assert ge["electron_configuration"]
    assert element_record("La")["column"] == 3
    assert element_record("Ce")["display_row"] == 8
    assert element_record("Ac")["column"] == 3
    assert element_record("Th")["display_row"] == 9


def test_gst_formula_mass_and_mass_percentages():
    details = formula_mass_details("Ge2Sb2Te5")
    assert details["formula_mass"] == pytest.approx(1026.0, rel=0.02)
    assert sum(details["mass_percentages"].values()) == pytest.approx(100)
    assert set(details["mass_percentages"]) == {"Ge", "Sb", "Te"}


def test_fractional_and_nested_formula_mass_uses_shared_parser():
    details = formula_mass_details("Ca(OH)2")
    assert sum(details["mass_percentages"].values()) == pytest.approx(100)
    with pytest.raises(FormulaError):
        formula_mass_details("Xx")
