# GAPLOOM
### The Intelligence of What's Missing

**AI-assisted evidence intelligence, gap detection and inspection decision support.**

## Overview

GAPLOOM is an intelligent evidence management platform designed to identify missing information, detect contradictory observations and recommend high-impact evidence collection actions.

Unlike traditional inspection systems that focus on collected information, GAPLOOM focuses on what is missing, uncertain or inconsistent.

## Key Features

- **Evidence Gap Detection** — Identifies missing evidence and incomplete inspection requirements.
- **Evidence Debt Scoring** — Quantifies unresolved information using weighted requirements.
- **Gap Navigator** — Prioritizes evidence collection based on potential coverage improvement.
- **Intelligent OCR** — Extracts text from images using Tesseract.
- **AI Speech Recognition** — Transcribes audio evidence using Faster-Whisper.
- **Multilingual Support** — Supports English, Hindi and Odia OCR.
- **Image Quality Assessment** — Detects blurry evidence using image processing.
- **Contradiction Detection** — Identifies conflicting observations and escalates inconsistencies.
- **Evidence Knowledge Graph** — Visualizes relationships between requirements, observations and evidence.
- **Automated Dossiers** — Generates PDF and JSON inspection reports.
- **Audit Trail** — Tracks evidence submissions, corrections and review decisions.
- **Task Pack Integration** — Supports configurable inspection requirements through REST APIs.

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python 3.12, REST API, ThreadingHTTPServer |
| Database | SQLite |
| Artificial Intelligence | Faster-Whisper, Whisper Small |
| OCR | Tesseract OCR |
| Image Processing | Pillow |
| Document Processing | PyPDF |
| Audio Processing | PyAV |
| Decision Intelligence | Weighted scoring, heuristic optimization |
| Deployment | GitHub, Render |

## System Architecture

```text
Evidence Collection
        |
        v
Multimodal Processing
  |-- Image Analysis
  |-- OCR
  |-- Speech Recognition
  |-- PDF Extraction
        |
        v
Evidence Intelligence Engine
  |-- Gap Detection
  |-- Contradiction Detection
  |-- Evidence Debt Scoring
        |
        v
Gap Navigator
        |
        v
Human Verification and Review
        |
        v
Knowledge Graph and Reports
```

## Evidence Debt

GAPLOOM calculates evidence debt using weighted unresolved requirements.

```text
Evidence Debt (%) =
(Uncovered Requirement Weight / Total Requirement Weight) × 100
```

Higher evidence debt indicates a greater amount of unresolved inspection information.

## Project Structure

```text
GAPLOOM/
├── app.py
├── intelligence.py
├── speech.py
├── index.html
├── enhancements.js
├── graph.js
├── evaluation.py
├── evaluation_media.py
├── create_demo_assets.py
├── test_core.py
├── test_http.py
├── demo_assets/
├── evaluation_assets/
├── tessdata/
├── requirements-optional.txt
├── Procfile
├── .env.example
├── .gitignore
└── README.md
```

## Local Installation

### Clone the repository

```bash
git clone https://github.com/Malaya-Kumar-Dhal/GAPLOOM.git
cd GAPLOOM
```

### Create a virtual environment

```bash
python -m venv .venv
```

### Activate the environment on Windows

```powershell
.venv\Scripts\Activate.ps1
```

### Install optional AI dependencies

```bash
pip install -r requirements-optional.txt
```

Local OCR and speech recognition may also require compatible Tesseract binaries and Whisper model files.

### Start the application

```bash
python app.py
```

Open:

```text
http://127.0.0.1:8765
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Application health |
| GET | /api/packs | Available task packs |
| POST | /api/packs | Import task pack |
| GET | /api/tasks | Retrieve inspections |
| POST | /api/tasks | Create inspection |
| GET | /api/tasks/{id} | Inspection details |
| POST | /api/tasks/{id}/evidence | Upload evidence |
| POST | /api/tasks/{id}/observations | Record observation |
| POST | /api/tasks/{id}/review | Escalate for review |
| GET | /api/tasks/{id}/dossier | Retrieve inspection dossier |

## Deployment

GAPLOOM can be configured as a Python Web Service on Render.

```text
Build Command: pip install -r requirements-optional.txt
Start Command: python app.py
```

Environment variables:

```text
GAPLOOM_HOST=0.0.0.0
PYTHON_VERSION=3.12.10
```

Cloud availability of local AI models and OCR depends on runtime configuration and resource limits.

## Potential Applications

- Industrial inspections
- Infrastructure maintenance
- Compliance auditing
- Equipment verification
- Field operations
- Quality assurance
- Evidence-based risk assessment

## Limitations

- GAPLOOM is a functional prototype using fictional inspection data.
- AI-generated observations require human verification.
- Evidence prioritization uses transparent heuristics rather than a trained optimization model.
- Cloud deployments may have limited AI processing capabilities.
- Authentication and persistent cloud storage are not currently implemented.
- The system does not provide professional safety certification.

## Future Scope

- Autonomous evidence collection agents
- Advanced multimodal AI integration
- Role-based access control
- Persistent cloud storage
- Enterprise inspection workflows
- Offline-first mobile application
- Predictive risk intelligence

## Developer

**Malaya Kumar Dhal**

GitHub: [Malaya-Kumar-Dhal](https://github.com/Malaya-Kumar-Dhal)

---

**GAPLOOM — Intelligence begins with understanding what is missing.**
