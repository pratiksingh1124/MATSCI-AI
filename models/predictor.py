from __future__ import annotations

import hashlib
import json
from pathlib import Path

import streamlit as st

from utils.formula_processor import FormulaError, parse_formula

MODEL_PATH = Path(__file__).resolve().parent / "bandgap_model.joblib"
META_PATH = Path(__file__).resolve().parent / "bandgap_model.json"
ELEMENTS = "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()


def composition_features(formula: str) -> list[float]:
    fractions = parse_formula(formula)
    return [fractions.get(element, 0.0) for element in ELEMENTS]


@st.cache_resource(show_spinner=False)
def load_model():
    if not MODEL_PATH.exists() or not META_PATH.exists():
        return None, "No trained model artifact is packaged. See the optional reproducible training workflow in README.md."
    try:
        import joblib
        metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
        if metadata.get("feature_schema") != "elemental-fractions-v1":
            return None, "Model feature schema is incompatible with this app."
        expected_digest = metadata.get("artifact_sha256")
        actual_digest = hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()
        if not expected_digest or expected_digest != actual_digest:
            return None, "Model artifact checksum is missing or does not match its metadata."
        model = joblib.load(MODEL_PATH)
        if getattr(model, "n_features_in_", None) != len(ELEMENTS):
            return None, "Model feature count is incompatible with this app."
        return {"estimator": model, "metadata": metadata}, ""
    except Exception as exc:
        return None, f"Could not load model artifact ({type(exc).__name__})."


def predict_bandgap(model_bundle: dict, formula: str) -> dict:
    features = composition_features(formula)
    estimator = model_bundle["estimator"]
    metadata = model_bundle["metadata"]
    value = float(estimator.predict([features])[0])
    if not (0 <= value <= 20):
        raise ValueError("Prediction is outside the model's supported numeric range; no result shown.")
    return {"value": value, "uncertainty": metadata.get("cross_validation_mae_eV"), "scope": "Composition-only model trained on Matbench experimental-gap data. It does not identify structure, phase, or synthesis conditions; out-of-domain formulas may be unreliable."}
