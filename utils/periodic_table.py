"""Periodic-table facts and formula-mass calculations backed by pymatgen.

Element masses, names, groups, periods, and configurations are supplied by the
pymatgen periodic table. Display positions follow the conventional 18-column
table with detached lanthanide and actinide rows.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from pymatgen.core import Element

from utils.formula_processor import FormulaError, parse_formula_details

_DATA_SOURCE = "pymatgen.core.periodic_table.Element (runtime installed dataset)"

# (display column, display row); rows 1-7 are the main table and 8-9 the f-block.
_FBLOCK: dict[str, tuple[int, int]] = {}
for _i, _symbol in enumerate("Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu".split()):
    _FBLOCK[_symbol] = (4 + _i, 8)
for _i, _symbol in enumerate("Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr".split()):
    _FBLOCK[_symbol] = (4 + _i, 9)

_CATEGORY_COLORS = {
    "alkali metal": "#d66a55", "alkaline earth metal": "#e3944a",
    "transition metal": "#d6ae4c", "post-transition metal": "#4b9a83",
    "metalloid": "#5a9eaa", "reactive nonmetal": "#648cc5",
    "noble gas": "#927ac1", "lanthanoid": "#bd7caa",
    "actinoid": "#a76b86", "unknown": "#78858b",
}


def _category(element: Element) -> str:
    if element.symbol in _FBLOCK:
        return "lanthanoid" if element.row == 6 else "actinoid"
    if element.is_noble_gas:
        return "noble gas"
    if element.is_alkali:
        return "alkali metal"
    if element.is_alkaline:
        return "alkaline earth metal"
    if element.is_transition_metal:
        return "transition metal"
    if element.is_metalloid:
        return "metalloid"
    if not element.is_metal:
        return "reactive nonmetal"
    if element.group in (13, 14, 15, 16):
        return "post-transition metal"
    return "unknown"


def _room_state(element: Element) -> str | None:
    """Return a phase when the bundled pymatgen dataset has melting-point data.

    All known elements are solid at room temperature except the two familiar
    liquids and gases; classify by their elemental identity, not by missing data.
    For elements with no reliable phase information, return None.
    """
    symbol = element.symbol
    if symbol in {"Hg", "Br"}:
        return "Liquid"
    if symbol in {"H", "He", "N", "O", "F", "Ne", "Cl", "Ar", "Kr", "Xe", "Rn"}:
        return "Gas"
    if element.data.get("Melting point") is not None:
        return "Solid"
    return None


@lru_cache(maxsize=1)
def all_elements() -> tuple[dict[str, Any], ...]:
    """Return all 118 element records in atomic-number order."""
    records = []
    for element in Element:
        group = element.group
        row = element.row
        if element.symbol in _FBLOCK:
            column, display_row = _FBLOCK[element.symbol]
        elif element.symbol in {"La", "Ac"}:
            column, display_row = 3, row
        else:
            column, display_row = int(group or 18), row
        category = _category(element)
        mass = float(element.atomic_mass) if element.atomic_mass is not None else None
        try:
            configuration = element.electronic_structure or None
        except (KeyError, TypeError, AttributeError):
            configuration = element.data.get("Electronic structure")
            if isinstance(configuration, dict):
                configuration = configuration.get("0")
        records.append({
            "atomic_number": int(element.Z), "symbol": element.symbol,
            "name": element.long_name, "atomic_mass": mass,
            "group": int(group) if group is not None else None,
            "period": int(row) if row is not None else None,
            "category": category, "category_color": _CATEGORY_COLORS[category],
            "electron_configuration": configuration,
            "state": _room_state(element),
            "column": int(column), "display_row": int(display_row),
            "data_source": _DATA_SOURCE,
        })
    return tuple(records)


def element_record(symbol: str) -> dict[str, Any]:
    """Get one element record by case-sensitive symbol."""
    for record in all_elements():
        if record["symbol"] == symbol:
            return dict(record)
    raise ValueError(f"Unknown element symbol: {symbol}")


def formula_mass_details(formula: str) -> dict[str, Any]:
    """Calculate formula mass and mass fractions using parser stoichiometry."""
    details = parse_formula_details(formula)
    masses = {symbol: element_record(symbol)["atomic_mass"] for symbol in details["counts"]}
    if any(mass is None for mass in masses.values()):
        missing = [symbol for symbol, mass in masses.items() if mass is None]
        raise ValueError("Atomic mass unavailable for: " + ", ".join(missing))
    contributions = {symbol: details["counts"][symbol] * masses[symbol] for symbol in details["counts"]}
    total_mass = sum(contributions.values())
    mass_fractions = {symbol: value / total_mass for symbol, value in contributions.items()}
    return {
        "formula": details["formula"], "formula_mass": total_mass,
        "unit": "g mol⁻¹", "mass_fractions": mass_fractions,
        "mass_percentages": {symbol: fraction * 100 for symbol, fraction in mass_fractions.items()},
        "data_source": _DATA_SOURCE,
    }
