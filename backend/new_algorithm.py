from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from google import genai
from dotenv import load_dotenv
import os
import httpx
import json
import re
from services.google_maps_scraper_optimized import get_scraper, cleanup_scraper

load_dotenv()

# Configuration
AI_MODEL = "gemini-2.5-flash"
TRACK_ASIA_API_KEY = os.getenv("TRACK_ASIA_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GOOGLE_CSE_API_KEY = os.getenv("GOOGLE_CSE_API_KEY", "")
GOOGLE_CSE_CX = os.getenv("GOOGLE_CSE_CX", "")  # Custom Search Engine ID

if not GEMINI_API_KEY:
    raise ValueError("Thiếu GEMINI_API_KEY!")

# Initialize clients
app = FastAPI(title="VietSpot AI - New Algorithm", version="1.0")
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cache
coordinates_cache: Dict[str, Dict] = {}
images_cache: Dict[str, List[str]] = {}


# Models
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


class NearbyInput(BaseModel):
    lat: float
    lon: float
    radius: int = 2000  # mặc định 2km
    message: Optional[str] = None  # Message để Gemini phân tích loại địa điểm
    place_type: Optional[str] = None  # Hoặc chỉ định cứng place_type


class ChatOutput(BaseModel):
    response: str
    places: List[PlaceWithImage] = []


# ====================
# UTILITY: Tính khoảng cách giữa 2 điểm
# ====================
import math

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Tính khoảng cách giữa 2 tọa độ sử dụng Haversine formula.
    
    Args:
        lat1, lon1: Tọa độ điểm 1
        lat2, lon2: Tọa độ điểm 2
    
    Returns:
        Khoảng cách tính bằng km (làm tròn 2 chữ số)
    """
    # Bán kính trái đất (km)
    R = 6371.0
    
    # Chuyển độ sang radian
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Hiệu số
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Haversine formula
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distance = R * c
    
    # Làm tròn 2 chữ số thập phân
    return round(distance, 2)


# ====================
# STEP 1: Gemini trả lời prompt và trích xuất địa điểm
# ====================
async def gemini_answer_and_extract_places(user_message: str) -> Dict:
    """Gemini trả lời câu hỏi và trích xuất danh sách địa điểm.
    
    Returns:
        {
            "response": "Câu trả lời của Gemini",
            "places": ["Địa điểm 1", "Địa điểm 2", ...]
        }
    """
    prompt = f"""Bạn là trợ lý du lịch Việt Nam chuyên nghiệp.

CÂU HỎI CỦA NGƯỜI DÙNG:
"{user_message}"

NHIỆM VỤ:
1. Trả lời câu hỏi của người dùng một cách chi tiết, hữu ích
2. Nếu câu hỏi liên quan đến địa điểm du lịch, hãy đề xuất các địa điểm cụ thể

YÊU CẦU QUAN TRỌNG:
- CHỈ giới thiệu các địa điểm TẠI VIỆT NAM
- Nếu người dùng hỏi về địa điểm nước ngoài, hãy lịch sự từ chối và gợi ý các địa điểm tương tự ở Việt Nam
- Trả lời bằng tiếng Việt
- Thân thiện, nhiệt tình
- Đưa ra thông tin hữu ích về địa điểm (nếu có)

Sau khi trả lời, nếu có đề cập đến địa điểm cụ thể TẠI VIỆT NAM, hãy liệt kê chúng kèm địa chỉ CHI TIẾT NHẤT CÓ THỂ trong một JSON block như sau:

```json
{{
  "places": [
    {{"name": "Tên địa điểm 1", "address": "Số nhà/Đường, Phường/Xã, Quận/Huyện, Tỉnh/Thành phố", "type": "loại địa điểm"}},
    {{"name": "Tên địa điểm 2", "address": "Số nhà/Đường, Phường/Xã, Quận/Huyện, Tỉnh/Thành phố", "type": "loại địa điểm"}}
  ]
}}
```

LƯU Ý VẾ ĐỊA CHỈ:
- Cung cấp địa chỉ CỤ THỂ, CHI TIẾT nhất có thể
- Bao gồm: Số nhà (nếu có), Tên đường, Phường/Xã, Quận/Huyện, Tỉnh/Thành phố
- VD TỐT: "01 Công xã Paris, Phường Bến Nghé, Quận 1, TP. Hồ Chí Minh"
- VD TỐT: "Ấp Tân Thạnh, Xã Tân Thủy, Huyện Tam Nông, Tỉnh Đồng Tháp"
- TRÁNH địa chỉ quá chung chung như chỉ ghi "Đồng Tháp" hoặc "Sài Gòn"

LƯU Ý VỀ LOẠI ĐỊA ĐIỂM (type):
- Xác định rõ loại địa điểm để tìm ảnh chính xác hơn
- VD: "nhà hàng", "quán cà phê", "vườn quốc gia", "bảo tàng", "chùa", "nhà thờ", "bãi biển", "núi", "thác nước", "công viên", "chợ", "khu du lịch", "khách sạn", "resort", v.v.

VÍ DỤ:

User: "Gợi ý địa điểm du lịch ở Đồng Tháp"
Response: "Đồng Tháp có nhiều địa điểm du lịch hấp dẫn như:

1. **Vườn Quốc gia Tràm Chim** - khu đất ngập nước nổi tiếng
2. **Làng hoa Sa Đéc** - nơi trồng hoa lớn nhất miền Tây
3. **Chợ nổi Cao Lãnh** - trải nghiệm văn hóa sông nước

Đây đều là những điểm đến không thể bỏ qua khi đến Đồng Tháp!

```json
{{
  "places": [
    {{"name": "Vườn Quốc gia Tràm Chim", "address": "Ấp Tân Thạnh, Xã Tân Thủy, Huyện Tam Nông, Tỉnh Đồng Tháp", "type": "vườn quốc gia"}},
    {{"name": "Làng hoa Sa Đéc", "address": "Thị xã Sa Đéc, Tỉnh Đồng Tháp", "type": "làng hoa"}},
    {{"name": "Chợ nổi Cao Lãnh", "address": "Phường 6, Thành phố Cao Lãnh, Tỉnh Đồng Tháp", "type": "chợ nổi"}}
  ]
}}
```"

Hãy trả lời:"""
    
    try:
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        response_text = response.text.strip()
        
        # Parse JSON nếu có
        places = []
        if '```json' in response_text:
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group(1))
                    places_data = data.get('places', [])
                    # Chuẩn hóa về format {"name": "...", "address": "...", "type": "..."}
                    for place in places_data:
                        if isinstance(place, dict):
                            # Đảm bảo có đủ các field
                            if "type" not in place:
                                place["type"] = ""
                            if "address" not in place:
                                place["address"] = ""
                            places.append(place)
                        elif isinstance(place, str):
                            # Backward compatibility: nếu chỉ có tên
                            places.append({"name": place, "address": "", "type": ""})
                    # Xóa JSON block khỏi response
                    response_text = re.sub(r'```json.*?```', '', response_text, flags=re.DOTALL)
                    response_text = response_text.strip()
                except:
                    pass
        
        print(f" Gemini response generated")
        print(f" Extracted {len(places)} places with addresses")
        
        return {
            "response": response_text,
            "places": places
        }
    except Exception as e:
        print(f" Error in gemini_answer_and_extract_places: {e}")
        return {
            "response": "Xin lỗi, tôi gặp lỗi khi xử lý câu hỏi của bạn.",
            "places": []
        }


# ====================
# STEP 2: Geocoding với Track-Asia API (Text Search V2)
# ====================
async def get_coordinates_from_gemini(place_name: str) -> Optional[Dict]:
    """Fallback: Gemini bổ sung tọa độ khi Track-Asia không tìm được.
    
    Args:
        place_name: Tên địa điểm
    
    Returns:
        {"lat": float, "lon": float} hoặc None
    """
    try:
        prompt = f"""Địa điểm: "{place_name}"

Vui lòng cung cấp tọa độ chính xác (latitude, longitude) của địa điểm này ở Việt Nam.
TRẢ LỜI ĐÚNG ĐỊNH DẠNG JSON:
{{
  "lat": <số thực>,
  "lon": <số thực>
}}

Ví dụ:
{{
  "lat": 10.762622,
  "lon": 106.660172
}}

Chỉ trả JSON, không giải thích thêm:"""
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        response_text = response.text.strip()
        
        # Parse JSON
        json_match = re.search(r'\{[^}]*"lat"[^}]*"lon"[^}]*\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            lat = float(data.get("lat", 0))
            lon = float(data.get("lon", 0))
            
            # Kiểm tra tọa độ trong phạm vi Việt Nam
            if 8.0 <= lat <= 24.0 and 102.0 <= lon <= 110.0:
                print(f"    Gemini fallback: ({lat:.4f}, {lon:.4f})")
                return {"lat": lat, "lon": lon}
        
        print(f"    Gemini không thể xác định tọa độ cho '{place_name}'")
        return None
        
    except Exception as e:
        print(f"    Error in Gemini geocoding: {e}")
        return None


async def get_coordinates_from_trackasia(place_name: str, address: str = "") -> Optional[Dict]:
    """Lấy tọa độ từ Track-Asia Text Search API V2.
    
    Args:
        place_name: Tên địa điểm
        address: Địa chỉ cụ thể (ưu tiên dùng để geocoding)
    
    Returns:
        {
            "name": "...",
            "lat": 10.123,
            "lon": 106.456,
            "address": "..."
        }
    """
    # Ưu tiên dùng địa chỉ nếu có, không thì dùng tên
    search_query = address if address else place_name
    cache_key = search_query.lower().strip()
    
    # Check cache
    if cache_key in coordinates_cache:
        print(f"    Cache hit for '{search_query}'")
        return coordinates_cache[cache_key]
    
    if not TRACK_ASIA_API_KEY:
        print("    TRACK_ASIA_API_KEY not configured")
        return None
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Track-Asia Text Search V2 API
            url = "https://maps.track-asia.com/api/v2/place/textsearch/json"
            params = {
                "key": TRACK_ASIA_API_KEY,
                "query": search_query + ", Vietnam",
                "language": "vi"
            }
            
            print(f"    Geocoding: '{search_query}'")
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Check status
            if data.get("status") == "OK" and data.get("results"):
                result = data["results"][0]  # Lấy kết quả đầu tiên
                
                # Lấy geometry từ result
                geometry = result.get("geometry", {})
                location = geometry.get("location", {})
                
                if location and "lat" in location and "lng" in location:
                    lat = float(location["lat"])
                    lon = float(location["lng"])
                    
                    # Kiểm tra tọa độ có trong phạm vi Việt Nam không
                    # Việt Nam: lat 8-24, lon 102-110
                    if not (8.0 <= lat <= 24.0 and 102.0 <= lon <= 110.0):
                        print(f"    Track-Asia trả về tọa độ ngoài Việt Nam: ({lat:.4f}, {lon:.4f})")
                        # Dùng Gemini fallback
                        gemini_coords = await get_coordinates_from_gemini(place_name)
                        if gemini_coords:
                            coords = {
                                "name": result.get("name", place_name),
                                "lat": gemini_coords["lat"],
                                "lon": gemini_coords["lon"],
                                "address": result.get("formatted_address", "")
                            }
                            coordinates_cache[cache_key] = coords
                            return coords
                        return None
                    
                    coords = {
                        "name": result.get("name", place_name),
                        "lat": lat,
                        "lon": lon,
                        "address": result.get("formatted_address", ""),
                        "place_id": result.get("place_id", "")
                    }
                    
                    # Save to cache
                    coordinates_cache[cache_key] = coords
                    print(f"    Track-Asia V2: {coords['name']} ({coords['lat']:.4f}, {coords['lon']:.4f})")
                    return coords
            
            print(f"    No coordinates found for '{place_name}'")
            print(f"   Status: {data.get('status', 'UNKNOWN')}")
            
            # Dùng Gemini fallback
            gemini_coords = await get_coordinates_from_gemini(place_name)
            if gemini_coords:
                coords = {
                    "name": place_name,
                    "lat": gemini_coords["lat"],
                    "lon": gemini_coords["lon"],
                    "address": ""
                }
                coordinates_cache[cache_key] = coords
                return coords
            
            return None
            
    except httpx.ConnectError as e:
        print(f"    Connection error to Track-Asia: Cannot connect to server")
        # Dùng Gemini fallback
        gemini_coords = await get_coordinates_from_gemini(place_name)
        if gemini_coords:
            coords = {
                "name": place_name,
                "lat": gemini_coords["lat"],
                "lon": gemini_coords["lon"],
                "address": ""
            }
            coordinates_cache[cache_key] = coords
            return coords
        return None
    except httpx.TimeoutException as e:
        print(f"    Timeout error to Track-Asia: Request timed out")
        # Dùng Gemini fallback
        gemini_coords = await get_coordinates_from_gemini(place_name)
        if gemini_coords:
            coords = {
                "name": place_name,
                "lat": gemini_coords["lat"],
                "lon": gemini_coords["lon"],
                "address": ""
            }
            coordinates_cache[cache_key] = coords
            return coords
        return None
    except Exception as e:
        print(f"    Error in Track-Asia Geocoding: {e}")
        # Dùng Gemini fallback
        gemini_coords = await get_coordinates_from_gemini(place_name)
        if gemini_coords:
            coords = {
                "name": place_name,
                "lat": gemini_coords["lat"],
                "lon": gemini_coords["lon"],
                "address": ""
            }
            coordinates_cache[cache_key] = coords
            return coords
        return None


# ====================
# NEARBY SEARCH: Tìm địa điểm gần người dùng
# ====================
async def detect_nearby_intent(message: str) -> Dict:
    """Gemini phát hiện xem user có muốn tìm địa điểm gần không.
    
    Args:
        message: Câu hỏi của người dùng
    
    Returns:
        {
            "is_nearby_search": True/False,
            "radius": 2000 (mét),
            "place_type": "cafe" hoặc ""
        }
    """
    try:
        prompt = f"""Câu hỏi: "{message}"

Phân tích câu hỏi và trả lời theo format JSON:
{{
  "is_nearby_search": true/false,
  "radius": số_mét,
  "place_type": "loại_địa_điểm"
}}

QUY TẮC:
1. is_nearby_search = true NẾU câu hỏi có từ khóa: "gần tôi", "gần đây", "xung quanh", "nearby", "around me", "quanh đây", "lân cận", "trong bán kính"
2. is_nearby_search = false NẾU câu hỏi hỏi về địa điểm CỤ THỂ (tên riêng) hoặc câu hỏi chung
3. radius: Trích xuất từ "2km" → 2000, "500m" → 500, "1.5km" → 1500. Mặc định 2000m nếu không nói rõ
4. place_type: cafe, restaurant, gas_station, hospital, pharmacy, atm, bank, hotel, park, shopping_mall, supermarket, convenience_store, gym, museum, temple, church, hoặc "" (tất cả)

VÍ DỤ:
- "cho tôi các quán cà phê gần tôi 2km" → {{"is_nearby_search": true, "radius": 2000, "place_type": "cafe"}}
- "tìm cây xăng gần đây" → {{"is_nearby_search": true, "radius": 2000, "place_type": "gas_station"}}
- "nhà hàng nào ngon xung quanh đây" → {{"is_nearby_search": true, "radius": 2000, "place_type": "restaurant"}}
- "địa điểm gần tôi trong 5km" → {{"is_nearby_search": true, "radius": 5000, "place_type": ""}}
- "giới thiệu về Chùa Một Cột" → {{"is_nearby_search": false, "radius": 0, "place_type": ""}}
- "Bảo tàng Hồ Chí Minh ở đâu" → {{"is_nearby_search": false, "radius": 0, "place_type": ""}}

TRẢ LỜI BẰNG JSON thuần, KHÔNG thêm markdown:"""
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        response_text = response.text.strip()
        # Remove markdown code blocks nếu có
        if response_text. startswith("```"):
            response_text = response_text.split("\n", 1)[1]
            response_text = response_text.rsplit("```", 1)[0]
        
        result = json.loads(response_text)
        print(f"    Nearby intent: is_nearby={result.get('is_nearby_search')}, radius={result.get('radius')}m, type={result.get('place_type')}")
        return result
        
    except Exception as e:
        print(f"    Error detecting nearby intent: {e}")
        # Fallback: kiểm tra từ khóa đơn giản
        nearby_keywords = ["gần tôi", "gần đây", "xung quanh", "nearby", "around me", "quanh đây", "lân cận"]
        is_nearby = any(keyword in message.lower() for keyword in nearby_keywords)
        return {
            "is_nearby_search": is_nearby,
            "radius": 2000,
            "place_type": ""
        }


async def detect_place_type_from_message(message: str) -> str:
    """Gemini phân tích message để xác định loại địa điểm cần tìm.
    
    Args:
        message: Câu hỏi của người dùng (VD: "quán cafe gần tôi", "cây xăng gần đây")
    
    Returns:
        Place type phù hợp với Track-Asia API (cafe, gas_station, restaurant...)
    """
    try:
        prompt = f"""Câu hỏi: "{message}"

Hãy phân tích câu hỏi và xác định LOẠI ĐỊA ĐIỂM mà người dùng muốn tìm.

DANH SÁCH CÁC LOẠI ĐỊA ĐIỂM HỢP LỆ:
- cafe: quán cà phê
- restaurant: nhà hàng, quán ăn
- gas_station: cây xăng, trạm xăng
- hospital: bệnh viện, phòng khám
- pharmacy: hiệu thuốc, nhà thuốc
- atm: máy ATM, ngân hàng
- bank: ngân hàng
- hotel: khách sạn
- park: công viên
- shopping_mall: trung tâm thương mại
- supermarket: siêu thị
- convenience_store: cửa hàng tiện lợi
- gym: phòng gym
- museum: bảo tàng
- temple: chùa, đền
- church: nhà thờ

Nếu không xác định được rõ loại hoặc người dùng muốn tìm tất cả: trả về "all"

CHỈ TRẢ LỜI MỘT TỪ KHÓA TRONG DANH SÁCH TRÊN, KHÔNG GIẢI THÍCH:"""
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        place_type = response.text.strip().lower()
        print(f"    Detected place type: '{place_type}'")
        
        # Nếu trả về "all" thì để trống
        return "" if place_type == "all" else place_type
        
    except Exception as e:
        print(f"    Error detecting place type: {e}")
        return ""


async def search_nearby_places(lat: float, lon: float, radius: int = 2000, place_type: str = "") -> List[Dict]:
    """Tìm các địa điểm xung quanh tọa độ bằng Track-Asia Nearby Search API.
    
    Args:
        lat: Vĩ độ người dùng
        lon: Kinh độ người dùng
        radius: Bán kính tìm kiếm (mét), mặc định 2000m = 2km
        place_type: Loại địa điểm (cafe, gas_station, restaurant...)
    
    Returns:
        List các địa điểm với thông tin chi tiết
    """
    if not TRACK_ASIA_API_KEY:
        print("    TRACK_ASIA_API_KEY not configured")
        return []
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Track-Asia Nearby Search API
            url = "https://maps.track-asia.com/api/v2/place/nearbysearch/json"
            params = {
                "key": TRACK_ASIA_API_KEY,
                "location": f"{lat},{lon}",
                "radius": radius,
                "language": "vi"
            }
            
            if place_type:
                params["type"] = place_type
            
            print(f"    Nearby search: lat={lat}, lon={lon}, radius={radius}m, type={place_type}")
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            places = []
            if data.get("status") == "OK" and data.get("results"):
                for result in data["results"]:
                    geometry = result.get("geometry", {})
                    location = geometry.get("location", {})
                    
                    if location and "lat" in location and "lng" in location:
                        place = {
                            "name": result.get("name", ""),
                            "address": result.get("vicinity", ""),
                            "lat": float(location["lat"]),
                            "lon": float(location["lng"]),
                            "place_id": result.get("place_id", ""),
                            "types": result.get("types", [])
                        }
                        places.append(place)
                
                print(f"    Found {len(places)} nearby places")
                return places
            
            print(f"    No nearby places found. Status: {data.get('status')}")
            return []
            
    except Exception as e:
        print(f"    Error in nearby search: {e}")
        return []


async def get_place_details(place_id: str) -> Optional[Dict]:
    """Lấy thông tin chi tiết của địa điểm từ Track-Asia Place Details API V2.
    
     WARNING: Track-Asia hiện tại KHÔNG CÓ DỮ LIỆU rating, reviews, phone, website cho địa điểm Việt Nam.
    API trả về thành công nhưng tất cả fields đều là N/A hoặc rỗng.
    Function này hiện đang bị DISABLED trong workflow.
    
    Args:
        place_id: ID của địa điểm từ nearby search hoặc geocoding
    
    Returns:
        Dict với thông tin chi tiết (thường là None/rỗng vì Track-Asia chưa có data)
    """
    if not TRACK_ASIA_API_KEY:
        return None
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = "https://maps.track-asia.com/api/v2/place/details/json"
            params = {
                "key": TRACK_ASIA_API_KEY,
                "place_id": place_id,
                "language": "vi"
            }
            
            print(f"    Getting place details for place_id: {place_id}")
            print(f"    URL: {url}")
            print(f"    Params: {params}")
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            print(f"    API Status: {data.get('status')}")
            print(f"    Has result: {bool(data.get('result'))}")
            
            if data.get("status") == "OK" and data.get("result"):
                result = data["result"]
                
                # Xử lý reviews
                reviews = []
                if result.get("reviews"):
                    for review in result["reviews"][:5]:  # Lấy tối đa 5 reviews
                        reviews.append({
                            "author": review.get("author_name", "Anonymous"),
                            "rating": review.get("rating"),
                            "text": review.get("text", ""),
                            "time": review.get("relative_time_description", "")
                        })
                
                details = {
                    "name": result.get("name", ""),
                    "address": result.get("formatted_address", ""),
                    "phone": result.get("formatted_phone_number", ""),
                    "website": result.get("website", ""),
                    "rating": result.get("rating"),
                    "user_ratings_total": result.get("user_ratings_total"),
                    "description": result.get("editorial_summary", {}).get("overview", ""),
                    "reviews": reviews if reviews else None,
                    "opening_hours": result.get("opening_hours", {}).get("weekday_text", []),
                    "types": result.get("types", []),
                    "price_level": result.get("price_level")
                }
                
                print(f"    Place details: rating={details['rating']}, reviews={len(reviews)}, phone={bool(details['phone'])}")
                return details
            
            print(f"    Place details not found. Status: {data.get('status')}")
            if data.get('status') != 'OK':
                print(f"    Full response: {data}")
            return None
            
    except Exception as e:
        print(f"    Error getting place details: {e}")
        return None


# ====================
# STEP 3: Lấy thông tin từ Google Maps Scraping
# ====================
async def get_place_enrichment(place_name: str, address: str = "", num_images: int = 3, num_reviews: int = 5) -> Dict:
    """Âm thanh: Lấy images, phone, website, description, reviews từ Google Maps scraping
    
    Args:
        place_name: Tên địa điểm
        address: Địa chỉ (để search chính xác hơn)
        num_images: Số ảnh cần lấy (mặc định 3)
        num_reviews: Số reviews cần lấy (mặc định 5)
    
    Returns:
        Dict với images, phone, website, description, reviews
    """
    try:
        # Lấy scraper singleton
        scraper = get_scraper(headless=True)
        
        # Scrape Google Maps
        result = scraper.scrape_place_info(
            place_name=place_name,
            address=address,
            num_images=num_images,
            num_reviews=num_reviews
        )
        
        return result
        
    except Exception as e:
        print(f"    Error in Google Maps scraping: {e}")
        return {
            "images": [],
            "phone": None,
            "website": None,
            "description": None,
            "reviews": [],
            "rating": None
        }


# ====================
# MAIN WORKFLOW
# ====================
async def process_user_query(user_message: str, user_lat: Optional[float] = None, user_lon: Optional[float] = None) -> ChatOutput:
    """Workflow thông minh: Tự động phát hiện nearby search hoặc normal chat
    
    Args:
        user_message: Câu hỏi của người dùng
        user_lat: Vĩ độ người dùng (optional)
        user_lon: Kinh độ người dùng (optional)
    
    Returns:
        ChatOutput với response và danh sách địa điểm có hình ảnh
    """
    print(f"\n === SMART WORKFLOW ===")
    print(f" User message: {user_message}")
    if user_lat and user_lon:
        print(f" User location: ({user_lat}, {user_lon})")
    
    # STEP 0: Phát hiện nearby intent (nếu có tọa độ user)
    if user_lat and user_lon:
        print(f"\n STEP 0: Detecting nearby search intent...")
        intent = await detect_nearby_intent(user_message)
        
        if intent.get("is_nearby_search"):
            print(f"    Nearby search detected! Using nearby workflow...")
            # Chuyển sang nearby search workflow
            return await process_nearby_search(
                user_message=user_message,
                user_lat=user_lat,
                user_lon=user_lon,
                radius=intent.get("radius", 2000),
                place_type=intent.get("place_type", "")
            )
    
    # STEP 1: Normal workflow - Gemini trả lời và trích xuất địa điểm
    print(f"\n STEP 1: Normal chat workflow - Gemini answer and extract places...")
    gemini_result = await gemini_answer_and_extract_places(user_message)
    response_text = gemini_result["response"]
    places_data = gemini_result["places"]
    
    if not places_data:
        print("    No places extracted")
        return ChatOutput(
            response=response_text,
            places=[]
        )
    
    # STEP 2 & 3: Geocoding + Get Images cho từng địa điểm
    places_with_images = []
    
    for place in places_data:
        # Xử lý cả format dict và string
        if isinstance(place, dict):
            place_name = place.get("name", "")
            place_address = place.get("address", "")
            place_type = place.get("type", "")
        else:
            place_name = place
            place_address = ""
            place_type = ""
        
        print(f"\n Processing: {place_name}")
        if place_address:
            print(f"    Address: {place_address}")
        if place_type:
            print(f"    Type: {place_type}")
        
        # Step 2: Geocoding (ưu tiên dùng địa chỉ)
        print(f"    STEP 2: Geocoding with Track-Asia...")
        coords = await get_coordinates_from_trackasia(place_name, place_address)
        
        if not coords:
            print(f"    No coordinates found, skipping images")
            places_with_images.append(PlaceWithImage(
                name=place_name,
                images=[]
            ))
            continue
        
        # Step 3: Get place details (rating, reviews, phone...)
        # DISABLED: Track-Asia Place Details API không có dữ liệu rating, reviews, phone, website
        # print(f"    STEP 3: Getting place details...")
        place_details = None
        # place_id = coords.get("place_id", "")
        # if place_id:
        #     print(f"    Place ID: {place_id}")
        #     place_details = await get_place_details(place_id)
        # else:
        #     print(f"    No place_id from geocoding, skipping place details")
        
        # Step 4: Get enrichment data (images, phone, website, description, reviews)
        print(f"    STEP 4: Getting place enrichment from Google Maps scraper...")
        enrichment = await get_place_enrichment(
            place_name=place_name,
            address=coords.get("address", "")
        )
        
        # Tính khoảng cách nếu có tọa độ user
        distance = None
        if user_lat and user_lon and coords.get("lat") and coords.get("lon"):
            distance = calculate_distance(user_lat, user_lon, coords["lat"], coords["lon"])
            print(f"    Distance: {distance} km")
        
        places_with_images.append(PlaceWithImage(
            name=place_name,  # Dùng tên từ Gemini extract
            address=coords.get("address"),
            lat=coords["lat"],
            lon=coords["lon"],
            images=enrichment["images"],
            rating=enrichment["rating"],
            phone=enrichment["phone"],
            website=enrichment["website"],
            description=enrichment["description"],
            reviews=enrichment["reviews"],
            distance=distance
        ))
    
    print(f"\n === WORKFLOW COMPLETE ===")
    print(f" Processed {len(places_with_images)} places")
    print(f" Total images: {sum(len(p.images) for p in places_with_images)}")
    
    # Cleanup scraper để giải phóng memory
    cleanup_scraper()
    
    return ChatOutput(
        response=response_text,
        places=places_with_images
    )


async def process_nearby_search(user_message: str, user_lat: float, user_lon: float, radius: int, place_type: str) -> ChatOutput:
    """Workflow cho nearby search: Tìm địa điểm gần → Get details → Get images
    
    Args:
        user_message: Câu hỏi gốc của user
        user_lat: Vĩ độ người dùng
        user_lon: Kinh độ người dùng
        radius: Bán kính tìm kiếm (mét)
        place_type: Loại địa điểm (cafe, restaurant...)
    
    Returns:
        ChatOutput với danh sách địa điểm gần
    """
    print(f"\n === NEARBY SEARCH WORKFLOW ===")
    print(f" Location: ({user_lat}, {user_lon})")
    print(f" Radius: {radius}m")
    print(f" Place type: {place_type or 'all'}")
    
    # Step 1: Tìm địa điểm gần
    nearby_places = await search_nearby_places(
        lat=user_lat,
        lon=user_lon,
        radius=radius,
        place_type=place_type
    )
    
    if not nearby_places:
        return ChatOutput(
            response=f"Không tìm thấy địa điểm nào trong bán kính {radius}m.",
            places=[]
        )
    
    # Step 2: Lấy place details + images cho từng địa điểm
    places_with_images = []
    
    for place in nearby_places[:10]:  # Giới hạn 10 địa điểm
        print(f"\n Processing: {place['name']}")
        
        # Lấy loại địa điểm
        current_place_type = place['types'][0] if place['types'] else ""
        
        # Lấy thông tin chi tiết
        # DISABLED: Track-Asia Place Details API không có dữ liệu rating, reviews, phone
        place_details = None
        # place_id = place.get('place_id', '')
        # if place_id:
        #     print(f"    Place ID: {place_id}")
        #     place_details = await get_place_details(place_id)
        # else:
        #     print(f"    No place_id from nearby search")
        
        # Lấy enrichment data (images, phone, website, description, reviews)
        enrichment = await get_place_enrichment(
            place_name=place['name'],
            address=place['address']
        )
        
        # Tính khoảng cách từ user đến place
        distance = calculate_distance(user_lat, user_lon, place['lat'], place['lon'])
        print(f"    Distance: {distance} km")
        
        places_with_images.append(PlaceWithImage(
            name=place['name'],
            address=place['address'],
            lat=place['lat'],
            lon=place['lon'],
            images=enrichment["images"],
            rating=enrichment["rating"],
            phone=enrichment["phone"],
            website=enrichment["website"],
            description=enrichment["description"],
            reviews=enrichment["reviews"],
            distance=distance
        ))
    
    # Sắp xếp theo khoảng cách gần nhất
    places_with_images.sort(key=lambda p: p.distance if p.distance else float('inf'))
    
    # Tạo response text
    place_type_text = {
        "cafe": "quán cà phê",
        "restaurant": "nhà hàng",
        "gas_station": "cây xăng",
        "hospital": "bệnh viện",
        "pharmacy": "hiệu thuốc",
        "atm": "máy ATM",
        "bank": "ngân hàng",
        "hotel": "khách sạn",
        "park": "công viên",
        "shopping_mall": "trung tâm thương mại",
        "supermarket": "siêu thị",
        "gym": "phòng gym",
        "museum": "bảo tàng",
        "temple": "chùa/đền"
    }.get(place_type, "địa điểm")
    
    response_text = f""" **Tìm thấy {len(nearby_places)} {place_type_text}** trong bán kính {radius}m

Dưới đây là {len(places_with_images)} địa điểm nổi bật (sắp xếp theo khoảng cách):

{chr(10).join([f"{i+1}. **{p.name}**{f' - {p.distance}km' if p.distance else ''}{f' ({p.rating} star)' if p.rating else ''}{f' - {p.address}' if p.address else ''}" for i, p in enumerate(places_with_images)])}
"""
    
    print(f"\n === NEARBY SEARCH COMPLETE ===")
    print(f" Found {len(places_with_images)} places")
    
    # Cleanup scraper để giải phóng memory
    cleanup_scraper()
    
    return ChatOutput(
        response=response_text,
        places=places_with_images
    )


# ====================
# API ENDPOINTS
# ====================
@app.get("/")
async def root():
    return {
        "message": "VietSpot AI - New Algorithm API",
        "workflow": "User Prompt → Gemini Response → Track-Asia Geocoding → Google Custom Search Images"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatOutput)
async def chat_endpoint(input_data: ChatInput):
    """Main chat endpoint - Tự động phát hiện nearby search hoặc normal chat
    
    Request:
        - message: Câu hỏi của user
        - user_lat, user_lon: Tọa độ user (optional, cần cho nearby search)
    
    Examples:
        - "cho tôi các quán cà phê gần tôi 2km" + tọa độ → Nearby search
        - "giới thiệu về Chùa Một Cột" → Normal chat
    """
    try:
        result = await process_user_query(
            user_message=input_data.message,
            user_lat=input_data.user_lat,
            user_lon=input_data.user_lon
        )
        return result
    except Exception as e:
        print(f" Error in chat_endpoint: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/nearby", response_model=ChatOutput)
async def nearby_endpoint(input_data: NearbyInput):
    """[DEPRECATED] Endpoint riêng cho nearby search - Nên dùng /chat thay thế
    
     KHUYẾN NGHỊ: Sử dụng endpoint /chat với user_lat/user_lon thay vì endpoint này.
    Endpoint /chat sẽ tự động phát hiện nearby search intent.
    
    Args:
        lat: Vĩ độ người dùng
        lon: Kinh độ người dùng
        radius: Bán kính tìm kiếm (mét), mặc định 2000m
        message: Message để Gemini tự động phân tích loại địa điểm
        place_type: Hoặc chỉ định cứng loại địa điểm (cafe, restaurant, gas_station...)
    
    Returns:
        Danh sách địa điểm gần với hình ảnh
    
    Migration guide:
        Cũ:  POST /nearby {"lat": 10.7, "lon": 106.6, "radius": 2000, "message": "quán cafe"}
        Mới:  POST /chat {"message": "quán cafe gần tôi 2km", "user_lat": 10.7, "user_lon": 106.6}
    """
    try:
        # Gọi process_nearby_search trực tiếp
        place_type = input_data.place_type or ""
        if not place_type and input_data.message:
            place_type = await detect_place_type_from_message(input_data.message)
        
        return await process_nearby_search(
            user_message=input_data.message or f"Tìm {place_type or 'địa điểm'} gần đây",
            user_lat=input_data.lat,
            user_lon=input_data.lon,
            radius=input_data.radius,
            place_type=place_type
        )
    except Exception as e:
        print(f" Error in nearby_endpoint: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        print(f" Error in nearby_endpoint: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
