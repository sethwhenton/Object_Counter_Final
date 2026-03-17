# 🚀 Smart Object Counter — Full Implementation Plan

> **Last updated:** 2026-03-17
> Reference `AI context/context.md` for architecture overview.

---

## 📊 Current State

| Layer | Status | Notes |
|---|---|---|
| Frontend (React + Vite + TW) | ✅ **DONE** | All 5 pages fully built. Routes, auth service, AI service all exist. |
| Frontend ↔ Backend wiring | ✅ **DONE** | `auth.ts` and `ai.ts` call FastAPI via axios client. |
| Backend (FastAPI) | ✅ **DONE** | App, routes, schemas, and services are scaffolded and wired. |
| Database (SQLite) | ✅ **DONE** | SQLAlchemy models + init script + `db/app.db` path configured. |
| AI pipeline (SAM + ResNet + BERT) | ✅ **DONE** | Implemented with SAM fallback behavior and similarity-based counting. |
| Safety filter (military embeddings) | ✅ **DONE** | Backend safety service blocks restricted content using embedding similarity. |
| Setup scripts | ✅ **DONE** | `setup.bat` and `setup.sh` plus model download/verify scripts exist. |
| Git setup (.gitignore, model placeholders) | ✅ **DONE** | Ignore rules and `.gitkeep` placeholders are in place. |

---

## 🗂️ Final Repo Structure (Target)

```
Object_Counter_Final/
│
├── src/                        ← Frontend (React, already done)
│   ├── app/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   │   ├── auth.ts         ← will point to backend
│   │   │   ├── ai.ts           ← will point to backend
│   │   │   └── api.ts          ← NEW: base axios client
│   │   └── routes.tsx
│   ├── styles/
│   └── main.tsx
│
├── backend/
│   ├── app/
│   │   ├── main.py             ← FastAPI entry point
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── count.py
│   │   │   ├── train.py
│   │   │   ├── correct.py
│   │   │   └── history.py
│   │   ├── services/
│   │   │   ├── pipeline.py     ← SAM → ResNet → BERT → count
│   │   │   ├── safety.py       ← military embedding filter
│   │   │   └── embeddings.py   ← feature extraction utils
│   │   ├── db/
│   │   │   ├── database.py     ← SQLAlchemy engine + session
│   │   │   ├── models.py       ← User, Model, History ORM models
│   │   │   └── init_db.py      ← creates tables
│   │   └── schemas/
│   │       ├── auth.py
│   │       ├── count.py
│   │       └── history.py
│   ├── requirements.txt
│   └── uploads/                ← temp image storage (gitignored)
│
├── models/                     ← AI weights (gitignored)
│   ├── sam/
│   ├── resnet/
│   ├── bert/
│   ├── safety/
│   └── .gitkeep
│
├── scripts/
│   ├── setup.bat               ← Windows one-command setup
│   ├── setup.sh                ← Unix one-command setup
│   ├── download_models.py      ← downloads + verifies all model weights
│   └── verify_models.py        ← checks all models are present + loadable
│
├── db/                         ← SQLite DB file (gitignored)
│   └── .gitkeep
│
├── .gitignore
├── AI context/
│   ├── context.md
│   └── plan.md                 ← this file
├── README.md
├── index.html
├── package.json
├── vite.config.ts
└── postcss.config.mjs
```

---

## 📋 Implementation Phases

---

### Phase 1 — Git & Project Scaffolding

**Goal:** Clean repo that anyone can clone and get running.

#### 1.1 `.gitignore`
Ignore generated/large files:
```
models/*
!models/.gitkeep
db/*.db
backend/uploads/*
!backend/uploads/.gitkeep
__pycache__/
*.pyc
venv/
.env
node_modules/
dist/
```

#### 1.2 `README.md`
Covers:
- Project overview
- Requirements (Python 3.10+, Node 18+)
- One-command setup
- How to run (backend + frontend)
- Model verification

---

### Phase 2 — Backend: FastAPI App

**Stack:** FastAPI + SQLite + SQLAlchemy + PyTorch

#### 2.1 `backend/app/main.py`
- Mounts all routers
- Adds CORS middleware (allow `http://localhost:5173`)
- Serves `uploads/` as static files

#### 2.2 Database (`backend/app/db/`)

`database.py`
```python
SQLALCHEMY_DATABASE_URL = "sqlite:///./db/app.db"
engine = create_engine(...)
SessionLocal = sessionmaker(...)
Base = declarative_base()
```

`models.py` — 3 tables:
```
User:    id, username (unique), created_at
Model:   id, user_id (FK), name, embedding_path, created_at
History: id, user_id (FK), image_path, object_type,
         predicted_count, corrected_count, timestamp
```

`init_db.py`
```python
Base.metadata.create_all(bind=engine)
```

#### 2.3 Schemas (`backend/app/schemas/`)

Pydantic models for request/response validation:
- `auth.py`: `LoginRequest { username }`, `UserResponse { username, created_at, stats }`
- `count.py`: `CountRequest`, `CountResponse { count, confidence, is_restricted }`
- `history.py`: `HistoryItem`, `HistoryResponse`

#### 2.4 Routes (`backend/app/routes/`)

| File | Endpoint | Description |
|---|---|---|
| `auth.py` | `POST /auth/login` | Login or auto-create user |
| `count.py` | `POST /count` | Upload + analyze image |
| `train.py` | `POST /train` | Train user model from example images |
| `correct.py` | `POST /correct` | Submit corrected count |
| `history.py` | `GET /history/{username}` | Fetch user's history |

---

### Phase 3 — AI Pipeline

**Model choices (download-friendly, no API keys):**

| Model | Purpose | Source |
|---|---|---|
| SAM (ViT-B) | Image segmentation into regions | Meta / PyTorch Hub |
| ResNet-50 | Region → embedding vector | torchvision |
| BERT (bert-base-uncased) | Text → embedding vector | HuggingFace |
| Safety embeddings | Pre-built military similarity store | Built during setup |

#### 3.1 `backend/app/services/embeddings.py`
- `extract_image_embedding(image_path) → np.array`
- `extract_text_embedding(text) → np.array`
- `cosine_similarity(a, b) → float`

#### 3.2 `backend/app/services/safety.py`
- Loads `models/safety/military_embeddings.npy` at startup
- `is_military_content(image_path, threshold=0.45) → bool`
- Military concept list: `["tank", "rifle", "bomb", "soldier", "warship", "fighter jet", "grenade", "missile", "armored vehicle"]`
- Safety embeddings are text embeddings of these concepts (BERT), stored as a NumPy array (`.npy`)

#### 3.3 `backend/app/services/pipeline.py`
```
Zero-shot:
  1. Safety check (block if military)
  2. SAM → segment image into N regions
  3. ResNet → embed each region
  4. BERT → embed object name text
  5. Cosine similarity: regions vs text
  6. Count regions above similarity threshold

Few-shot:
  1. Safety check
  2. SAM → regions
  3. ResNet → embed regions
  4. Load user model embeddings from DB path
  5. Cosine similarity: regions vs stored embeddings
  6. Count matches
```

---

### Phase 4 — Scripts

#### 4.1 `scripts/download_models.py`
Downloads model weights to `models/` folder:
- SAM ViT-B checkpoint from Meta (direct URL)
- ResNet-50 via torchvision (auto-downloads)
- BERT via HuggingFace `transformers` (auto-downloads to `models/bert/`)
- Builds and saves `models/safety/military_embeddings.npy`

Shows progress bar (tqdm), verifies file sizes.

#### 4.2 `scripts/verify_models.py`
Checks:
- All expected model files are present
- Can load each model without error
- Prints: ✅ / ❌ for each model

```bash
python scripts/verify_models.py
```

Expected output:
```
✅ SAM checkpoint found and loadable
✅ ResNet-50 loaded
✅ BERT tokenizer + model loaded
✅ Safety embeddings found (9 concepts)
All models ready!
```

#### 4.3 `scripts/setup.sh` (Unix) + `scripts/setup.bat` (Windows)

Both scripts do:
1. Create Python venv (`venv/`)
2. `pip install -r backend/requirements.txt`
3. Create `db/` and `backend/uploads/` directories
4. Run `scripts/download_models.py`
5. Run `backend/app/db/init_db.py` (creates SQLite tables)
6. Run `scripts/verify_models.py`
7. `npm install` (frontend deps)
8. Print success message with run instructions

#### 4.4 `backend/requirements.txt`
```
fastapi
uvicorn[standard]
sqlalchemy
python-multipart
torch
torchvision
transformers
segment-anything
numpy
scipy
Pillow
tqdm
```

---

### Phase 5 — Connect Frontend to Backend

The frontend services currently use `localStorage` and mocked responses.
We will update them to call the real FastAPI backend.

#### 5.1 `src/app/services/api.ts` (NEW)
Base axios instance:
```ts
import axios from 'axios';
const api = axios.create({ baseURL: 'http://localhost:8000' });
export default api;
```

#### 5.2 `src/app/services/auth.ts` (UPDATE)
Replace localStorage user CRUD with:
- `POST /auth/login` → returns user object
- Store only `currentUser` (username) in localStorage for session

#### 5.3 `src/app/services/ai.ts` (UPDATE)
Replace mocked AI responses with:
- `POST /count` — FormData with image + mode + object_name
- `POST /train` — FormData with images[] + model_name
- `POST /correct` — JSON body
- `GET /history/{username}` — returns history array

#### 5.4 Add `axios` to frontend deps
```bash
npm install axios
```

---

### Phase 6 — Verification & Testing

#### Manual Tests (Run Locally)

After setup, start both servers:

```bash
# Terminal 1 — Backend
cd backend
../venv/Scripts/activate  # Windows
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
npm run dev
# Opens at http://localhost:5173
```

Then test each flow:

| Test | Steps | Expected |
|---|---|---|
| **Auth** | Open app → enter new username → Continue | Redirected to Dashboard |
| **Auth return** | Refresh → enter same username | Same dashboard, history preserved |
| **Zero-shot count** | Upload any photo → enter "person" → Analyze | Returns count + confidence |
| **Safety block** | Upload photo → enter "tank" → Analyze | Restricted Content modal appears |
| **Few-shot train** | Go to Train page → upload 3 images → name "apple" → Train | "Model ready!" toast |
| **Few-shot count** | Count page → switch to Few-shot → select "apple" model → Analyze | Returns count |
| **Correction** | After count result → enter different number → Save | Correction saved toast |
| **History** | Visit History page | Shows all past counts with correct data |
| **Model verify** | Run `python scripts/verify_models.py` | All 4 checks pass |

#### API Tests (curl)
```bash
# Login
curl -X POST http://localhost:8000/auth/login -H "Content-Type: application/json" -d '{"username":"testuser"}'

# History
curl http://localhost:8000/history/testuser

# Count (zero-shot)
curl -X POST http://localhost:8000/count \
  -F "image=@test.jpg" \
  -F "mode=zero-shot" \
  -F "object_name=apple" \
  -F "username=testuser"
```

---

## ⚡ One-Command Dev Start (After Setup)

```bash
# Windows (2 separate terminals)
venv\Scripts\activate && cd backend && uvicorn app.main:app --reload
npm run dev
```

---

## 🔑 Key Engineering Decisions

| Decision | Reason |
|---|---|
| SQLite (not PostgreSQL) | Zero config, perfect for local dev |
| BERT text embeddings for safety | No API key needed, fast, runs offline |
| SAM ViT-B (not ViT-H) | Smaller download (~375MB vs 2.4GB), still accurate |
| Frontend stays at repo root | Already bootstrapped by Figma — no need to move |
| Username-only auth | No JWT complexity, simple session via localStorage |
| `models/` gitignored | Keep repo light; setup script downloads on clone |

---

## ✅ Execution Order

```
Phase 1: .gitignore + README
Phase 2: Backend scaffold (FastAPI app, DB, routes)
Phase 3: AI pipeline (embeddings, safety, counting)
Phase 4: Scripts (setup, download, verify)
Phase 5: Frontend wiring (axios + real API calls)
Phase 6: Test + verify end-to-end
```
