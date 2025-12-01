# VietSpot AI - New Algorithm

AI-powered Vietnamese tourism assistant with intelligent place search and enrichment.

## Project Structure

```
backend/
├── .venv/                          # Python virtual environment
├── .cache/                         # Scraping cache (auto-generated)
├── config.py                       # Configuration & API keys
├── models.py                       # Pydantic models
├── utils.py                        # Utility functions
├── main.py                         # Main FastAPI application
├── services/                       # Business logic services
│   ├── __init__.py
│   ├── gemini_service.py          # Gemini AI services
│   ├── trackasia_service.py       # Track-Asia API
│   ├── enrichment_service.py      # Google Maps wrapper
│   └── google_maps_scraper_optimized.py  # Google Maps scraper
├── workflows/                      # High-level workflows
│   ├── __init__.py
│   ├── normal_chat.py             # Normal chat workflow
│   └── nearby_search.py           # Nearby search workflow
└── .env                            # Environment variables (API keys)
```

## Features

- **Smart Chat**: AI-powered conversation about Vietnamese tourism
- **Place Extraction**: Automatically extract places from natural language
- **Geocoding**: Convert place names to coordinates (Track-Asia API)
- **Place Enrichment**: Scrape images, ratings, reviews from Google Maps
- **Nearby Search**: Find places near user location with radius filter
- **Distance Calculation**: Calculate distance from user to places

## Setup

### 1. Install Dependencies

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# or
.venv\Scripts\activate     # Windows

# Install packages
pip install fastapi uvicorn python-dotenv httpx google-genai selenium beautifulsoup4
```

### 2. Configure Environment Variables

Create `.env` file with:

```env
# AI API Key
GEMINI_API_KEY=your_gemini_api_key

# Map API Key
TRACK_ASIA_API_KEY=your_track_asia_api_key

```

### 3. Run Server

```bash
# Linux/Mac
source .venv/bin/activate
python main.py

# Windows
.venv\Scripts\activate
python main.py
```

Server will run at: `http://127.0.0.1:8000`

## API Endpoints

### POST `/chat`

Main endpoint for chat and place search.

**Request:**
```json
{
  "message": "Gợi ý địa điểm du lịch ở Đồng Tháp",
  "user_lat": 10.4574,    // Optional: for distance calculation
  "user_lon": 105.6260    // Optional: for distance calculation
}
```

**Response:**
```json
{
  "response": "AI response text...",
  "places": [
    {
      "name": "Vườn Quốc gia Tràm Chim",
      "address": "Ấp Tân Thạnh, Xã Tân Thủy...",
      "lat": 10.7,
      "lon": 106.6,
      "images": ["https://..."],
      "rating": 4.5,
      "phone": "0277...",
      "website": "http://...",
      "description": "...",
      "reviews": [...],
      "distance": 12.45  // km from user location
    }
  ]
}
```

### POST `/nearby` (Deprecated)

Use `/chat` with nearby keywords instead.

**Request:**
```json
{
  "lat": 10.7758,
  "lon": 106.7017,
  "radius": 2000,
  "message": "quán cafe"
}
```

## Workflow

### Normal Chat Workflow

1. **Gemini AI** analyzes message and extracts places
2. **Track-Asia Geocoding** converts place names to coordinates
3. **Google Maps Scraper** gets images, ratings, reviews
4. **Distance Calculation** (if user location provided)

### Nearby Search Workflow

1. **Detect Intent** - Check if user wants nearby search
2. **Track-Asia Nearby** - Find places within radius
3. **Enrichment** - Scrape details for each place
4. **Sort by Distance** - Return closest places first

## Technologies

- **FastAPI** - Modern Python web framework
- **Google Gemini AI** - Natural language understanding
- **Track-Asia API** - Geocoding & nearby search
- **Selenium** - Google Maps scraping
- **BeautifulSoup** - HTML parsing

## Notes

- Scraping cache is stored in `.cache/` directory
- Chrome/Chromium required for Selenium scraper
- Rate limiting applied to avoid overloading APIs
- All places are Vietnam-only

