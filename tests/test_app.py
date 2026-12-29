from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"

from utils import data_loader


@pytest.fixture(autouse=True)
def no_live_mp(monkeypatch):
    monkeypatch.setattr(data_loader, "_secret_key", lambda: None)
    data_loader._mp_lookup.clear()


def test_all_workspaces_render_and_theme_toggle():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    assert not app.exception
    app.toggle[0].set_value(True).run()
    assert app.session_state["dark_mode"] is True
    for page in ["Material Analyzer", "Interactive Periodic Table", "AI Bandgap Predictor", "Memory Materials", "Material Comparison", "Overview"]:
        app.radio[0].set_value(page).run()
        assert not app.exception, page


def test_periodic_table_has_118_buttons_and_formula_routes_to_analyzer():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.radio[0].set_value("Interactive Periodic Table").run()
    assert len([button for button in app.button if button.key.startswith("periodic_")]) == 118
    for symbol in ("Ge", "Sb", "Te"):
        app.button(key=f"periodic_{symbol}").click().run()
    for symbol, quantity in (("Ge", 2), ("Sb", 2), ("Te", 5)):
        app.number_input(key=f"formula_qty_{symbol}").set_value(quantity).run()
    assert app.get("code")[0].value == "Ge2Sb2Te5"
    next(button for button in app.button if "Send formula to" in button.label).click().run()
    assert app.radio[0].value == "Material Analyzer"
    assert app.session_state["analyzer_formula"] == "Ge2Sb2Te5"
    assert not app.exception


def test_analyzer_shows_silicon_reference_values_without_mp_data():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.radio[0].set_value("Material Analyzer").run()
    app.text_input(key="analyzer_formula").set_value("Si").run()
    assert any("Ioffe NSM Archive" in item.value for item in app.markdown)
    assert any("Particle Data Group" in item.value for item in app.markdown)
    assert any("pymatgen periodic-table dataset" in item.value for item in app.markdown)
    assert not app.exception


def test_analyzer_preset_and_unsupported_formula_notice():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.radio[0].set_value("Material Analyzer").run()
    app.selectbox(key="analyzer_preset").set_value("GaAs").run()
    assert app.text_input(key="analyzer_formula").value == "GaAs"
    app.text_input(key="analyzer_formula").set_value("Ca(OH)2").run()
    assert any("outside the curated reference-profile catalog" in item.value for item in app.info)
    assert not app.exception


def test_gst_state_switch_updates_interactive_explanation():
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.radio[0].set_value("Memory Materials").run()
    assert any("Amorphous" in markdown.value for markdown in app.markdown)
    app.segmented_control[0].set_value("Crystalline").run()
    assert any("Crystalline" in markdown.value for markdown in app.markdown)
    assert not app.exception
