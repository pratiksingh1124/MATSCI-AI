from __future__ import annotations

import streamlit as st

from models.predictor import load_model, predict_bandgap
from models.structural_predictor import predict_structure, worker_status
from utils.data_loader import material_record, material_record_by_id, material_query, compare_records, supported_materials, reference_bandgap, reference_property_sources
from utils.periodic_table import all_elements, element_record, formula_mass_details
from utils.formula_processor import FormulaError, parse_formula, parse_formula_details
from utils.visualizations import composition_figure, comparison_figure, bandgap_gauge, gst_structure, gst_resistance_figure

st.set_page_config(page_title="MATSCI AI · Research workspace", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

PAGES = ["Overview", "Material Analyzer", "Interactive Periodic Table", "AI Bandgap Predictor", "Memory Materials", "Material Comparison"]
PAGE_ICON = {"Overview": "⌂", "Material Analyzer": "◈", "Interactive Periodic Table": "▦", "AI Bandgap Predictor": "⌁", "Memory Materials": "▧", "Material Comparison": "⇄"}
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
DARK = st.session_state.dark_mode

# Theme variables are applied to Streamlit's native controls as well as app-owned sections.
if DARK:
    T = {"bg":"#0b1318", "surface":"#121e24", "surface2":"#192830", "ink":"#e8f0f2", "muted":"#a1b2b8", "line":"#2a3b42", "teal":"#69d0c2", "teal2":"#143c3c", "plot":"#192830", "grid":"#30434a", "hero1":"#102a32", "hero2":"#145b58"}
else:
    T = {"bg":"#f2f5f4", "surface":"#ffffff", "surface2":"#e8efed", "ink":"#16252b", "muted":"#52656d", "line":"#d8e2df", "teal":"#087e78", "teal2":"#dff1ec", "plot":"#ffffff", "grid":"#dce5e2", "hero1":"#122d35", "hero2":"#176a65"}

st.markdown(f"""
<style>
:root {{ --bg:{T['bg']}; --surface:{T['surface']}; --surface-2:{T['surface2']}; --ink:{T['ink']}; --muted:{T['muted']}; --line:{T['line']}; --teal:{T['teal']}; --teal-soft:{T['teal2']}; --plot:{T['plot']}; --grid:{T['grid']}; }}
html, body, [class*="css"] {{ font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }}
.stApp {{ background:var(--bg); color:var(--ink); transition:background-color .28s ease,color .28s ease; }}
.st-key-periodic-grid {{ max-width:100%; overflow-x:auto; padding-bottom:8px; }}
.st-key-periodic-grid [data-testid="stHorizontalBlock"] {{ min-width:1080px; }}
.st-key-periodic-grid button {{ min-height:52px; white-space:pre-line; font-size:12px; line-height:1.12; padding:3px 1px; }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stSidebar"] {{ background:#101d24; border-right:1px solid #263942; min-width:260px; }}
[data-testid="stSidebar"] * {{ color:#e5eef0; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{ border-radius:7px; padding:8px 10px; transition:background-color .18s ease, transform .18s ease; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{ background:#1b3037; transform:translateX(2px); }}
[data-testid="stSidebar"] [data-testid="stRadio"] label p {{ font-size:13px; }}
[data-testid="stMainBlockContainer"] {{ max-width:1440px; padding-top:2rem; padding-bottom:3rem; }}
.main-head {{ display:flex; align-items:flex-start; justify-content:space-between; gap:24px; padding:8px 0 22px; border-bottom:1px solid var(--line); margin-bottom:25px; }}
.eyebrow {{ color:var(--teal); font:700 10px ui-monospace,monospace; letter-spacing:1.6px; text-transform:uppercase; }}
.main-head h1 {{ color:var(--ink); margin:5px 0 6px; font-size:clamp(27px,3vw,36px); letter-spacing:-1.2px; line-height:1.12; }}
.main-head p {{ color:var(--muted); max-width:760px; margin:0; font-size:14px; line-height:1.65; }}
.section-title {{ color:var(--ink); font-size:19px; font-weight:700; letter-spacing:-.3px; margin:24px 0 12px; }}
.surface {{ background:var(--surface); border:1px solid var(--line); padding:18px 20px; margin:0 0 14px; transition:background-color .25s ease,border-color .25s ease,transform .18s ease; }}
.surface:hover {{ border-color:var(--teal); }}
.domain {{ border-top:2px solid var(--teal); min-height:137px; }}
.domain h3,.module h3 {{ color:var(--ink); font-size:16px; margin:3px 0 7px; }}
.body-copy {{ color:var(--muted); font-size:13px; line-height:1.65; }}
.module {{ min-height:176px; border-left:2px solid var(--teal); }}
.module .icon {{ color:var(--teal); font-size:22px; font-weight:700; }}
.workflow {{ border:1px solid var(--line); background:var(--surface); padding:16px 20px; color:var(--ink); display:flex; align-items:center; justify-content:space-between; gap:8px; font-size:12px; font-weight:650; }}
.workflow span {{ color:var(--teal); font-size:17px; }}
.kicker {{ color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:1.1px; font-weight:700; }}
[data-testid="stMetric"] {{ background:var(--surface); border:1px solid var(--line); border-radius:0; }}
[data-testid="stMetricLabel"], [data-testid="stCaptionContainer"] {{ color:var(--muted) !important; }}
[data-testid="stDataFrame"] {{ border:1px solid var(--line); }}
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] {{ background:var(--surface); color:var(--ink); border-color:var(--line); }}
.stButton button, .stDownloadButton button {{ border-radius:5px; font-weight:650; transition:transform .16s ease,filter .16s ease; }}
.stButton button:hover {{ transform:translateY(-1px); filter:brightness(1.06); }}
[data-testid="stAlert"] {{ border-radius:4px; }}
[data-testid="stPlotlyChart"] {{ border:1px solid var(--line); background:var(--plot); }}
hr {{ border-color:var(--line); }}
@media (max-width:760px) {{ [data-testid="stSidebar"] {{ min-width:unset; }} .main-head {{ padding-top:4px; }} .workflow {{ flex-wrap:wrap; justify-content:flex-start; }} .surface {{ padding:15px; }} }}
@media (prefers-reduced-motion:reduce) {{ *,*::before,*::after {{ transition:none !important; animation:none !important; scroll-behavior:auto !important; }} }}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("<div style='padding:12px 4px 19px'><div style='font-size:23px;font-weight:760;letter-spacing:-.9px;color:#f0f7f7'>MATSCI <span style='color:#6fd0c3'>AI</span></div><div style='font-size:10px;line-height:1.6;color:#a3b8bd;margin-top:5px'>AI-ASSISTED MATERIALS DISCOVERY</div></div>", unsafe_allow_html=True)
    st.toggle("Dark mode", key="dark_mode", help="Switch the workspace between light and dark themes.")
    st.markdown("<div style='height:1px;background:#2c4149;margin:12px 0 16px'></div><div style='font-size:10px;color:#91a8ae;text-transform:uppercase;letter-spacing:1.2px;margin:0 0 8px'>Workspace</div>", unsafe_allow_html=True)
    page = st.radio("Workspace", PAGES, format_func=lambda p: f"{PAGE_ICON[p]}   {p}", label_visibility="collapsed", key="active_page")
    st.markdown("<div style='margin-top:26px;padding-top:14px;border-top:1px solid #2c4149;color:#b7c8cc;font-size:11px;line-height:1.7'><b style='color:#e5eef0'>Research domains</b><br>Energy · Memory · Display<br><br><span style='color:#91a8ae'>AI-Assisted Materials Discovery<br>Next-generation technologies</span></div>", unsafe_allow_html=True)


def header(title: str, description: str, eyebrow: str = "RESEARCH WORKSPACE") -> None:
    st.markdown(f"<div class='main-head'><div><div class='eyebrow'>{eyebrow}</div><h1>{title}</h1><p>{description}</p></div></div>", unsafe_allow_html=True)


def go(page_name: str) -> None:
    st.session_state.active_page = {"Memory Materials Explorer": "Memory Materials"}.get(page_name, page_name)


def open_analyzer_with_formula(formula: str) -> None:
    st.session_state.analyzer_formula = formula
    st.session_state.active_page = "Material Analyzer"


def overview() -> None:
    header("Materials discovery, made explorable", "AI-Assisted Materials Discovery for Next-Generation Energy, Memory and Display Technologies. An interactive platform showing how machine learning, computational chemistry and data science can support materials research.", "MATSCI AI · PROJECT OVERVIEW")
    st.markdown("<div class='section-title'>Three research domains</div>", unsafe_allow_html=True)
    domains = st.columns(3, gap="medium")
    for col, icon, name, text in [(domains[0],"01","Energy","Battery electrodes, energy storage, solar cells and materials for conversion technologies."),(domains[1],"02","Memory","Phase-change memory, resistive RAM and emerging non-volatile materials."),(domains[2],"03","Display","LEDs, OLEDs, semiconductors and materials for advanced optoelectronic displays.")]:
        col.markdown(f"<div class='surface domain'><div class='kicker'>{icon} / DOMAIN</div><h3>{name}</h3><div class='body-copy'>{text}</div></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>How AI contributes to discovery</div><div class='workflow'>Material composition <span>→</span> Data processing <span>→</span> Machine learning <span>→</span> Property analysis <span>→</span> Material discovery</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Research workspaces</div>", unsafe_allow_html=True)
    modules = st.columns(4, gap="small")
    cards = [("Material Analyzer","◈","Parse a formula, inspect atomic composition and review available material context."),("AI Bandgap Predictor","⌁","Explore a composition-based model only when a validated artifact is available."),("Memory Materials Explorer","▧","Switch conceptual GST states and learn how PCM differs from ReRAM."),("Material Comparison","⇄","Compare sourced properties and inspect where evidence is unavailable.")]
    for col, (name, icon, text) in zip(modules, cards):
        with col:
            st.markdown(f"<div class='surface module'><div class='icon'>{icon}</div><h3>{name}</h3><div class='body-copy'>{text}</div></div>", unsafe_allow_html=True)
            st.button("Open workspace →", key=f"open_{name}", width="stretch", on_click=go, args=(name,))


def _apply_material_preset() -> None:
    preset = st.session_state.get("analyzer_preset")
    if preset:
        st.session_state.analyzer_formula = preset


def analyzer() -> None:
    header("Material Analyzer", "Calculate stoichiometric composition, inspect constituent elements and explore carefully qualified material context.")
    form_col, results_col = st.columns([.78, 1.22], gap="large")
    with form_col:
        st.markdown("<div class='kicker'>FORMULA INPUT</div>", unsafe_allow_html=True)
        if "analyzer_formula" not in st.session_state:
            st.session_state.analyzer_formula = "Ge2Sb2Te5"
        presets = supported_materials()
        preset_labels = {item["formula"]: f"{item['name']} · {item['formula']}" for item in presets}
        st.selectbox("Curated material presets", [""] + list(preset_labels), format_func=lambda value: "Choose a supported material…" if not value else preset_labels[value], key="analyzer_preset", on_change=_apply_material_preset)
        formula = st.text_input("Chemical formula", key="analyzer_formula", placeholder="Si · GaAs · TiO2 · LiFePO4 · ZnO", label_visibility="collapsed")
        st.caption("Choose a curated preset or enter any formula. Supports element symbols, decimal stoichiometry and nested parentheses. Charges, isotopes and hydrates are not parsed.")
        try:
            details = parse_formula_details(formula)
        except FormulaError as exc:
            st.error(str(exc)); return
        st.success("Formula validated")
        st.plotly_chart(composition_figure(details["fractions"], theme="dark" if DARK else "light"), width="stretch", config={"displayModeBar": False})
    with results_col:
        st.markdown("<div class='kicker'>COMPOSITION SUMMARY</div>", unsafe_allow_html=True)
        m1,m2,m3 = st.columns(3)
        m1.metric("Formula", details["formula"])
        m2.metric("Elements", len(details["counts"]))
        m3.metric("Atoms / formula unit", f"{details['total_atoms']:g}")
        st.markdown("<div class='section-title'>Elemental composition</div>", unsafe_allow_html=True)
        rows=[]
        periodic="H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()
        names={"H":"Hydrogen","Li":"Lithium","Fe":"Iron","P":"Phosphorus","O":"Oxygen","Si":"Silicon","Ge":"Germanium","Sb":"Antimony","Te":"Tellurium","Ga":"Gallium","As":"Arsenic","N":"Nitrogen","Zn":"Zinc","Ti":"Titanium","C":"Carbon","Na":"Sodium","S":"Sulfur","Cl":"Chlorine","Cu":"Copper","Mg":"Magnesium","Al":"Aluminium"}
        for element, count in details["counts"].items():
            rows.append({"Element":names.get(element,element),"Symbol":element,"Atomic number":periodic.index(element)+1,"Atoms":f"{count:g}","Atomic fraction":f"{details['fractions'][element]*100:.2f}%","Fact type":"Formula-derived / periodic-table fact"})
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Element counts and atomic fractions are calculated from the entered formula. Atomic numbers are periodic-table facts; unavailable entries are not inferred.")
    st.markdown("<div class='section-title'>Material context</div>", unsafe_allow_html=True)
    query_id = st.text_input("Optional Materials Project ID", placeholder="mp-149 · leave blank to search by formula")
    with st.spinner("Searching Materials Project…"):
        rec=material_record(formula, material_id=query_id.strip() if query_id.strip() else None)
    if len(rec.get("candidates", [])) > 1 and not query_id.strip():
        labels = {item["material_id"]: f"{item.get('formula', formula)} · {item['material_id']}" for item in rec["candidates"] if item.get("material_id")}
        chosen = st.selectbox("Materials Project structure candidate", list(labels), format_func=lambda mid: labels[mid])
        rec = material_record(formula, material_id=chosen)
    if rec.get("status") == "error":
        st.warning(rec.get("reason") or "Materials Project data is unavailable.")
    reference = reference_bandgap(rec["formula"])
    if reference is None:
        st.info("This formula is valid, but it is outside the curated reference-profile catalog. Composition is calculated from the formula; no reference band gap, phase, or application is inferred. Materials Project data, if available, is shown separately as computed data.")
    else:
        mp_gap = next((item["Value"] for item in rec["properties"] if item["Property"] == "Materials Project band gap"), None)
        if isinstance(mp_gap, (int, float)) and mp_gap == 0:
            st.info(f"The selected Materials Project record reports a computed band gap of 0 eV. The separate {reference['phase']} reference at {reference['temperature']} is {reference['value']} eV ({reference['character']}, Ioffe NSM Archive); the values are not substituted for one another.")
    st.markdown(f"<div class='surface'><div class='kicker'>QUALITATIVE RESEARCH CONTEXT · NOT A MEASURED PROPERTY</div><h3>{rec['formula']}</h3><div class='body-copy'>{rec['summary']}</div><br><b style='color:var(--ink)'>Potential technology context</b><div class='body-copy'>{rec['applications']}</div></div>", unsafe_allow_html=True)
    st.markdown("**Available sourced properties**")
    st.dataframe(rec["properties"], hide_index=True, width="stretch")
    st.caption("Reference values are identified with their source, phase and temperature; Materials Project values are computed database properties. Formula validity alone does not establish a material's phase or properties.")
    for source in reference_property_sources(rec["formula"]):
        st.markdown(f"Reference: [{source['label']} ↗]({source['url']})")
    if rec.get("source_url"):
        st.markdown(f"[Open Materials Project record ↗]({rec['source_url']})")


def periodic_table_page() -> None:
    header("Interactive Periodic Table", "Explore element facts, build a stoichiometric formula, and send it directly to the Material Analyzer.")
    records = all_elements()
    if "periodic_selected" not in st.session_state:
        st.session_state.periodic_selected = []
    st.markdown("<div class='body-copy'>Select element tiles to add or remove them from the formula builder. Hover a tile for a compact fact summary; the selected-element panel includes further periodic data.</div>", unsafe_allow_html=True)

    def toggle_element(symbol: str) -> None:
        selected = list(st.session_state.get("periodic_selected", []))
        if symbol in selected:
            selected.remove(symbol)
        else:
            selected.append(symbol)
        st.session_state.periodic_selected = selected

    lookup = {(item["display_row"], item["column"]): item for item in records}
    tile_css = "<style>" + "".join(
        f".st-key-periodic_{item['symbol']} button{{background:{item['category_color']};border-color:{T['teal'] if item['symbol'] in st.session_state.periodic_selected else item['category_color']};color:#13242b;}}"
        for item in records
    ) + "</style>"
    st.markdown(tile_css, unsafe_allow_html=True)
    # Keep conventional group alignment. Streamlit allows only one row of columns at a time,
    # so each displayed period is rendered independently.
    with st.container(key="periodic-grid"):
        for row in range(1, 10):
            cols = st.columns(18, gap="small")
            for col_index in range(1, 19):
                item = lookup.get((row, col_index))
                with cols[col_index - 1]:
                    if item is None:
                        st.markdown("<div style='height:52px'></div>", unsafe_allow_html=True)
                    else:
                        symbol = item["symbol"]
                        selected = symbol in st.session_state.periodic_selected
                        tip = f"{item['name']} · Z={item['atomic_number']} · Group {item['group'] or '—'} · Period {item['period']} · {item['category']} · {item['state'] or 'state unavailable'}"
                        st.button(f"{item['atomic_number']}\n{symbol}", key=f"periodic_{symbol}", help=tip, width="stretch", type="primary" if selected else "secondary", on_click=toggle_element, args=(symbol,))
            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    st.caption("Lanthanides and actinides are displayed in detached rows, with La and Ac retained in group 3.")

    if st.session_state.periodic_selected:
        selected_records = sorted((element_record(s) for s in st.session_state.periodic_selected), key=lambda item: item["atomic_number"])
        symbols = [item["symbol"] for item in selected_records]
        detail_symbol = st.selectbox("Element information panel", symbols, format_func=lambda s: f"{s} · {element_record(s)['name']}")
        details = element_record(detail_symbol)
        detail_cols = st.columns([1, 2])
        detail_cols[0].metric(f"{details['name']} · {details['symbol']}", f"Z = {details['atomic_number']}")
        detail_cols[1].markdown(f"**Atomic mass:** {details['atomic_mass']} u  ·  **Group:** {details['group'] or '—'}  ·  **Period:** {details['period']}  ·  **Category:** {details['category']}  ·  **Room-temperature state:** {details['state'] or 'Unavailable'}  \n**Electron configuration:** `{details['electron_configuration'] or 'Unavailable'}`")
        st.caption(f"Element data source: {details['data_source']}")
        st.markdown("<div class='section-title'>Formula builder</div>", unsafe_allow_html=True)
        quantities = {}
        for item in selected_records:
            quantities[item["symbol"]] = st.number_input(f"{item['symbol']} quantity", min_value=1, max_value=10000, value=1, step=1, key=f"formula_qty_{item['symbol']}", help=f"Stoichiometric count for {item['name']}.")
        generated = "".join(f"{item['symbol']}{'' if quantities[item['symbol']]==1 else int(quantities[item['symbol']])}" for item in selected_records)
        st.code(generated or "Select elements to start", language=None)
        try:
            mass = formula_mass_details(generated)
            a, b = st.columns(2)
            a.metric("Formula mass", f"{mass['formula_mass']:.4f} {mass['unit']}")
            b.markdown("**Elemental mass percentages**")
            b.dataframe([{"Element": item["symbol"], "Mass %": f"{mass['mass_percentages'][item['symbol']]:.3f}%"} for item in selected_records], hide_index=True, width="stretch")
            st.caption(f"Mass values are formula-derived from pymatgen periodic-table atomic masses. Source: {mass['data_source']}")
        except (FormulaError, ValueError) as exc:
            st.error(str(exc))
        send_col, clear_col = st.columns(2)
        send_col.button("Send formula to Material Analyzer", type="primary", width="stretch", on_click=open_analyzer_with_formula, args=(generated,))
        if clear_col.button("Clear selected elements", width="stretch"):
            st.session_state.periodic_selected = []
            st.rerun()
    else:
        st.info("Select one or more element tiles to open the information panel and formula builder.")


def predictor_page() -> None:
    header("AI Bandgap Predictor", "Structure-based ALIGNN inference on an explicitly selected Materials Project structure. Results are computational estimates, not experimental measurements.")
    unavailable = worker_status()
    if unavailable:
        st.warning(f"Structural predictor unavailable · {unavailable}")
    else:
        st.markdown("<div class='surface'><div class='kicker'>STRUCTURE-BASED COMPUTATIONAL ESTIMATE</div><p class='body-copy'>ALIGNN checkpoint <code>jv_optb88vdw_bandgap_alignn</code> predicts the JARVIS-DFT OptB88vdW bandgap from a crystal structure. This checkpoint has one fidelity only; it is not the MatGL multi-fidelity MEGNet checkpoint. Select the exact structure below—no polymorph is chosen automatically.</p></div>", unsafe_allow_html=True)
        formula = st.text_input("Search Materials Project by formula", "Si", key="structural_formula")
        if st.button("Find structure candidates", key="find_structures"):
            try:
                result = material_query(formula, "formula")
                if result.get("records"):
                    st.session_state.structural_candidates = result["records"]
                    st.session_state.structural_query = formula
                else:
                    st.session_state.structural_candidates = []
                    st.warning(result.get("reason") or "No Materials Project structures were found.")
            except (FormulaError, ValueError) as exc:
                st.error(str(exc))
        candidates = st.session_state.get("structural_candidates", [])
        if candidates:
            labels = [f"{item.get('formula') or 'Unknown formula'} · {item['material_id']}" for item in candidates]
            selected_index = st.selectbox("Select the exact structure to predict", range(len(candidates)), format_func=lambda i: labels[i], key="structural_candidate")
            selected = candidates[selected_index]
            props = selected.get("properties", {})
            st.caption(f"Selected {selected.get('formula')} · {selected['material_id']} · structure summary: {props.get('structure') or 'not provided by the summary record'}")
            if st.button("Predict selected structure", type="primary", key="predict_structure", disabled=not bool(selected.get("material_id"))):
                try:
                    from utils.data_loader import _secret_key
                    with st.spinner("Loading the pretrained ALIGNN checkpoint and evaluating the selected crystal structure…"):
                        prediction = predict_structure(selected["material_id"], _secret_key() or "")
                    a, b = st.columns([.75, 1.25], gap="large")
                    a.metric("Predicted bandgap", f"{prediction['prediction_eV']:.3f} eV")
                    b.plotly_chart(bandgap_gauge(prediction["prediction_eV"], theme="dark" if DARK else "light"), width="stretch", config={"displayModeBar": False})
                    selected_id = prediction.get("requested_material_id", selected["material_id"])
                    record_id = prediction["material_id"]
                    id_label = f"selected {selected_id}" if selected_id == record_id else f"selected {selected_id} · returned record {record_id}"
                    st.success(f"Materials Project {id_label} · {prediction['formula']} · {prediction['num_sites']} sites · {prediction['model']} · {prediction['fidelity']}")
                    st.info("Computational model estimate trained against JARVIS-DFT OptB88vdW data. Not an experimental measurement; not interchangeable with the separately displayed 300 K Ioffe reference values. Model-reported benchmark MAE is 0.14 eV (dataset-level, not a per-structure uncertainty).")
                    st.markdown("[ALIGNN model documentation](https://github.com/usnistgov/alignn) · [NIST ALIGNN software license](https://github.com/usnistgov/alignn/blob/main/LICENSE.rst)")
                except Exception as exc:
                    st.error(f"Structural inference did not complete; no prediction was returned ({type(exc).__name__}).")
        elif st.session_state.get("structural_candidates") == []:
            st.info("No candidates are currently available. Search a formula and select one returned structure before running inference.")
    with st.expander("Composition-only model (separate workflow)"):
        model, message = load_model()
        if model is None:
            st.warning(f"Unavailable · {message}")
        formula = st.text_input("Composition formula", "Si", key="predict_formula")
        if st.button("Run composition-only inference", type="secondary", disabled=model is None):
            try:
                result = predict_bandgap(model, formula)
                st.metric("Composition-model estimate", f"{result['value']:.3f} eV")
                st.info(result["scope"])
                if result.get("uncertainty") is not None:
                    st.caption(f"Dataset-level cross-validation MAE: {result['uncertainty']:.3f} eV; not a per-sample confidence interval.")
            except (FormulaError, ValueError) as exc:
                st.error(str(exc))


def memory_page() -> None:
    header("Memory Materials Explorer", "Learn how emerging non-volatile memories use structural or resistive state changes to encode information.")
    st.markdown("<div class='section-title'>Phase-change memory · GST case study</div><div class='body-copy'>Phase-change memory stores information by reversibly switching a chalcogenide material between states with different electrical resistance. Ge₂Sb₂Te₅ (GST) is widely studied because it supports rapid, reversible phase changes and is also of interest for optical contrast. Device-level performance depends on composition, geometry, interfaces and pulse conditions.</div>",unsafe_allow_html=True)
    state=st.segmented_control("GST material state",["Amorphous","Crystalline"],default="Amorphous",key="gst_state") or "Amorphous"
    left,right=st.columns([1.1,.9],gap="large")
    with left:
        st.plotly_chart(gst_structure(state,theme="dark" if DARK else "light"),width="stretch",config={"displayModeBar":False})
        st.caption("Conceptual schematic only: positions and bonds are illustrative, not crystallographic or atomistic simulation results.")
    with right:
        if state=="Amorphous":
            st.markdown("### Amorphous · RESET-like state\nDisordered atomic arrangement with **relatively higher resistance** than the crystalline phase. A device can distinguish this state by sensing current/resistance; exact logic encoding is device-specific.")
        else:
            st.markdown("### Crystalline · SET-like state\nGreater structural order with **relatively lower resistance** than the amorphous phase. The schematic illustrates ordering only and does not predict resistance numerically.")
        st.markdown("**Switching concept**\n\nA short, high-energy pulse can melt and rapidly quench GST toward an amorphous state (RESET); a longer, lower-energy pulse can promote crystallization (SET). A read pulse senses the resistance without intentionally changing the stored phase. In a binary cell, the two distinguishable resistance states can encode 0 and 1; which phase maps to which bit is a device convention.")
        st.plotly_chart(gst_resistance_figure(state, theme="dark" if DARK else "light"), width="stretch", config={"displayModeBar": False})
    st.markdown("<div class='section-title'>PCM and ReRAM compared</div>",unsafe_allow_html=True)
    st.dataframe([
      {"Aspect":"Storage mechanism","PCM":"Structural phase change in chalcogenide","ReRAM":"Resistance change in an oxide or other switching medium"},
      {"Aspect":"State contrast","PCM":"Amorphous ↔ crystalline; relative resistance differs","ReRAM":"High-resistance ↔ low-resistance states"},
      {"Aspect":"Switching concept","PCM":"Electrical pulse heats material to change phase","ReRAM":"Electrical bias induces a resistive switching process"},
      {"Aspect":"Applications","PCM":"Non-volatile memory; optical/photonic research","ReRAM":"Non-volatile memory and neuromorphic research"},
      {"Aspect":"Advantages / challenges","PCM":"Fast switching potential; thermal budget and endurance matter","ReRAM":"Potentially compact; variability and mechanism depend on stack"}
    ],hide_index=True,width="stretch")
    st.caption("Qualitative educational summary; no universal retention, speed, endurance or resistance values are asserted.")


def comparison_page() -> None:
    header("Material Comparison", "Compare composition records and source-backed numeric properties across energy, memory and display-relevant examples.")
    domain=st.selectbox("Add example materials by research domain",["Choose examples…","Energy · LiFePO4, Si","Memory · Ge2Sb2Te5, Si","Display · GaN, ZnO, GaAs"])
    defaults={"Energy · LiFePO4, Si":"LiFePO4, Si","Memory · Ge2Sb2Te5, Si":"Ge2Sb2Te5, Si","Display · GaN, ZnO, GaAs":"GaN, ZnO, GaAs"}
    raw=st.text_input("Formulae, comma-separated",defaults.get(domain,"Si, GaAs, TiO2"),key="compare_formulas")
    formulas=[x.strip() for x in raw.split(",") if x.strip()]
    if len(formulas)<2: st.info("Enter at least two formulas."); return
    if len(formulas)>8: st.warning("Compare up to eight materials."); return
    try:
        records=[]
        with st.spinner("Loading source records…"):
            for query in formulas:
                if query.startswith("mp-"):
                    records.append(material_record_by_id(query))
                else:
                    records.append(material_record(query))
    except FormulaError as exc: st.error(str(exc)); return
    st.dataframe(compare_records(records),hide_index=True,width="stretch")
    available=sorted({p["Property"] for r in records for p in r["properties"] if isinstance(p.get("Value"),(int,float))})
    if available:
        prop=st.selectbox("Chart property",available)
        fig=comparison_figure(records,property_name=prop,theme="dark" if DARK else "light")
        if fig: st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})
    else: st.info("No shared numeric source properties are available. Add an optional Materials Project API key to retrieve computed records; missing values are not filled with zeros.")
    st.caption("Reference band gaps are shown only for catalogued phases at 300 K and are separate from Materials Project computed gaps. Materials Project entries may represent different structures or conditions; formula queries here use the first returned record per formula.")

if page=="Overview": overview()
elif page=="Material Analyzer": analyzer()
elif page=="Interactive Periodic Table": periodic_table_page()
elif page=="AI Bandgap Predictor": predictor_page()
elif page=="Memory Materials": memory_page()
else: comparison_page()
