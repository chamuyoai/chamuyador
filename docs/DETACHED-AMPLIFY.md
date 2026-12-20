# Detached Execution on AWS Amplify

AWS Amplify Hosting serves the static Chamuyador studio cleanly over HTTPS, **without** a local Python interpreter, subprocess runner, or Google Hydrogen/AI Studio browser session.

Rather than faking live LLM/optimizer results in the browser, Chamuyador runs a **Host Capability Probe** at startup and defaults to **Detached Experiment Mode**:

1. **Compose** an experiment spec (`chamuyador.detached_experiment.v1`) in the **Detached Lab** tab (skill, `TPE` / `Thompson`, `weighted` / `pareto` / `efficiency`, rollouts, Waves 0–4 toggles).
2. **Sign & Export** — the browser computes a canonical SHA-256 `spec_sha256` digest via Web Crypto, saves the job in IndexedDB, and provides a downloadable `.json` packet + copy-ready CLI command / GitHub Action dispatch snippet.
3. **Execute Detached** anywhere with Python 3.11+:
   ```bash
   cd chamuyador/runner
   .venv/bin/python -m chamuyador.cli run-detached path/to/spec.json --out-dir ../runs
   ```
   Or trigger `.github/workflows/chamuyador-detached.yml`.
4. **Ingest & Verify** the returned `.result.json` bundle in the Detached Lab dropzone. Chamuyador verifies `spec_sha256` binding, reads honest `provenance`, and runs the 7-condition statistical promotion gate client-side.

To connect live to a local worker instead, start `.venv/bin/python -m chamuyador.cli serve-bridge --port 8787` and enter `http://127.0.0.1:8787` in the Runtime drawer.
