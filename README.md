# Travel AI Assistant

A travel recommendation chatbot with an **destination engine** and an **optional AI chat layer**.  
The system works enhances responses with an LLM only if configured.

Built with **FastAPI** (backend) and a lightweight **HTML/CSS/JavaScript** frontend.

## Features

- Filter-based discovery (categories, seasons, climates)
- Guarantees **up to 5 recommendations** by progressively relaxing filters
- Optional AI-generated explanations via OpenRouter
- Simple web UI with chat and filter controls
- REST API for cities, filters, chat, and health checks


## Project Structure

```text
travel_system/
│
├── backend/
│   ├── main.py                 # FastAPI app & API routes
│   ├── city_service.py         # Offline filtering & ranking logic
│   ├── claude_service.py       # OpenRouter LLM integration (optional)
│   ├── train_model.py          # Trains utility scoring model
│   ├── requirements.txt
│   └── models/
│       └── utility_bundle.joblib
│
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js                  # Frontend logic & API calls
│
├── world_cities_labeled.csv    # City dataset
├── coverage_report.py
├── coverage_report.csv
└── Travel_Recommender_Colab.ipynb
```
---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Frontend:** HTML, CSS, Vanilla JavaScript
- **Data:** CSV-based city dataset
- **ML:** scikit-learn (pretrained utility scoring model)
- **Used AI for searching cities:** OpenRouter (Claude 3.5 Sonnet)

## Running Locally

### 1) Backend Setup

```bash
cd travel_system/backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cd ..
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Open in browser:
# http://localhost:8000

```
## Frontend Configuration

The frontend communicates with the backend using the API base URL defined in `app.js`.

File path:

travel_system/frontend/app.js

Make sure the following line is set for local development:

```js
const API_BASE = "http://localhost:8000";
```


## .env File
To enable AI-generated responses, create a .env file in the travel_system/ directory:
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet


## Recommendation Logic
