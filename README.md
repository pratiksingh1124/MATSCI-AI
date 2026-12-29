<<<<<<< HEAD
# MATSCI AI

**AI-Assisted Materials Discovery for Next-Generation Energy, Memory and Display Technologies.** A responsive Streamlit research workspace with an explicit light/dark theme toggle, formula parsing, an interactive 118-element periodic table and formula builder, optional Materials Project lookups by formula or material ID, a model-gated bandgap workflow, a conceptual GST explorer, and source-aware comparisons.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Without credentials, the analyzer and app still work; externally sourced numeric properties remain unavailable. For optional Materials Project lookups, add an API key to `.streamlit/secrets.toml`:

```toml
MP_API_KEY = "your-key"
```

Do not commit secrets. `MP_API_KEY` can also be set as an environment variable. A Materials Project result is computed database data, not an experimental measurement. Formula queries can return multiple structures; the Analyzer lets you choose a candidate. The Comparison workspace accepts formulae and `mp-...` material IDs, and preserves missing values as unavailable rather than converting them to zero. API errors are sanitized before display.

The Analyzer includes curated 300 K reference gaps for Si (1.12 eV, indirect), Ge (0.661 eV, indirect), GaAs (1.424 eV, direct), and wurtzite GaN (3.39 eV, direct), sourced from the [Ioffe NSM Archive](https://www.ioffe.ru/SVA/NSM/). These reference values, phase labels and temperature are shown separately from Materials Project computed band gaps. Elemental silicon also has a separately labeled reference density (2.329 g/cm³, [Particle Data Group](https://pdg.lbl.gov/2026/AtomicNuclearProperties/HTML/silicon_Si.html)) and melting point (1414 °C; 1687 K from the installed [`pymatgen` elemental dataset](https://github.com/materialsproject/pymatgen/blob/master/src/pymatgen/core/periodic_table.json.gz), rounded after conversion; the dataset does not specify measurement conditions). These elemental values are not assigned to silicon compounds or individual Materials Project structures. A valid formula outside the curated reference-profile catalog remains composition-analyzable, but no reference property or application is inferred for it.

## Periodic table and formula builder

The **Interactive Periodic Table** workspace displays all 118 elements in the conventional main table with detached lanthanide and actinide rows. Element names, atomic numbers, atomic masses, groups, periods, classifications and electron configurations come from the installed `pymatgen` periodic-table dataset; room-temperature phase is shown only when the local element data supports a classification. Formula mass and elemental mass percentages are calculations from parsed stoichiometry and those atomic masses (not measured material properties). The builder sends its formula to the existing Material Analyzer.

## Genuine bandgap model

The repository intentionally does **not** bundle a trained model. The predictor is disabled until a real artifact exists; it never substitutes hard-coded predictions. To build the artifact yourself:

1. Review Matbench's dataset and use terms: https://matbench.materialsproject.org/ and https://figshare.com/articles/dataset/expt_gap/9765779
2. In a clean environment, install the optional trainer dependency (and the app requirements): `python -m pip install matbench>=0.6.2`
3. Run `python -m models.training` from the repository root.
4. Review the generated `models/bandgap_model.json` (dataset, feature schema, validation metric and SHA-256) and artifact size/provenance before distributing. Keep the joblib artifact and metadata together. Both files are no longer ignored by Git; to enable inference on Streamlit Community Cloud, include both reviewed files in the deployed repository (do not include API keys).

The trainer is composition-only and uses elemental fractions over the periodic table with an ExtraTrees regression model. Its benchmark score is a dataset-level cross-validation estimate, not per-formula confidence. Composition does not encode crystal structure, phase, synthesis history, or measurement conditions. Out-of-domain formulas can be unreliable. Never describe a computed estimate as an experimental observation.

### Structure-based pretrained predictor

The Predictor workspace uses the publicly downloadable NIST ALIGNN checkpoint `jv_optb88vdw_bandgap_alignn` when its isolated inference environment is installed. The checkpoint files are hosted on Figshare (article DOI `10.6084/m9.figshare.17005681.v9`); the article's current metadata does not specify a checkpoint/data license, so do not redistribute the weights without resolving those terms. The ALIGNN software repository itself carries a NIST public-service software license. The predictor accepts an explicitly selected Materials Project structure and reports an OptB88vdW JARVIS-DFT bandgap estimate. This checkpoint has one fidelity; it does not offer the PBE/GLLB-SC/HSE/SCAN choices of MatGL's multi-fidelity MEGNet model. The interface labels the prediction as computational, shows the selected and returned MP IDs, formula, site count, checkpoint and fidelity, and does not claim that it is an experimental measurement. ALIGNN reports a dataset-level MAE of 0.14 eV for this task; that is not a per-structure uncertainty. Existing Ioffe reference values remain separate in the Material Analyzer and Comparison workspaces.

The named MatGL MEGNet checkpoint could not be downloaded through MatGL 4.2.0's supported loader: Hugging Face returned HTTP 401 Unauthorized. The app therefore uses the independently verified ALIGNN fallback rather than presenting MEGNet as available.

#### Optional local setup (separate from the app environment)

The structural worker runs in a separate Python 3.12 environment so its PyTorch/DGL dependencies do not change the main Streamlit environment:

```powershell
uv python install 3.12
uv venv .venv-predictor312 --python 3.12
uv pip install --python .venv-predictor312/Scripts/python.exe -r requirements-structural.txt
```

Use an existing `MP_API_KEY` in `.streamlit/secrets.toml` or the `MP_API_KEY` environment variable. The worker passes it only to the Materials Project HTTPS request and never prints it. Formula search may return multiple structures; select the exact candidate before inference. The checkpoint and its dependencies are downloaded to the user's local cache on first inference. The worker's local `.venv-predictor312` is not part of a deployment package; a deployed app needs a separately provisioned isolated worker path and should remain unavailable until that runtime has been configured and tested.

## GST memory explorer

The amorphous/crystalline switch changes the schematic, explanatory state and a normalized illustrative resistance comparison. The bars are dimensionless teaching indices—not experimental resistance values or a universal device ratio. Atom positions and connections are illustrative, not crystallographic coordinates or atomistic simulation. Switching explanations are qualitative because device behavior depends on geometry, interfaces, pulse shape and operating conditions. ReRAM is introduced as a distinct resistance-based mechanism.

## Data and limitations

- Formula parsing validates element symbols and atom counts, including nested groups. It does not encode oxidation state, isotopes, charge, or structure.
- Curated application context is qualitative and is not an exhaustive or authoritative material-use database.
- Materials Project lookups are optional and require a key. If credentials, network access, or a record are unavailable, values are labeled unavailable instead of guessed.
- Comparisons chart a shared sourced numeric property only; a missing value is never treated as zero.

## Deploy on Streamlit Community Cloud

1. Push this repository to a GitHub repository.
2. In Community Cloud, create an app and select `app.py` as the entry point.
3. Add `MP_API_KEY` under app **Settings → Secrets** only if you want optional Materials Project queries.
4. Deploy. The app starts without network access for model loading and without a model artifact; the predictor remains clearly unavailable unless you have generated and reviewed the artifact.

## Checks

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```
=======
# MATSCI-AI
AI-assisted materials discovery and bandgap prediction using machine learning.
>>>>>>> fbfee9f57cefede8d3133b25af023b290a484325
