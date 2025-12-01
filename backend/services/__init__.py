"""Services package for VietSpot AI."""
from .google_maps_scraper_optimized import get_scraper, cleanup_scraper
from .gemini_service import (
    gemini_answer_and_extract_places,
    get_coordinates_from_gemini,
    detect_nearby_intent,
    detect_place_type_from_message,
    detect_itinerary_intent,
    get_price_from_gemini,
    get_prices_batch_from_gemini
)
from .trackasia_service import (
    get_coordinates_from_trackasia,
    search_nearby_places,
    get_place_details
)
from .enrichment_service import get_place_enrichment
from .weather_service import get_weather_advice

__all__ = [
    # Scraper
    "get_scraper",
    "cleanup_scraper",
    # Gemini
    "gemini_answer_and_extract_places",
    "get_coordinates_from_gemini",
    "detect_nearby_intent",
    "detect_place_type_from_message",
    "detect_itinerary_intent",
    "get_price_from_gemini",
    "get_prices_batch_from_gemini",
    # Track-Asia
    "get_coordinates_from_trackasia",
    "search_nearby_places",
    "get_place_details",
    # Enrichment
    "get_place_enrichment",
    # Weather
    "get_weather_advice",
]
