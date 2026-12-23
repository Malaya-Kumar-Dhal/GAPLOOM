# GAPLOOM

Local evidence workspace for a **fictional** pump station inspection task. This is a functional prototype, not an official EY task pack or a safety certification system.

## Run on Windows

Requires Python 3.12. From this directory:

```powershell
python app.py
```

Open http://127.0.0.1:8765. Data persists in `gaploom.db`; uploaded originals persist in `evidence/`.

## Demonstration

Create an inspection. Use clearly labeled fictional fixtures in `demo_assets/` or upload your own image, audio note, PDF, or text file. Mark its readability, then enter a confirmed observation linked to it. Enter a second conflicting value for the same requirement to see contradiction detection and automatic escalation. Correct the value through observation history. The Gap Navigator ranks open requirements by configured weight. Download JSON and PDF dossiers.

## Architecture and scoring

Python standard-library HTTP service + SQLite + browser UI. Each requirement is covered only when it has a confirmed observation linked to usable evidence, no conflicting active values, and valid configured numeric bounds. Evidence debt is the sum of weights of uncovered requirements divided by total weight. Requirements may share an `action_id`; recommendations group their unresolved weight, divide by configured effort and apply a conflict discount. Estimated benefit is the grouped uncovered weight's fraction of total weight. This is a transparent heuristic, not a learned optimization model. The graph is built from persisted tasks, requirements, evidence, and observations.

## API

`GET /api/health`, `GET /api/packs`, `POST /api/packs`, `GET /api/tasks`, `POST /api/tasks`, `GET /api/tasks/{id}`, `POST /api/tasks/{id}/evidence`, `POST /api/tasks/{id}/evidence/{id}/status`, `POST /api/tasks/{id}/observations`, `POST /api/tasks/{id}/review`, `GET /api/tasks/{id}/dossier`.

Evidence upload is raw bytes with `X-Filename` and `X-Evidence-Kind` headers, limited to 8 MB. JSON POST endpoints use `Content-Type: application/json`.

## Limitations

This build records microphone audio and transcribes uploaded audio locally with faster-whisper small on CPU. Browser speech recognition and text to speech are also available where supported. The measured code-mixed Hindi clip had high error; every transcript requires worker confirmation. Local Tesseract with bundled English, Hindi, and Odia data supplies OCR word boxes; Pillow scores blur; pypdf extracts PDF text. OCR outputs remain unverified until a worker links and confirms an observation. PDF and JSON dossiers are generated. The graph UI displays real nodes with pan and zoom but lacks advanced filtering. There is no authentication; bind only to localhost. The dossiers are review preparation, not a professional conclusion.

To integrate an official task pack, POST JSON to `/api/packs` with a name and 1–50 requirements, each containing a unique lowercase `id`, `label`, positive `weight` up to 10, and optional `hint`. Create a task with the returned `pack_id`. No official material is bundled. Task-pack import currently uses the API; the browser UI does not expose the importer.

