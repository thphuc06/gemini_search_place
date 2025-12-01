"""Data models for API requests and responses."""
from pydantic import BaseModel
from typing import Optional, List, Dict


class ChatInput(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_lat: Optional[float] = None  # Tọa độ người dùng
    user_lon: Optional[float] = None


class PlaceWithImage(BaseModel):
    name: str
    address: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    images: List[str] = []
    rating: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None
    reviews: Optional[List[Dict]] = None
    distance: Optional[float] = None  # Khoảng cách tính bằng km
    price: Optional[str] = None  # Giá cụ thể của địa điểm (VD: "50.000đ - 200.000đ", "$10 - $30")
    weather_advice: Optional[str] = None  # Lời khuyên về thời tiết


class NearbyInput(BaseModel):
    lat: float
    lon: float
    radius: int = 2000  # mặc định 2km
    message: Optional[str] = None  # Message để Gemini phân tích loại địa điểm
    place_type: Optional[str] = None  # Hoặc chỉ định cứng place_type


class ChatOutput(BaseModel):
    response: str
    places: List[PlaceWithImage] = []
    itinerary: bool = False  # True nếu là lịch trình du lịch
