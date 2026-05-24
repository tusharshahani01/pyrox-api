import os
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import pyrox

app = FastAPI(title="Pyrox API", version="1.0.0")

# Enable CORS for all origins (required for browser-based clients like Lovable)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = pyrox.Client()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/races")
def list_races():
    try:
        races = client.list_races()
        # Normalize to list of dicts with expected fields
        result = []
        for r in races:
            if isinstance(r, dict):
                result.append({
                    "season": r.get("season"),
                    "location": r.get("location"),
                    "year": r.get("year"),
                })
            else:
                result.append({
                    "season": getattr(r, "season", None),
                    "location": getattr(r, "location", None),
                    "year": getattr(r, "year", None),
                })
        return result
    except Exception as e:
        _handle_exception(e)


@app.get("/seasons")
def list_seasons():
    try:
        seasons = client.list_seasons()
        return seasons
    except Exception as e:
        _handle_exception(e)


@app.get("/locations")
def list_locations(season: str = Query(..., description="Season identifier")):
    try:
        locations = client.list_locations(season=season)
        return locations
    except Exception as e:
        _handle_exception(e)


@app.get("/race")
def get_race(
    season: str = Query(...),
    location: str = Query(...),
    gender: str = Query(None),
    division: str = Query(None),
):
    try:
        df = client.get_race(season, location, gender=gender, division=division)
        return df.to_dict(orient="records")
    except Exception as e:
        _handle_exception(e)


@app.get("/athlete")
def get_athlete(
    season: str = Query(...),
    location: str = Query(...),
    name: str = Query(...),
    gender: str = Query(None),
    division: str = Query(None),
):
    try:
        df = client.get_athlete_in_race(
            season,
            location,
            athlete_name=name,
            gender=gender,
            division=division,
        )
        return df.to_dict(orient="records")
    except Exception as e:
        _handle_exception(e)


def _handle_exception(exc: Exception):
    """Centralised error handler — re-raises as HTTPException."""
    exc_type = type(exc).__name__
    if exc_type == "RaceNotFound" or (
        hasattr(exc, "__class__") and "RaceNotFound" in exc_type
    ):
        suggestions = getattr(exc, "suggestions", [])
        raise HTTPException(
            status_code=404,
            detail={"error": "race_not_found", "suggestions": suggestions},
        )
    raise HTTPException(status_code=500, detail={"error": str(exc)})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
