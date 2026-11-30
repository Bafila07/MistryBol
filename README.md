# MistryBol

**Bol kar Job Card & Estimate Banayein.** MistryBol is a voice-first repair desk for independent Indian mechanics, built for the Scaler × Wispr Flow “India Runs on Voice” hackathon, **Livelihoods and Small Business** theme. A mechanic can speak a repair request, hear its estimate, add parts, update pickup status, undo mistakes, and prepare a WhatsApp quote while working at the bay.

## One-command quick start

```bash
git clone https://github.com/Bafila07/MistryBol.git mistrybol
cd mistrybol
docker compose up --build
```

Open **http://localhost:3000**. No `.env` file or API key is needed. The container serves the compiled React UI and FastAPI `/api/*` routes on the same port. SQLite data survives container restarts in the `mistrybol_data` Docker volume.

If the repository is already on your machine, run `docker compose up --build` from its root.

## Try the voice workflow

Tap the large microphone button and speak naturally, or tap any of the four voice chips at the bottom. The chips call the same `/api/voice-command` route and work without microphone hardware.

| Action | Hinglish command |
| --- | --- |
| Create job card | “Ramesh ji ki Shine, brake shoe aur oil badalna hai, estimate saade nau sau” |
| Add a part | “Sharma ji ki Splendor mein 150 ka spark plug aur jod do” |
| Mark ready | “Sharma ji ki Splendor ready hai” |
| Share quote | “Sharma ji ko WhatsApp pe estimate bhej do” |
| Undo | “Undo karo” |
| Disambiguate | Create another Sharma ji job for an Activa, then say “Sharma ji ki gaadi ready hai”; choose the correct vehicle. |

## Local architecture

- Browser Web Speech API recognizes speech with `en-IN` by default and a `hi-IN` language toggle; a 1.5-second pause submits the command. Browser `speechSynthesis` reads back the response with an available `hi-IN` or `en-IN` voice. Voice chips provide the same command flow when the browser cannot use a microphone.
- FastAPI routes commands through a deterministic local Hinglish parser with automotive part aliases, Indian vehicle names, spoken rupee amounts, and customer matching. Hindi script and digits are normalized before parsing. Unrecognized repair descriptions create a Repair / Labor card; confirm the amount before sharing.
- SQLite stores job cards and the last 25 full snapshots for undo. Three sample garage cards appear on a fresh database.
- The optional `SARVAM_API_KEY` and `OPENAI_API_KEY` environment variables only change the cloud enhancer status badge. The local parser remains available with empty keys. `.env.example` documents these variables.

For local development, run the API from `backend/` with `uvicorn main:app --reload --port 8000`, then run `npm install && npm run dev` from `frontend/`. Vite proxies `/api` to port 8000.
