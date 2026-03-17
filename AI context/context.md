# 🧠 Project Context — Smart Object Counter AI

> This file is the persistent memory for this project.
> Update it as decisions are made, features change, or architecture evolves.

---

## 🎯 What We're Building

A **web app** that lets users upload images and count specific objects using AI.
Simple. Smart. Real-world useful.

Key differentiators:
- **Zero-shot mode**: no training needed — user just names the object
- **Few-shot mode**: user provides example images → system learns to detect that object
- **Safety filter**: automatically blocks military-related content
- **User profiles**: username-only login, personal history, personal trained models

---

## 👤 User System

- **No password** — username only
- If username exists → log in
- If username doesn't exist → create account
- Everything (history, trained models) is tied to the username

---

## 📁 Project Structure

```
Object_Counter_Final/
├── frontend/          → React + Vite + TailwindCSS (Radix UI / shadcn)
├── backend/           → FastAPI (Python)
│   └── app/
│       ├── routes/    → auth, count, train, history
│       ├── services/  → model_pipeline, safety, embedding
│       ├── models/    → SQLAlchemy DB models
│       ├── schemas/   → Pydantic request/response schemas
│       └── db/        → database.py, init_db.py
├── models/            → Downloaded AI model weights (git-ignored)
│   ├── sam/
│   ├── resnet/
│   ├── bert/
│   └── safety/
├── scripts/
│   ├── setup.sh
│   ├── download_models.py
│   └── init_db.py
├── db/                → SQLite database file
└── AI context/
   ├── context.md     → (this file)
   └── plan.md        → implementation roadmap
```

---

## 🖥️ Frontend Stack

**Already bootstrapped via Figma export (`package.json` exists at root)**

| Technology | Version / Notes |
|---|---|
| React | 18.3.1 |
| Vite | 6.3.5 |
| TailwindCSS | 4.1.12 |
| Radix UI | Full suite (accordion, dialog, tabs, etc.) |
| shadcn/ui style | class-variance-authority + clsx + tailwind-merge |
| Lucide React | Icons |
| Motion (Framer) | 12.x — animations |
| React Router | 7.x |
| Recharts | Charts/stats |
| Sonner | Toast notifications |
| React Hook Form | Forms |
| MUI | Supplementary components |

> **Note:** The `package.json` is at the project root (`Object_Counter_Final/`), not inside a `frontend/` subfolder. The frontend IS the root for now.

---

## 🧱 Backend Stack

| Technology | Purpose |
|---|---|
| FastAPI | API framework |
| SQLite | Database (zero setup, great for demo) |
| SQLAlchemy | ORM |
| Pydantic | Schema validation |
| FAISS / cosine similarity | Vector store for embeddings |
| PyTorch | Model inference |

---

## 🤖 AI Pipeline

```
Input Image
   ↓
SAM (Segment Anything Model) → splits image into object regions
   ↓
ResNet → converts each region to a vector embedding
   ↓
BERT → converts object name text to a vector (zero-shot)
   ↓
Similarity matching (zero-shot: text vs region | few-shot: stored embeddings vs region)
   ↓
Count
```

---

## 🔌 API Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/login` | Login or create user by username |
| POST | `/count` | Run object counting on an image |
| POST | `/train` | Train a user model with example images |
| POST | `/correct` | Submit a corrected count |
| GET | `/history/{username}` | Get user's processing history |
| DELETE | `/history/{username}/{record_id}` | Delete one history record for that user |

---

## 🗄️ Database Schema

### Users
```
id | username (unique) | created_at
```

### Models
```
id | user_id | name | embedding_path | created_at
```

### History
```
id | user_id | image_path | object_type | predicted_count | corrected_count | timestamp
```

---

## 🔐 Safety System

- A pre-built dataset of **military object embeddings** (tanks, weapons, armored vehicles) stored at `models/safety/military_embeddings.npy`
- Every incoming image is embedded → compared against military dataset
- If **cosine similarity > threshold** → request is blocked
- Response: `"This object category is not permitted."`

---

## 🖼️ Frontend Pages & Flows

### Pages

| Page | Purpose |
|---|---|
| Welcome / Auth | Username entry → login or create account |
| Dashboard | Stats overview, quick actions, recent activity |
| Count Objects | Upload image, pick mode, see results, correct count |
| Train Model | Upload example images, create user-specific model |
| History | Table of all past detections, filterable |

### Key UI Patterns
- Split-screen layout on Count page (input left / results right)
- Sidebar navigation after login
- Toast notifications (Sonner) for all async actions
- Safety block shown as a modal popup
- Image detail modal from history
- Per-item delete action in History page (with confirmation)

---

## 🔁 Key Flows

```
New User:     Welcome → enter username → Dashboard
Count:        Dashboard → Count page → Upload → Results → Optional correction
Train:        Dashboard → Train page → Upload examples → Train → Use model
Return User:  Welcome → enter username → Dashboard (with existing history + models)
```

---

## 🚀 Setup Flow (for new developers)

```bash
git clone <repo>
cd Object_Counter_Final
bash scripts/setup.sh         # creates venv, installs deps, inits DB, downloads models
uvicorn app.main:app --reload  # start backend
npm install && npm run dev     # start frontend
```

---

## ⚠️ Key Decisions & Rules

1. **Models are NOT committed to git** — downloaded by setup script only
2. **SQLite** for simplicity during dev; can swap to PostgreSQL later
3. **No passwords** — username-only auth, stored plainly
4. **Frontend is at project root** (not in `/frontend` subfolder) — this may change
5. **Military content is blocked at the pipeline level**, not at the UI level

---

## 📌 Current Status

- [x] Project directory wiped clean (fresh start)
- [x] `package.json` exists (Figma-exported React + Vite + Tailwind + Radix stack)
- [x] Frontend source code created (`src/` with pages, routes, services)
- [x] Backend scaffolded (FastAPI routes/services/schemas/db)
- [x] Setup/download/verify scripts created
- [x] `.gitignore` + `.gitkeep` placeholders configured
- [ ] Full model download + verification status depends on local setup run completion
- [ ] Manual end-to-end testing currently in progress

---

## 🗺️ Next Steps (ordered priority)

1. Complete local setup run (`setup.bat`/`setup.sh`) including model verification
2. Start backend + frontend servers for manual end-to-end testing
3. Validate key flows: auth, zero-shot count, safety block, training, history, correction
4. Record any runtime gaps and harden thresholds/model behavior
