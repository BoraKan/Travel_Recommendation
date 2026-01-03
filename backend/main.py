"""
Travel AI Chatbot - FastAPI Backend (offline-first + optional LLM via OpenRouter)
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
from pathlib import Path

from backend.city_service import get_city_service
from backend.claude_service import get_claude_service, reset_claude_service


app = FastAPI(
    title="Travel AI Chatbot",
    description="Offline-first travel recommendation system + optional LLM explanation via OpenRouter",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_path = Path(__file__).resolve().parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


class FilterOptions(BaseModel):
    categories: List[str]
    seasons: List[str]
    climates: List[str]


class Filters(BaseModel):
    categories: Optional[List[str]] = None
    seasons: Optional[List[str]] = None
    climates: Optional[List[str]] = None


class ChatRequest(BaseModel):
    message: str
    filters: Optional[Filters] = None
    user_preferences: Optional[Dict] = None


class ChatResponse(BaseModel):
    response: str
    recommended_cities: Optional[List[Dict]] = None
    llm_used: Optional[bool] = None
    error: Optional[str] = None


class CityResponse(BaseModel):
    city: str
    country: str
    category: str
    budget: str
    season: str
    climate: str
    popularity: int
    rating: float


@app.get("/")
async def root():
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Travel AI Chatbot API", "docs": "/docs"}


@app.get("/api/filters", response_model=FilterOptions)
async def get_filters():
    city_service = get_city_service()
    options = city_service.get_filter_options()
    return FilterOptions(**options)


def _offline_text(recommended_cities: List[Dict], relaxed_note: Optional[str] = None) -> str:
    lines = []
    lines.append("✅ I picked **5 destinations** based on your filters (offline model).")
    lines.append("")
    lines.append("**Top picks:**")
    for i, c in enumerate(recommended_cities, 1):
        lines.append(
            f"{i}. **{c['city']}, {c['country']}**\n"
            f"   • Type: {c['category']}\n"
            f"   • Best season: {c['season']}\n"
            f"   • Climate: {c['climate']}\n"
            f"   • Budget: {c['budget']}\n"
            f"   • Rating: {c['rating']}"
        )

    lines.append("")
    lines.append("💡 Tip: Select fewer filters if you want more variety.")

    if relaxed_note:
        lines.append("")
        lines.append(f"_Note: {relaxed_note}_")

    return "\n".join(lines)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    city_service = get_city_service()

    categories = request.filters.categories if request.filters else None
    seasons = request.filters.seasons if request.filters else None
    climates = request.filters.climates if request.filters else None

    # 1) Compute strict matches (exact filters)
    strict_cities = city_service.filter_cities(
        categories=categories, seasons=seasons, climates=climates, limit=5
    )
    strict_count = len(strict_cities)

    # 2) Always compute offline recommendations (fill to 5 by relaxing filters)
    recommended_cities = city_service.recommend_5(
        categories=categories, seasons=seasons, climates=climates, limit=5
    )

    print("[CHAT] message:", request.message)
    print("[CHAT] filters:", {"categories": categories, "seasons": seasons, "climates": climates})
    print("[CHAT] strict_count:", strict_count)
    print("[CHAT] recommended_cities_count:", len(recommended_cities))

    if not recommended_cities:
        return ChatResponse(
            response="I couldn't find destinations matching those filters. Try relaxing your filters (choose fewer options).",
            recommended_cities=[],
            llm_used=False,
            error=None,
        )

    # If strict_count < 5, we likely relaxed something to fill to 5
    relaxed_note = None
    if strict_count < 5:
        relaxed_note = (
            "Exact matches were limited, so I included the closest alternatives to reach 5 destinations."
        )

    # LLM context ONLY from the chosen top-5
    city_context = city_service.build_context_from_cities(recommended_cities)

    # LLM rules: prevent hallucination AND prevent re-labeling (warm/cold confusion)
    llm_message = (
        "Rules:\n"
        "1) Use ONLY cities inside [CITIES]. Never invent cities.\n"
        "2) Never say the database is empty unless [CITIES] is (empty).\n"
        "3) Do NOT reinterpret or rename season/climate. Use the exact season/climate shown in [CITIES].\n"
        "4) If the user asks for recommendations (or says 'rec'/'recommend'), give 1 short sentence per city.\n"
        "5) If exact matches were limited, explicitly mention that you included closest alternatives.\n"
        "6) Keep it concise and user-friendly.\n\n"
        f"User message: {request.message}\n"
    )

    if relaxed_note:
        llm_message += f"\nContext note: {relaxed_note}\n"

    try:
        claude_service = get_claude_service()
        ai_response = claude_service.chat(
            message=llm_message,
            city_context=city_context,
            user_preferences=request.user_preferences,
        )
        return ChatResponse(
            response=ai_response,
            recommended_cities=recommended_cities,
            llm_used=True,
            error=None,
        )

    except Exception as e:
        err = repr(e)
        print("[CHAT] LLM ERROR:", err)
        offline = _offline_text(recommended_cities, relaxed_note=relaxed_note)
        offline += "\n\n_LLM is currently unavailable. Showing offline results only._"
        return ChatResponse(
            response=offline,
            recommended_cities=recommended_cities,
            llm_used=False,
            error=err,
        )


@app.post("/api/chat/reset")
async def reset_chat():
    reset_claude_service()
    return {"message": "Conversation reset successfully"}


@app.get("/api/cities", response_model=List[CityResponse])
async def get_cities(
    categories: Optional[str] = None,
    seasons: Optional[str] = None,
    climates: Optional[str] = None,
    limit: int = 10,
):
    city_service = get_city_service()

    # Parse comma-separated values safely (strip)
    cat_list = [x.strip() for x in categories.split(",") if x.strip()] if categories else None
    season_list = [x.strip() for x in seasons.split(",") if x.strip()] if seasons else None
    climate_list = [x.strip() for x in climates.split(",") if x.strip()] if climates else None

    cities = city_service.recommend_5(
        categories=cat_list, seasons=season_list, climates=climate_list, limit=limit
    )
    return [CityResponse(**city) for city in cities]


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Travel AI Chatbot"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
