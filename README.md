# PROJECT UNKNOWN

**Autonomous Intelligence Ecosystem** — Windows + Android, local-first with optional cloud capacity.

> Phase 1 is a foundation scaffold. It does not claim general intelligence, self-modification, or unrestricted autonomy. It provides the API, local event journal, policy gate, and CI baseline on which later capabilities can be built and tested.

## Architecture
- **Core API:** Python 3.12+, FastAPI
- **Local persistence:** SQLite
- **Cloud persistence:** PostgreSQL (development service; cloud sync comes later)
- **Local AI:** optional model runtime on the Windows host
- **Clients:** Windows desktop and Android companion (later phases)
- **Safety:** least-privilege workers, sandboxed execution, approval gates, audit events

## Phase 1 quick start (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
uvicorn unknown_core.main:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765/health and http://127.0.0.1:8765/docs.

Run tests:
```powershell
pytest
```

Optional local PostgreSQL:
```powershell
docker compose up -d postgres
```

## Current status
- [x] Repository and Phase 1 foundation scaffold
- [x] Health endpoint and local event journal
- [x] Conservative action policy gate
- [x] Automated Python test workflow
- [ ] Execute CI and confirm green
- [ ] Agent registry and orchestration
- [ ] Sandboxed creator/lab worker
- [ ] Windows control center
- [ ] Android companion
- [ ] Encrypted hybrid sync

## Safety boundary
UNKNOWN may autonomously plan, analyze, and run experiments inside explicitly provisioned sandboxes. External communications, purchases, account changes, deletion, publishing, deployments, privileged OS changes, and access to sensitive data require explicit authorization. Model-generated code is untrusted until tested and reviewed.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/ROADMAP.md](docs/ROADMAP.md).


### UNKNOWN LAB
Stored creator drafts can be checked using non-executing static validators. See [UNKNOWN LAB](docs/LAB.md). Source code is parsed, never run.
