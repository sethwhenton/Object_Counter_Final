# Smart Object Counter AI

An AI-powered web application that counts objects in images using zero-shot and few-shot learning, with built-in safety filtering for military-related content.

## 🧠 Features

- **Zero-shot mode**: Name any object, AI detects and counts it without training
- **Few-shot mode**: Upload example images to teach the AI your specific object
- **Safety filter**: Automatically blocks military-related content
- **User profiles**: Username-based login, personal history, personal trained models

## 🏗️ Architecture

```
Frontend (React + Vite + TailwindCSS)
        ↓ HTTP (axios)
Backend (FastAPI + SQLite)
        ↓
AI Layer (SAM → ResNet-50 → BERT)
        ↓
Vector similarity → Object count
```

## 📋 Requirements

- Python 3.10+
- Node.js 18+
- ~2GB disk space (model weights)

---

## 🚀 Quick Start (After Cloning)

### One-command startup (setup + run everything)

**Windows**
```bat
scripts\startup.bat
```

**macOS / Linux**
```bash
bash scripts/startup.sh
```

This runs full setup, then launches backend + frontend automatically.

---

### Setup only

### Windows

```bat
scripts\setup.bat
```

### macOS / Linux

```bash
bash scripts/setup.sh
```

This single command will:
1. Create Python virtual environment
2. Install Python dependencies
3. Install Node dependencies
4. Initialize the SQLite database
5. Download all AI model weights (~1.5GB total)
6. Verify all models are loaded correctly
7. Build safety image embeddings from local safety datasets
8. Run rabbit pipeline sanity test

---

## ▶️ Running the App

Open **two terminals**:

**Terminal 1 — Backend**
```bash
# Windows
venv\Scripts\activate
cd backend
uvicorn app.main:app --reload --port 8000

# macOS/Linux
source venv/bin/activate
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend**
```bash
npm run dev
```

Then open: [http://localhost:5173](http://localhost:5173)

---

## ✅ Verify Models

After setup, you can verify all model weights are correct:

```bash
# Windows
venv\Scripts\activate
python scripts/verify_models.py

# macOS/Linux
source venv/bin/activate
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

---

## 📁 Project Structure

```
Object_Counter_Final/
├── src/                    ← Frontend (React + Vite)
│   └── app/
│       ├── pages/          ← Welcome, Dashboard, Count, Train, History
│       ├── components/     ← UI components
│       └── services/       ← API clients (auth, ai)
│
├── backend/
│   └── app/
│       ├── routes/         ← FastAPI endpoints
│       ├── services/       ← AI pipeline, safety, embeddings
│       ├── db/             ← SQLAlchemy models + init
│       └── schemas/        ← Pydantic request/response models
│
├── models/                 ← AI weights (gitignored, downloaded by setup)
├── scripts/                ← setup/startup scripts + model/pipeline utilities
├── db/                     ← SQLite database file (gitignored)
└── AI context/             ← Project AI docs
        ├── context.md
        └── plan.md
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Login or create user |
| POST | `/count` | Upload image + count objects |
| POST | `/train` | Train custom model |
| POST | `/correct` | Submit corrected count |
| GET | `/history/{username}` | Get user history |

---

## 🔐 Safety System

The app maintains a set of military concept embeddings (tanks, weapons, missiles, etc.). Every uploaded image is compared against these embeddings using cosine similarity. If similarity exceeds the threshold, the request is blocked with:

> "This object category is not permitted."

---

## 🔮 Future Improvements

- Switch SQLite → PostgreSQL for production
- Add JWT authentication
- Docker deployment
- GPU support for faster inference
- Model versioning
