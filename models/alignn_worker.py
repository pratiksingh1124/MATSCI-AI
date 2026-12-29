"""Isolated ALIGNN worker for the structure-based bandgap predictor."""
from __future__ import annotations

import json
import os
import sys

import requests
from alignn.deprecated import pretrained
from jarvis.core.atoms import pmg_to_atoms
from pymatgen.core import Structure


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Expected one Materials Project material ID")
    material_id = sys.argv[1]
    api_key = os.environ.get("MP_API_KEY")
    if not api_key:
        raise RuntimeError("Materials Project API key is not configured.")
    response = requests.get(
        "https://api.materialsproject.org/materials/summary/",
        params={"material_ids": material_id, "_fields": "material_id,structure"},
        headers={"X-API-KEY": api_key},
        timeout=60,
    )
    response.raise_for_status()
    records = response.json().get("data", [])
    if len(records) != 1:
        raise RuntimeError("Materials Project did not return exactly one structure for the selected ID.")
    record = records[0]
    structure = Structure.from_dict(record["structure"])
    # ALIGNN's Windows loader currently leaves a temporary checkpoint open while
    # deleting it. Keep the temp file; the OS cleans it up later.
    original_remove = os.remove
    os.remove = lambda _path: None
    try:
        atoms = pmg_to_atoms(structure)
        prediction = pretrained.get_prediction(
            model_name="jv_optb88vdw_bandgap_alignn",
            atoms=atoms,
            cutoff=8,
            max_neighbors=12,
        )
    finally:
        os.remove = original_remove
    value = float(prediction[0])
    if not 0 <= value <= 20:
        raise RuntimeError("Model returned a value outside the supported numeric range.")
    print(json.dumps({
        "requested_material_id": material_id,
        "material_id": record["material_id"],
        "formula": structure.composition.reduced_formula,
        "num_sites": len(structure),
        "prediction_eV": value,
        "model": "jv_optb88vdw_bandgap_alignn",
        "fidelity": "OptB88vdW (JARVIS-DFT target)",
    }))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
        raise SystemExit(1)
