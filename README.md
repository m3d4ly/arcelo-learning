# Arcelo Learning

A standalone Agent Skill for ARF v1 roadmaps and ATF v1 interactive tutorials. It includes exact copies of Arcelo's checked-in Draft 2020-12 exchange schemas, independent local preflight tools, editable templates, and original examples. The skill uses files and local execution.

## Install and use

Extract the skill ZIP and add the `arcelo-learning` folder to your client's skills directory. Keep `SKILL.md`, `schemas/`, `scripts/`, and the other resources together. For Codex, a project skills directory is `.agents/skills/`.

Try: “Use $arcelo-learning to create a prerequisite roadmap and a two-lesson tutorial for a beginner learning to compare quantities on a bar chart. Include one quiz and one exercise with feedback.”

- **Roadmap** · [read-bar-charts.arf.json](examples/read-bar-charts.arf.json)
- **Text-only tutorial** · [read-bar-charts.atf.json](examples/read-bar-charts.atf.json)
- **Tutorial with an original chart** · [reading-charts.arcelo.zip](examples/reading-charts.arcelo.zip). The unpacked source lives in [examples/reading-charts-media](examples/reading-charts-media/).

Use **Roadmaps → Import** for ARF and **Tutorials → Import tutorial** for ATF or the tutorial ZIP. Preview before creating a copy. Review imported tutorials before marking them ready. Use the inner tutorial ZIP for Arcelo. The two outer distribution ZIPs install or transfer the skill.

## Local preflight

Use Python 3.10 or newer. Use Node.js 24 to match Arcelo's locale validation and to run the optional Arcelo parity suite. Python dependencies are JSON Schema validation and Pillow. Install them in a virtual environment, then run the commands from the directory containing `SKILL.md`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r scripts/requirements.txt
python3 scripts/validate.py validate examples/read-bar-charts.arf.json
python3 scripts/validate.py validate examples/read-bar-charts.atf.json
python3 scripts/validate.py validate examples/reading-charts.arcelo.zip
python3 scripts/validate.py pack examples/reading-charts-media new-tutorial.arcelo.zip
python3 -m unittest discover -s tests -v
```

The pack command reads `tutorial.json` and its declared local files, stores each ZIP entry, and refuses to overwrite an existing archive. Preflight checks structure, JSON token rules, semantics, manifests, ZIP boundaries and image decoding. Exact media output size, per-account limits and feature availability depend on Arcelo at import time. Local image decoding uses Pillow. The runtime uses its own decoder and optimization settings.

To compare the examples and templates with Arcelo directly, use a local checkout with the application's dependencies already installed. The optional suite imports only validation and preview code and exercises the actual archive worker and image processor. It uses synthetic data in memory and requires no database, account or storage setup.

```sh
node --conditions=react-server tests/verify-arcelo.mjs /path/to/local/Arcelo
```

## Source and review

Compatibility was checked against Arcelo V1.1 revision `bfe6726aa9229b15410907b1713a645eb09b2b84`. The two schemas in `schemas/` are verbatim snapshots from that revision. Runtime semantics came from the ARF and ATF format validators, the roadmap preview, the tutorial package worker and the image validator. The independent preflight intentionally applies conservative media checks and leaves final import acceptance to Arcelo.

The original examples and illustrated dataset are synthetic. The MIT text in [LICENSE.proposed](LICENSE.proposed) is a proposal. The rights holder must confirm the attribution and permission to redistribute the extracted schemas before public release.
