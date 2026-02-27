# QuantBuilder — Frontend

> **Do not run `npm run dev` directly from this folder.** The frontend requires the backend to be running first. Use the root-level start scripts instead.

---

## How to Start the Full Application

From the **root** `Quantbuilder/` folder:

**Windows (recommended):**
```
Double-click start.bat
```
Or from a terminal at the root:
```cmd
start.bat
```

**Mac/Linux:**
```bash
bash start.sh
```

This starts both services:
| Service | URL |
|---|---|
| Frontend (Next.js) | http://localhost:3000 |
| Backend (FastAPI) | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |

---

## First-Time Setup

1. Copy `backend/.env.example` to `backend/.env`
2. Add your Alpaca paper API keys to `backend/.env`
3. Run `start.bat` from the root folder
4. Open http://localhost:3000/settings and click **Test Connection**

---

## Running Frontend Only (for UI development)

If the backend is already running separately, you can run just the frontend:

```cmd
cd frontend
npm install
npm run dev
```

The frontend will connect to `http://localhost:8000` by default (configured in `.env.local`).

---

## Tech Stack

- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- shadcn/ui
- Recharts
- Zustand
