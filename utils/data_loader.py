from __future__ import annotations

import os
import re
from typing import Any

import pandas as pd
import streamlit as st

from utils.formula_processor import parse_formula

_CONTEXT = {
    "Ge2Sb2Te5": ("Germanium-antimony-tellurium alloy used as a representative phase-change material.", "Phase-change memory, optical data storage, photonics"),
    "Si": ("Elemental group-IV semiconductor with a diamond-cubic structure. Its fundamental gap is indirect near room temperature.", "Photovoltaics, logic, power electronics, sensors"),
    "Ge": ("Elemental group-IV semiconductor with a diamond-cubic structure. Its fundamental gap is indirect near room temperature.", "Infrared optoelectronics, high-speed electronics, semiconductor research"),
    "GaAs": ("III-V compound semiconductor with a zinc-blende structure and a direct room-temperature gap.", "Infrared optoelectronics, high-frequency electronics, photovoltaics"),
    "GaN": ("III-V nitride semiconductor; the listed reference value is for the wurtzite phase.", "Display · LEDs; Energy · power electronics"),
    "TiO2": ("Titanium dioxide; polymorph and processing strongly influence its properties.", "Photocatalysis, coatings, photovoltaics, sensors"),
    "LiFePO4": ("Lithium iron phosphate is an olivine-structure electrode material studied for rechargeable batteries.", "Energy · lithium-ion batteries"),
    "ZnO": ("Zinc oxide is a wide-bandgap semiconductor used in research on optoelectronics and transparent electronics.", "Display · optoelectronics, sensors"),
    "H2O": ("Molecular compound; this formula alone does not specify phase or conditions.", "Heat transfer, electrochemistry, process chemistry"),
}

# Curated experimental/reference band gaps at 300 K from the Ioffe NSM Archive.
# These are kept distinct from Materials Project computed database values.
_REFERENCE_GAPS = {
    "Si": {"name": "Silicon", "value": 1.12, "character": "Indirect", "phase": "diamond cubic", "temperature": "300 K", "source": "Ioffe NSM Archive", "url": "https://www.ioffe.ru/SVA/NSM/Semicond/Si/bandstr.html"},
    "Ge": {"name": "Germanium", "value": 0.661, "character": "Indirect", "phase": "diamond cubic", "temperature": "300 K", "source": "Ioffe NSM Archive", "url": "https://www.ioffe.ru/SVA/NSM/Semicond/Ge/bandstr.html"},
    "GaAs": {"name": "Gallium arsenide", "value": 1.424, "character": "Direct", "phase": "zinc blende", "temperature": "300 K", "source": "Ioffe NSM Archive", "url": "https://www.ioffe.ru/SVA/NSM/Semicond/GaAs/bandstr.html"},
    "GaN": {"name": "Gallium nitride", "value": 3.39, "character": "Direct", "phase": "wurtzite", "temperature": "300 K", "source": "Ioffe NSM Archive", "url": "https://www.ioffe.ru/SVA/NSM/Semicond/GaN/bandstr.html"},
}

# Elemental facts are intentionally not assigned to compounds or MP structures.
_REFERENCE_ELEMENT_FACTS = {
    "Si": [
        {"Property": "Reference density (elemental Si)", "Value": 2.329, "Unit": "g/cm³", "Evidence": "Particle Data Group · elemental silicon", "url": "https://pdg.lbl.gov/2026/AtomicNuclearProperties/HTML/silicon_Si.html"},
        {"Property": "Reference melting point (elemental Si)", "Value": 1414, "Unit": "°C", "Evidence": "pymatgen periodic-table dataset · 1687 K converted to 1414 °C (rounded; conditions not specified in dataset)", "url": "https://github.com/materialsproject/pymatgen/blob/master/src/pymatgen/core/periodic_table.json.gz"},
    ],
}

SUMMARY_FIELDS = [
    "material_id", "formula_pretty", "band_gap", "density",
    "formation_energy_per_atom", "energy_above_hull", "is_stable", "symmetry", "structure",
]


def _secret_key() -> str | None:
    try:
        value = st.secrets.get("MP_API_KEY")
    except Exception:
        value = None
    return value or os.getenv("MP_API_KEY")


def _normalize_formula(formula: str) -> str:
    parse_formula(formula)
    return formula.strip().replace(" ", "")


def supported_materials() -> list[dict[str, str]]:
    """Return the curated context formulas for the Analyzer preset selector."""
    records = []
    for formula, (summary, applications) in _CONTEXT.items():
        reference = _REFERENCE_GAPS.get(formula, {})
        records.append({
            "formula": formula,
            "name": reference.get("name", formula),
            "summary": summary,
            "applications": applications,
        })
    return sorted(records, key=lambda item: item["name"].lower())


def reference_bandgap(formula: str) -> dict[str, Any] | None:
    """Return a sourced room-temperature reference gap for exact supported formulae."""
    try:
        normalized = _normalize_formula(formula)
    except (TypeError, ValueError):
        return None
    reference = _REFERENCE_GAPS.get(normalized)
    return dict(reference) if reference else None


def _reference_properties(formula: str) -> list[dict[str, Any]]:
    try:
        normalized = _normalize_formula(formula)
    except (TypeError, ValueError):
        return []
    properties = []
    reference = _REFERENCE_GAPS.get(normalized)
    if reference:
        evidence = f"{reference['source']} · reference, {reference['temperature']}"
        properties.extend([
            {"Property": "Reference band gap @ 300 K", "Value": reference["value"], "Unit": "eV", "Evidence": evidence},
            {"Property": "Reference bandgap character", "Value": reference["character"], "Unit": "—", "Evidence": evidence},
            {"Property": "Reference phase", "Value": reference["phase"], "Unit": "—", "Evidence": evidence},
        ])
    properties.extend({key: value for key, value in fact.items() if key != "url"} for fact in _REFERENCE_ELEMENT_FACTS.get(normalized, []))
    return properties


def reference_property_sources(formula: str) -> list[dict[str, str]]:
    """Return source links for exact-formula curated reference properties."""
    try:
        normalized = _normalize_formula(formula)
    except (TypeError, ValueError):
        return []
    sources = []
    gap = _REFERENCE_GAPS.get(normalized)
    if gap:
        sources.append({"label": f"{gap['source']} — {gap['name']} band structure", "url": gap["url"]})
    sources.extend({"label": fact["Evidence"], "url": fact["url"]} for fact in _REFERENCE_ELEMENT_FACTS.get(normalized, []))
    return sources


def _get(doc: Any, name: str, default: Any = None) -> Any:
    if isinstance(doc, dict):
        return doc.get(name, default)
    return getattr(doc, name, default)


def _structure_label(structure: Any) -> str | None:
    if structure is None:
        return None
    sg = _get(structure, " symmetry", None)  # tolerate no structure and avoid serializing it
    if sg is None:
        sg = _get(structure, "spacegroup", None)
    if sg is None:
        sg = _get(structure, "symmetry", None)
    crystal = _get(sg, "crystal_system", None) if sg is not None else None
    symbol = _get(sg, "symbol", None) if sg is not None else None
    number = _get(sg, "number", None) if sg is not None else None
    parts = [str(x) for x in (crystal, symbol, f"No. {number}" if number is not None else None) if x]
    return " · ".join(parts) if parts else None


def _normalize_doc(doc: Any, query: str) -> dict[str, Any]:
    mid = _get(doc, "material_id")
    if mid is None:
        return {"material_id": None, "formula": _get(doc, "formula_pretty", query), "properties": {}, "status": "unavailable", "reason": "Record is missing its Materials Project ID.", "source": "Materials Project", "source_url": None}
    mid = str(mid)
    props = {name: _get(doc, name) for name in ("band_gap", "density", "formation_energy_per_atom", "energy_above_hull", "is_stable")}
    props["structure"] = _structure_label(_get(doc, "symmetry")) or _structure_label(_get(doc, "structure"))
    return {
        "material_id": mid,
        "formula": _get(doc, "formula_pretty", query),
        "properties": props,
        "status": "ok",
        "reason": None,
        "source": "Materials Project",
        "source_url": f"https://materialsproject.org/materials/{mid}",
    }


@st.cache_data(ttl=3600, show_spinner=False)
def _mp_lookup(query: str, api_key: str, query_type: str = "formula") -> dict[str, Any]:
    """Query Materials Project and return normalized candidate records, never raw exceptions."""
    if not api_key:
        return {"status": "unavailable", "reason": "Materials Project API key is not configured.", "records": []}
    try:
        from mp_api.client import MPRester
        with MPRester(api_key) as mpr:
            if query_type == "material_id":
                docs = mpr.materials.summary.search(material_ids=[query], fields=SUMMARY_FIELDS, chunk_size=1, num_chunks=1)
            else:
                docs = mpr.materials.summary.search(formula=query, fields=SUMMARY_FIELDS, chunk_size=100, num_chunks=1)
        records = [_normalize_doc(doc, query) for doc in (docs or [])]
        return {"status": "ok" if records else "no_match", "reason": None if records else "No matching Materials Project records were found.", "records": records}
    except Exception:
        return {"status": "error", "reason": "Materials Project lookup failed.", "records": []}


def material_query(query: str, query_type: str = "formula") -> dict[str, Any]:
    """Search by formula (candidate list) or exact Materials Project material ID."""
    if query_type not in {"formula", "material_id"}:
        return {"status": "error", "reason": "query_type must be 'formula' or 'material_id'.", "records": []}
    normalized = _normalize_formula(query) if query_type == "formula" else query.strip()
    if query_type == "material_id" and not re.fullmatch(r"mp-\d+", normalized):
        return {"status": "error", "reason": "Enter a Materials Project ID such as mp-149.", "records": []}
    if not normalized:
        return {"status": "error", "reason": "A non-empty query is required.", "records": []}
    key = _secret_key()
    if not key:
        return {"status": "unavailable", "reason": "Materials Project API key is not configured.", "records": []}
    result = _mp_lookup(normalized, key, query_type)
    # Defensive exact-ID filtering in case a client version returns extra docs.
    if query_type == "material_id" and result.get("records"):
        matches = [r for r in result["records"] if r["material_id"] == normalized]
        result = {"status": "ok" if matches else "no_match", "reason": None if matches else "No matching Materials Project record was found.", "records": matches}
    return result


def material_record(formula: str, material_id: str | None = None) -> dict[str, Any]:
    normalized = _normalize_formula(formula)
    fractions = parse_formula(normalized)
    summary, apps = _CONTEXT.get(normalized, (f"No curated profile is available for {normalized}. Formula composition is shown, but no application or reference property is asserted.", "Unsupported by the curated context catalog."))
    result = material_query(material_id or normalized, "material_id" if material_id else "formula")
    candidates = result["records"]
    selected = candidates[0] if candidates else None
    result_formula = str(selected.get("formula") or normalized) if selected else normalized
    try:
        result_fractions = parse_formula(result_formula)
    except Exception:
        result_fractions = fractions
    if result_formula != normalized:
        summary, apps = _CONTEXT.get(result_formula, (f"No curated profile is available for {result_formula}. Formula composition is shown, but no application or reference property is asserted.", "Unsupported by the curated context catalog."))
    properties = []
    if selected:
        props = selected["properties"]
        for name, key, unit in [
            ("Materials Project band gap", "band_gap", "eV"), ("Materials Project density", "density", "g/cm³"),
            ("Formation energy / atom", "formation_energy_per_atom", "eV atom⁻¹"),
            ("Energy above hull", "energy_above_hull", "eV atom⁻¹"),
            ("Stable", "is_stable", "—"), ("Crystal structure", "structure", "—"),
        ]:
            value = props.get(key)
            properties.append({"Property": name, "Value": value if value is not None else "Not available", "Unit": unit, "Evidence": "Materials Project · computed"})
        properties.append({"Property": "Materials Project ID", "Value": selected["material_id"], "Unit": "—", "Evidence": "Materials Project"})
    else:
        properties.append({"Property": "External properties", "Value": result["reason"], "Unit": "—", "Evidence": "Materials Project"})
    properties = _reference_properties(result_formula) + properties
    return {
        "formula": result_formula, "fractions": result_fractions, "summary": summary, "applications": apps,
        "properties": properties, "source_url": selected.get("source_url") if selected else None,
        "source": selected.get("source") if selected else "Materials Project",
        "status": result["status"], "reason": result["reason"], "candidates": candidates,
    }


def material_record_by_id(material_id: str) -> dict[str, Any]:
    """Load one MP record by ID and adapt it to the shared comparison record shape."""
    result = material_query(material_id, "material_id")
    if not result.get("records"):
        return {"formula": material_id, "material_id": material_id, "fractions": {}, "summary": "", "applications": "", "properties": [{"Property": "External properties", "Value": result.get("reason") or "Not available", "Unit": "—", "Evidence": "Materials Project"}], "source_url": None, "status": result.get("status"), "reason": result.get("reason"), "candidates": []}
    doc = result["records"][0]
    formula = str(doc.get("formula") or material_id)
    try:
        fractions = parse_formula(formula)
    except Exception:
        fractions = {}
    labels = [
        ("Materials Project band gap", "band_gap", "eV"), ("Materials Project density", "density", "g/cm³"),
        ("Formation energy / atom", "formation_energy_per_atom", "eV atom⁻¹"),
        ("Energy above hull", "energy_above_hull", "eV atom⁻¹"),
        ("Stable", "is_stable", "—"), ("Crystal structure", "structure", "—"),
    ]
    properties = []
    for label, key, unit in labels:
        value = doc.get("properties", {}).get(key)
        if isinstance(value, bool):
            value = "Yes" if value else "No"
        properties.append({"Property": label, "Value": value if value is not None else "Not available", "Unit": unit, "Evidence": "Materials Project · computed"})
    properties.append({"Property": "Materials Project ID", "Value": doc.get("material_id") or "Not available", "Unit": "—", "Evidence": "Materials Project"})
    properties = _reference_properties(formula) + properties
    return {"formula": formula, "material_id": doc.get("material_id"), "fractions": fractions, "summary": "Materials Project record selected by ID.", "applications": "", "properties": properties, "source_url": doc.get("source_url"), "status": result.get("status"), "reason": result.get("reason"), "candidates": result["records"]}


def compare_records(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for rec in records:
        values = {item["Property"]: f"{item['Value']} {item['Unit']} · {item['Evidence']}".strip() for item in rec.get("properties", [])}
        rows.append({"Material": rec.get("formula", "Not available"), "Elements": ", ".join(rec.get("fractions", {})), **values, "Context": rec.get("applications", ""), "Source record": rec.get("source_url") or "Not available"})
    return pd.DataFrame(rows).fillna("Not available")
