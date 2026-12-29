from types import SimpleNamespace

import mp_api.client

from utils import data_loader


class FakeSummary:
    def __init__(self, docs):
        self.docs = docs
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.docs

    def get_data_by_id(self, material_id, fields=None):
        self.calls.append({"material_id": material_id, "fields": fields})
        return next((doc for doc in self.docs if str(doc.material_id) == material_id), None)


class FakeMPRester:
    docs = []
    last = None

    def __init__(self, key):
        self.key = key
        self.materials = SimpleNamespace(summary=FakeSummary(self.docs))
        FakeMPRester.last = self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def doc(mid="mp-1", formula="Si", **kwargs):
    values = dict(material_id=mid, formula_pretty=formula, band_gap=0.0,
                  density=2.3, formation_energy_per_atom=-5.0,
                  energy_above_hull=0.0, is_stable=True,
                  structure={"symmetry": {"crystal_system": "cubic", "symbol": "Fm-3m", "number": 225}})
    values.update(kwargs)
    return SimpleNamespace(**values)


def setup(monkeypatch, docs):
    FakeMPRester.docs = docs
    monkeypatch.setattr(mp_api.client, "MPRester", FakeMPRester)
    monkeypatch.setattr(data_loader, "_secret_key", lambda: "test-secret")
    data_loader._mp_lookup.clear()


def test_formula_search_preserves_zero_and_all_candidates(monkeypatch):
    setup(monkeypatch, [doc("mp-1", "Si"), doc("mp-2", "Si", band_gap=1.1)])
    result = data_loader.material_query("Si")
    assert result["status"] == "ok"
    assert len(result["records"]) == 2
    assert result["records"][0]["properties"]["band_gap"] == 0.0


def test_material_id_search_and_record_adapter(monkeypatch):
    setup(monkeypatch, [doc("mp-149", "Si")])
    record = data_loader.material_record_by_id("mp-149")
    assert record["material_id"] == "mp-149"
    assert record["formula"] == "Si"
    assert record["source_url"].endswith("mp-149")
    properties = {item["Property"]: item for item in record["properties"]}
    assert properties["Reference band gap @ 300 K"]["Value"] == 1.12
    assert properties["Reference density (elemental Si)"]["Value"] == 2.329
    assert properties["Reference melting point (elemental Si)"]["Value"] == 1414


def test_no_key_is_unavailable_without_lookup(monkeypatch):
    monkeypatch.setattr(data_loader, "_secret_key", lambda: None)
    data_loader._mp_lookup.clear()
    result = data_loader.material_query("Si")
    assert result["status"] == "unavailable"
    assert result["records"] == []


def test_mp_error_is_sanitized(monkeypatch):
    class Broken(FakeMPRester):
        def __enter__(self):
            raise RuntimeError("test-secret in request details")
    monkeypatch.setattr(mp_api.client, "MPRester", Broken)
    monkeypatch.setattr(data_loader, "_secret_key", lambda: "test-secret")
    data_loader._mp_lookup.clear()
    result = data_loader.material_query("Si")
    assert result["status"] == "error"
    assert "test-secret" not in result["reason"]


def test_missing_property_and_compare_do_not_replace_with_zero(monkeypatch):
    setup(monkeypatch, [doc("mp-1", "Si", band_gap=None)])
    record = data_loader.material_record("Si")
    bandgap = next(item for item in record["properties"] if item["Property"] == "Materials Project band gap")
    assert bandgap["Value"] == "Not available"


def test_curated_reference_gaps_keep_phase_temperature_and_source(monkeypatch):
    expected = {
        "Si": (1.12, "Indirect", "diamond cubic"),
        "Ge": (0.661, "Indirect", "diamond cubic"),
        "GaAs": (1.424, "Direct", "zinc blende"),
        "GaN": (3.39, "Direct", "wurtzite"),
    }
    for formula, (value, character, phase) in expected.items():
        reference = data_loader.reference_bandgap(formula)
        assert reference["value"] == value
        assert reference["character"] == character
        assert reference["phase"] == phase
        assert reference["temperature"] == "300 K"
        assert reference["source"] == "Ioffe NSM Archive"
        assert reference["url"].startswith("https://www.ioffe.ru/")


def test_reference_and_computed_bandgaps_are_separate(monkeypatch):
    setup(monkeypatch, [doc("mp-1", "Si", band_gap=0.0)])
    record = data_loader.material_record("Si")
    values = {item["Property"]: item for item in record["properties"]}
    assert values["Materials Project band gap"]["Value"] == 0.0
    assert values["Materials Project band gap"]["Evidence"] == "Materials Project · computed"
    assert values["Reference band gap @ 300 K"]["Value"] == 1.12
    assert values["Reference band gap @ 300 K"]["Unit"] == "eV"
    assert "Ioffe NSM Archive" in values["Reference band gap @ 300 K"]["Evidence"]
    assert values["Reference bandgap character"]["Value"] == "Indirect"
    assert values["Materials Project density"]["Value"] == 2.3
    assert values["Materials Project density"]["Unit"] == "g/cm³"
    assert values["Reference density (elemental Si)"]["Value"] == 2.329
    assert values["Reference density (elemental Si)"]["Unit"] == "g/cm³"
    assert "Particle Data Group" in values["Reference density (elemental Si)"]["Evidence"]
    assert values["Reference melting point (elemental Si)"]["Value"] == 1414
    assert values["Reference melting point (elemental Si)"]["Unit"] == "°C"


def test_comparison_keeps_reference_and_mp_values_separate(monkeypatch):
    setup(monkeypatch, [doc("mp-1", "Si", band_gap=0.0, density=2.3)])
    silicon_record = data_loader.material_record("Si")
    FakeMPRester.docs = []
    data_loader._mp_lookup.clear()
    records = [silicon_record, data_loader.material_record("Ge")]
    frame = data_loader.compare_records(records)
    silicon = frame.iloc[0]
    assert "2.329 g/cm³" in silicon["Reference density (elemental Si)"]
    assert "2.3 g/cm³" in silicon["Materials Project density"]
    assert "0.0 eV" in silicon["Materials Project band gap"]
    assert "1.12 eV" in silicon["Reference band gap @ 300 K"]
    assert frame.iloc[1]["Reference density (elemental Si)"] == "Not available"


def test_unsupported_formula_has_no_inferred_reference_or_context(monkeypatch):
    setup(monkeypatch, [])
    record = data_loader.material_record("Ca(OH)2")
    assert "No curated profile is available" in record["summary"]
    assert data_loader.reference_bandgap("Ca(OH)2") is None
    assert not any(item["Property"].startswith("Reference") for item in record["properties"])


def test_supported_materials_exposes_reference_catalog():
    formulas = {item["formula"] for item in data_loader.supported_materials()}
    assert {"Si", "Ge", "GaAs", "GaN"} <= formulas


def test_id_validation_rejects_non_mp_identifier(monkeypatch):
    result = data_loader.material_query("bad-id", "material_id")
    assert result["status"] == "error"
    assert result["records"] == []
