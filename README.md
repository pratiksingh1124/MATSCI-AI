# MATSCI AI

**AI-assisted materials discovery for next-generation energy, memory and display technologies.**

**[Live demo](https://matsci-ai.streamlit.app/)**

MATSCI AI is a research workspace for exploring materials: analyze a chemical formula, build one from the periodic table, compare materials, estimate bandgaps and see how phase-change memory works. Sourced reference values and computed estimates are labelled, and missing data is shown as unavailable rather than guessed.

![Material Analyzer showing the composition of Ge2Sb2Te5](docs/screenshots/analyzer.png)

## Features

| Workspace | What you can do |
|---|---|
| **Material Analyzer** | Parse formulas (including nested groups), see elemental composition and query Materials Project |
| **Interactive Periodic Table** | Explore all 118 elements, build a formula, and get its formula mass and mass percentages |
| **AI Bandgap Predictor** | Estimate the bandgap of a crystal structure you select (needs [extra setup](#structure-based-predictor-alignn)) |
| **Memory Materials** | Switch between amorphous and crystalline states in a conceptual GST model |
| **Material Comparison** | Compare formulas or `mp-...` material IDs on a shared sourced property |

## Screenshots

### Material Comparison
![Comparison of GaN, ZnO and GaAs with a formation energy chart](docs/screenshots/comparison.png)

### AI Bandgap Predictor
![ALIGNN bandgap estimate for a selected silicon structure](docs/screenshots/predictor.png)

## Built with

Python, Streamlit, pymatgen, the Materials Project API and NIST ALIGNN.

## Quick start

```bash
git clone https://github.com/pratiksingh1124/MATSCI-AI.git
cd MATSCI-AI

python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

python -m pip install -r requirements.txt
streamlit run app.py
```

No API key is needed to start the app.

### Materials Project lookups (optional)

Add your API key to `.streamlit/secrets.toml`, or set it as an environment variable named `MP_API_KEY`:

```toml
MP_API_KEY = "your-key"
```

> **Never commit your API key.**

Materials Project results are **computed** database values, not experimental measurements. A formula can match several structures, so the Analyzer lets you choose one. API errors are sanitized before display.

## Bandgap prediction

Both predictors are optional. Their outputs are computational estimates, not experimental observations.

### Composition-based model

No trained model is bundled. This predictor stays disabled until you build one, and never substitutes hard-coded values.

<details>
<summary><b>How to train it</b></summary>

1. Review the [Matbench](https://matbench.materialsproject.org/) terms and the [`expt_gap` dataset](https://figshare.com/articles/dataset/expt_gap/9765779).
2. In a clean environment, install the dependencies:
   ```bash
   python -m pip install -r requirements.txt "matbench>=0.6.2"
   ```
3. Train from the repository root:
   ```bash
   python -m models.training
   ```
4. Review `models/bandgap_model.json` (dataset, feature schema, validation metric and SHA-256) and the model's size and provenance before distributing it.

Keep the joblib model and its metadata file together. To enable predictions on Streamlit Community Cloud, include both reviewed files in the deployed repository.

</details>

**Limitations:** the model is an ExtraTrees regressor that uses only elemental fractions. It does not know crystal structure, phase, synthesis history or measurement conditions. Its score is a dataset-level cross-validation estimate, not a per-formula confidence, and unfamiliar formulas can give unreliable results.

### Structure-based predictor (ALIGNN)

Uses the NIST ALIGNN checkpoint `jv_optb88vdw_bandgap_alignn` to estimate the OptB88vdW (JARVIS-DFT) bandgap of a Materials Project structure that you select. The reported dataset-level MAE is 0.14 eV, which is not a per-structure uncertainty.

<details>
<summary><b>Local setup (Windows PowerShell)</b></summary>

The predictor runs in its own Python 3.12 environment, so PyTorch and DGL don't affect the main app:

```powershell
uv python install 3.12
uv venv .venv-predictor312 --python 3.12
uv pip install --python .venv-predictor312/Scripts/python.exe -r requirements-structural.txt
```

- Requires `MP_API_KEY`. The key is sent only to Materials Project over HTTPS and is never printed.
- The checkpoint downloads to your local cache on first use.
- A deployed app needs its own separately set up worker environment. Until then, the predictor should remain unavailable.

</details>

<details>
<summary><b>Checkpoint licensing and model choice</b></summary>

The checkpoint is hosted on Figshare (DOI `10.6084/m9.figshare.17005681.v9`). Its metadata does not specify a checkpoint or data license, so **do not redistribute the weights** without resolving the terms. The ALIGNN software has its own NIST public-service software license.

The MatGL MEGNet checkpoint was the original choice, but MatGL 4.2.0's loader received HTTP 401 from Hugging Face, so ALIGNN is used instead. ALIGNN offers a single fidelity, not MEGNet's PBE/GLLB-SC/HSE/SCAN options.

</details>

## Data sources

Reference values are shown separately from computed Materials Project values.

| Material | Band gap at 300 K | Type |
|---|---|---|
| Si | 1.12 eV | Indirect |
| Ge | 0.661 eV | Indirect |
| GaAs | 1.424 eV | Direct |
| GaN (wurtzite) | 3.39 eV | Direct |

Source: [Ioffe NSM Archive](https://www.ioffe.ru/SVA/NSM/)

- **Silicon density:** 2.329 g/cm³ ([Particle Data Group](https://pdg.lbl.gov/2026/AtomicNuclearProperties/HTML/silicon_Si.html))
- **Silicon melting point:** 1414 °C, rounded from 1687 K in the [`pymatgen` elemental dataset](https://github.com/materialsproject/pymatgen/blob/master/src/pymatgen/core/periodic_table.json.gz), which does not specify measurement conditions
- **Periodic table data:** `pymatgen`

Silicon's elemental values are not applied to its compounds or to individual Materials Project structures.

## Limitations

- Formula parsing does not encode oxidation state, isotopes, charge or structure.
- Application context is qualitative and not exhaustive.
- Formulas outside the curated catalog can be analyzed by composition, but no reference property or application is inferred.
- The GST explorer is a **teaching illustration**. Its resistance bars are dimensionless, and its atom positions are not crystallographic or simulated. ReRAM is introduced as a separate mechanism.

## Deployment

The live demo is hosted on Streamlit Community Cloud. To host your own copy, use `app.py` as the entry point and optionally add `MP_API_KEY` to the app's secrets.

## Running tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```
## License

The code in this repository is released under the [MIT License](LICENSE). Third-party data, models and checkpoints remain under their own terms.
