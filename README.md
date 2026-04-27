<div align="center">
  <img src="https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=google%20gemini&logoColor=white" alt="Gemini AI">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React">
  <img src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite">

  <h1>🚀 GitHub Evaluator AI</h1>
  <p><b>AI-Powered GitHub Profile Evaluator for Engineering Hiring</b></p>
  
  <p>
    An intelligent, full-stack developer assessment system that extracts deterministic portfolio signals from GitHub, runs a persona-based LLM evaluation using Google Gemini, and returns a structured hiring report.
  </p>
</div>

---

<div align="center">
  <img src="docs/assets/demo_dashboard.png" alt="Dashboard UI" width="800" style="border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
</div>

## ✨ Why GitHub Evaluator?

Evaluating a developer's GitHub profile can be incredibly time-consuming and subjective. **GitHub Evaluator AI** solves this by programmatically extracting hard data (commits, active days, languages, documentation quality) and pairing it with LLM reasoning. 

You can ask the engine to evaluate a candidate based on **specific hiring personas**, such as:
- **`FAANG`** (Emphasizes engineering rigor, architecture, maintainability)
- **`Startup`** (Emphasizes shipping speed, product mindset, breadth)
- **`AI Lab`** (Emphasizes research depth, complex systems thinking)

---

<div align="center">
  <img src="docs/assets/demo_report.png" alt="Evaluation Report UI" width="800" style="border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
</div>

## 🛠️ Architecture & Pipeline

The system operates via a streamlined 4-stage pipeline:

```mermaid
graph TD
    A[Recruiter Input URL] -->|POST /evaluate| B[FastAPI Backend]
    
    subgraph Data Extraction
        B --> C[GitHub Data Service]
        C -->|Raw GitHub Data| D[Feature Extractor]
    end
    
    subgraph AI Evaluation
        D -->|Structured Signals| E[Gemini AI Service]
        E -->|LLM Reasoning| F[Scoring Engine]
    end
    
    F -->|Normalized JSON| G[React Dashboard]
    
    style B fill:#009688,stroke:#fff,stroke-width:2px,color:#fff
    style E fill:#8E75B2,stroke:#fff,stroke-width:2px,color:#fff
    style G fill:#20232A,stroke:#61DAFB,stroke-width:2px,color:#fff
```

1. **`GitHubDataService`**: Fetches raw data (repositories, stars, top languages, timestamps, README excerpts).
2. **`FeatureExtractor`**: Synthesizes structured data (average stars, documentation coverage, architecture hints).
3. **`AIReviewService`**: Dispatches features + README excerpts to Gemini with strict persona instructions.
4. **`ScoringEngine`**: Validates the model output against a strict schema and enforces safe fallbacks.

---

## ⚡ Quick Start

### 1. Configure Environment Variables
Create a `.env` file from `.env.example` in the project root:
```bash
cp .env.example .env
```
Fill in your keys:
- `GEMINI_API_KEY`: Required. Get one from Google AI Studio.
- `GITHUB_API_TOKEN`: Optional but recommended to avoid aggressive rate-limiting.

> **Note:** The backend automatically defaults to `gemini-2.5-flash` with a resilient fallback system using `gemini-2.5-flash-lite` if the primary models are experiencing high demand!

### 2. Start the Backend
The backend uses Python 3.11+ and FastAPI.
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```
*API will run at `http://localhost:8000`*

*(If using Windows PowerShell: `.venv\Scripts\Activate.ps1`)*

### 3. Start the Frontend
The frontend is built with React + Vite for a blazing fast UI.
```bash
cd frontend
npm install
npm run dev
```
*Dashboard will run at `http://localhost:5173`*

---

## 📖 API Reference

### `POST /evaluate`

**Payload:**
```json
{
  "username": "https://github.com/octocat",
  "persona": "startup"
}
```
*(The `username` field smartly accepts either raw usernames or full URLs!)*

**Response schema highlights:**
- `overall_score`: 0-10 numeric rating.
- `verdict`: `HIRE` | `MAYBE` | `NO`.
- `scores`: Individual breakdowns for Activity, Project Quality, Architecture, etc.
- `strengths` / `red_flags` / `improvements`: Actionable insights lists.

---

## 🛡️ Security & Privacy

- **No client-side secrets**: The React frontend acts as a pure presentation layer. All Gemini and GitHub API calls are proxied securely through the backend.
- **Fail-Fast AI**: Invalid LLM JSON outputs are caught and validated strictly, ensuring your UI never breaks due to model hallucinations. 
