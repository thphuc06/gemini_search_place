"""Track-Asia API services for geocoding and nearby search."""
import httpx
from typing import Optional, List, Dict
from config import TRACK_ASIA_API_KEY
from services.gemini_service import get_coordinates_from_gemini

# Cache
coordinates_cache: Dict[str, Dict] = {}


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
            
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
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
            return None
            
    except Exception as e:
        print(f"    Error getting place details: {e}")
        return None
