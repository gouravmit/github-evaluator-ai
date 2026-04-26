# GitHub Evaluator

GitHub Evaluator is a full-stack developer assessment system that pulls GitHub repository data, extracts deterministic portfolio signals, runs an LLM-based evaluation, and returns a structured hiring report.

## Architecture

The backend uses a four-stage pipeline:

1. `GitHubDataService` fetches repositories, stars, languages, last-updated timestamps, and README content for the top three repositories.
2. `FeatureExtractor` converts raw GitHub data into structured, non-AI signals such as repository count, average stars, top languages, README coverage, demo presence, and architecture hints.
3. `AIReviewService` sends features plus README excerpts to an LLM with persona-specific guidance.
4. `ScoringEngine` validates the model output, normalizes scores to `0-10`, and falls back safely if the model response is missing or malformed.

The frontend is a React dashboard with a dark SaaS-style interface that lets a recruiter paste a GitHub URL, choose a hiring persona, and inspect the returned report.

## Project Structure

```text
backend/
  app/
    api/
    models/
    services/
frontend/
  src/
    components/
    services/
requirements.txt
.env.example
```

## Backend API

### `POST /evaluate`

Request body:

```json
{
  "username": "octocat",
  "persona": "faang"
}
```

The `username` field accepts either a GitHub username or a GitHub profile URL.

## Local Run Instructions

### 1. Configure environment variables

Create `.env` from `.env.example` and fill in `GEMINI_API_KEY`. The default model is `gemini-2.0-flash`, and the backend can fall back to `gemini-1.5-pro` if the primary model is unavailable. A `GITHUB_API_TOKEN` is optional but recommended to avoid GitHub rate limits.

### 2. Start the backend

If you already have Python installed:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

If you prefer `uv`, you can use:

```bash
uv venv
uv pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

The API will be available at [http://localhost:8000](http://localhost:8000).

### 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

The dashboard will be available at [http://localhost:5173](http://localhost:5173).

## Notes

- The backend owns all GitHub and Gemini API calls so no API keys are exposed in the browser.
- The Gemini evaluation stage is fail-fast: provider errors or invalid JSON responses surface as backend errors instead of silently falling back during development.
- This project uses the modern `google-genai` SDK with the stable `v1` API path to avoid old `v1beta` model-resolution issues.
- README presence is computed from the sampled top repositories used for deeper analysis so the pipeline stays efficient.
