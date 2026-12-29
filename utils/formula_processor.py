from __future__ import annotations

from collections import defaultdict


class FormulaError(ValueError):
    """Raised when a chemical formula cannot be parsed safely."""


ELEMENTS = set("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split())


def parse_formula_details(formula: str) -> dict:
    """Return normalized composition and stoichiometric counts for a simple formula."""
    if not isinstance(formula, str) or not formula.strip():
        raise FormulaError("Enter a chemical formula, such as Si, GaAs, or TiO2.")
    text = formula.replace(" ", "")
    if len(text) > 120:
        raise FormulaError("Formula is too long.")

    def number(i: int) -> tuple[float, int]:
        start = i
        while i < len(text) and (text[i].isdigit() or text[i] == "."):
            i += 1
        if start == i:
            return 1.0, i
        try:
            value = float(text[start:i])
        except ValueError as exc:
            raise FormulaError("Invalid quantity in formula.") from exc
        if value <= 0 or value > 10000:
            raise FormulaError("Element quantities must be greater than zero and reasonable in size.")
        return value, i

    def parse_group(i: int, nested: bool = False) -> tuple[defaultdict[str, float], int]:
        local: defaultdict[str, float] = defaultdict(float)
        saw_item = False
        while i < len(text):
            char = text[i]
            if char == ")":
                if not nested:
                    raise FormulaError("Unexpected closing parenthesis.")
                return local, i + 1
            if char == "(":
                group, i = parse_group(i + 1, True)
                multiplier, i = number(i)
                for element, amount in group.items():
                    local[element] += amount * multiplier
                saw_item = True
                continue
            if char.isupper():
                end = i + 1
                while end < len(text) and text[end].islower():
                    end += 1
                element = text[i:end]
                if element not in ELEMENTS:
                    raise FormulaError(f"Unknown element symbol: {element}.")
                amount, i = number(end)
                local[element] += amount
                saw_item = True
                continue
            raise FormulaError(f"Unexpected character '{char}' in formula.")
        if nested:
            raise FormulaError("A parenthesized group is not closed.")
        if not saw_item:
            raise FormulaError("Formula does not contain any elements.")
        return local, i

    counts, index = parse_group(0)
    if index != len(text):
        raise FormulaError("Could not parse the complete formula.")
    total = sum(counts.values())
    if not total:
        raise FormulaError("Formula has zero total atom count.")
    normalized = {element: amount / total for element, amount in sorted(counts.items())}
    return {"formula": text, "counts": dict(sorted(counts.items())), "total_atoms": total, "fractions": normalized}


def parse_formula(formula: str) -> dict[str, float]:
    """Parse a formula to normalized atom fractions (legacy-compatible return shape)."""
    return parse_formula_details(formula)["fractions"]
