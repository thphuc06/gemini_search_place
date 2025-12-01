"""Configuration settings for VietSpot AI."""
import os
from dotenv import load_dotenv

load_dotenv()

# AI Configuration
AI_MODEL = "gemini-2.5-flash"

# API Keys
TRACK_ASIA_API_KEY = os.getenv("TRACK_ASIA_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GOOGLE_CSE_API_KEY = os.getenv("GOOGLE_CSE_API_KEY", "")
GOOGLE_CSE_CX = os.getenv("GOOGLE_CSE_CX", "")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

if not GEMINI_API_KEY:
    raise ValueError("Thiếu GEMINI_API_KEY!")
