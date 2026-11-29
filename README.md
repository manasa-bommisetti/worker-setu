# Worker Setu (వర్కర్ సేతు)

A voice-first, Telugu-first web app for Andhra Pradesh. A contractor or house-owner speaks
what they need, for example "tomorrow morning in Guntur, three masons and two helpers, 800 rupees a day",
and the app understands it and lists matching daily-wage workers.

Built for the Scaler x Wispr Flow "India Runs on Voice" hackathon (Round 2). Theme: Livelihoods and small business.

## Run it

```
docker compose up --build
```

Open http://localhost:8000 in **Google Chrome** and tap the microphone.
No `.env` file or API keys are needed. `.env.example` lists the only variable (`PORT`).

## How it works

- **Voice input:** the browser's Web Speech API (`te-IN` or `en-IN`). No key needed. Chrome sends the audio to Google for recognition, so an internet connection is required. A typed-text box is the fallback.
- **Understanding:** a rule-based parser (`app/parser.py`) reads Telugu and English: job types, counts, town, day, time of day and daily wage.
- **Matching:** FastAPI (`app/main.py`) matches against a seeded sample list of workers (`app/workers.json`), preferring the same town and then the lowest rate.

## Without Docker

```
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Known limits

Worker data is sample data. The parser covers common construction trades, small numbers and a list of Andhra Pradesh towns. A future version would use a larger speech model for noisy, dialect-heavy speech and a real worker registration flow.
