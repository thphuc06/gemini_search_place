"""Gemini AI services for place extraction and analysis."""
import json
import re
from typing import Dict, Optional
from google import genai
from config import AI_MODEL, GEMINI_API_KEY

# Initialize Gemini client
gemini_client = genai.Client(api_key=GEMINI_API_KEY)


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
        if response_text.startswith("```"):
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


async def detect_itinerary_intent(message: str) -> bool:
    """Gemini phát hiện xem user có muốn tạo lịch trình du lịch không.
    
    Args:
        message: Câu hỏi của người dùng
    
    Returns:
        True nếu là yêu cầu lịch trình du lịch, False nếu không
    """
    try:
        prompt = f"""Câu hỏi: "{message}"

Phân tích câu hỏi và trả lời TRUE hoặc FALSE:

TRUE nếu câu hỏi yêu cầu:
- Lên lịch trình du lịch
- Lập kế hoạch du lịch
- Gợi ý hành trình
- Tour du lịch nhiều ngày
- Có từ khóa: "lịch trình", "kế hoạch", "tour", "hành trình", "itinerary", "plan", "X ngày Y đêm"

FALSE nếu câu hỏi:
- Chỉ hỏi về 1 địa điểm cụ thể
- Tìm địa điểm gần đây
- Giới thiệu chung về địa phương
- Không đề cập đến việc lên kế hoạch/lịch trình

VÍ DỤ:
- "Lên lịch trình du lịch Đà Lạt 3 ngày 2 đêm" → TRUE
- "Lập kế hoạch du lịch Sapa" → TRUE
- "Gợi ý hành trình du lịch miền Tây" → TRUE
- "Tour Phú Quốc 4 ngày" → TRUE
- "Giới thiệu về Vườn Quốc gia Tràm Chim" → FALSE
- "Quán cafe gần tôi" → FALSE
- "Địa điểm du lịch ở Đồng Tháp" → FALSE

CHỈ TRẢ LỜI: TRUE hoặc FALSE"""
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        result = response.text.strip().upper()
        is_itinerary = result == "TRUE"
        print(f"    Itinerary intent: {is_itinerary}")
        return is_itinerary
        
    except Exception as e:
        print(f"    Error detecting itinerary intent: {e}")
        # Fallback: kiểm tra từ khóa đơn giản
        itinerary_keywords = ["lịch trình", "kế hoạch", "tour", "hành trình", "itinerary", "plan", "ngày", "đêm"]
        return any(keyword in message.lower() for keyword in itinerary_keywords)


async def get_price_from_gemini(place_name: str, address: str = "", place_type: str = "") -> Optional[str]:
    """Sử dụng Gemini để tìm kiếm giá của địa điểm khi scraper không có data.
    
    Args:
        place_name: Tên địa điểm
        address: Địa chỉ của địa điểm (optional)
        place_type: Loại địa điểm (nhà hàng, khách sạn, quán cafe...) (optional)
    
    Returns:
        Chuỗi giá hoặc None
        VD: "50.000đ - 200.000đ", "Từ 100.000đ", "$10 - $30"
    """
    try:
        location_info = place_name
        if address:
            location_info += f", {address}"
        if place_type:
            location_info += f" ({place_type})"
        
        prompt = f"""Bạn là chuyên gia du lịch Việt Nam, có kiến thức sâu rộng về giá cả các địa điểm, dịch vụ.

ĐỊA ĐIỂM: {location_info}

NHIỆM VỤ: Dựa trên kiến thức của bạn, hãy ước tính mức giá/chi phí cho địa điểm này.

YÊU CẦU:
1. Nếu là nhà hàng/quán cafe: cho biết khoảng giá món ăn/đồ uống
2. Nếu là khách sạn/resort: cho biết giá phòng/đêm
3. Nếu là điểm tham quan: cho biết giá vé (nếu có)
4. Nếu là dịch vụ: cho biết giá dịch vụ

FORMAT TRẢ LỜI:
- CHỈ trả về khoảng giá, KHÔNG giải thích
- Format: "XXX.XXXđ - XXX.XXXđ" hoặc "Từ XXX.XXXđ" hoặc "Miễn phí"
- VD: "50.000đ - 200.000đ", "Từ 100.000đ", "150.000đ - 500.000đ/đêm", "20.000đ", "Miễn phí"

LƯU Ý:
- Nếu KHÔNG CÓ thông tin hoặc KHÔNG CHẮC CHẮN: trả về "UNKNOWN"
- Chỉ ước tính dựa trên kiến thức thực tế, KHÔNG bịa đặt
- Ưu tiên độ chính xác hơn là phải có giá

CHỈ TRẢ LỜI: Khoảng giá hoặc "UNKNOWN" """
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        price_text = response.text.strip()
        
        # Kiểm tra nếu Gemini không biết
        if "UNKNOWN" in price_text.upper() or "không" in price_text.lower() or len(price_text) > 100:
            print(f"    Gemini: No price info available")
            return None
        
        print(f"    Gemini found price: {price_text}")
        return price_text
        
    except Exception as e:
        print(f"    Error getting price from Gemini: {e}")
        return None


async def get_prices_batch_from_gemini(places_info: list) -> Dict[str, Optional[str]]:
    """Sử dụng Gemini để tìm kiếm giá cho NHIỀU địa điểm cùng lúc (batch processing).
    
    Args:
        places_info: List of dicts với format:
            [
                {"name": "Tên địa điểm", "address": "Địa chỉ", "type": "loại"},
                ...
            ]
    
    Returns:
        Dict mapping place_name -> price
        {
            "Nhà hàng ABC": "50.000đ - 200.000đ",
            "Khách sạn XYZ": "500.000đ - 1.000.000đ/đêm",
            ...
        }
    """
    if not places_info:
        return {}
    
    try:
        # Tạo danh sách địa điểm cho prompt
        places_list = []
        for i, place in enumerate(places_info, 1):
            location = place.get("name", "")
            if place.get("address"):
                location += f", {place['address']}"
            if place.get("type"):
                location += f" ({place['type']})"
            places_list.append(f"{i}. {location}")
        
        places_text = "\n".join(places_list)
        
        prompt = f"""Bạn là chuyên gia du lịch Việt Nam, có kiến thức sâu rộng về giá cả các địa điểm, dịch vụ.

DANH SÁCH ĐỊA ĐIỂM CẦN TÌM GIÁ:
{places_text}

NHIỆM VỤ: Ước tính mức giá/chi phí cho MỖI địa điểm trong danh sách.

YÊU CẦU:
1. Nếu là nhà hàng/quán cafe: khoảng giá món ăn/đồ uống
2. Nếu là khách sạn/resort: giá phòng/đêm
3. Nếu là điểm tham quan: giá vé (nếu có)
4. Nếu là dịch vụ: giá dịch vụ

FORMAT TRẢ LỜI: Trả về JSON với format:
{{
  "1": "50.000đ - 200.000đ",
  "2": "Từ 100.000đ",
  "3": "Miễn phí",
  "4": "UNKNOWN"
}}

LƯU Ý:
- Mỗi số tương ứng với địa điểm trong danh sách
- CHỈ trả về khoảng giá, KHÔNG giải thích
- Format: "XXX.XXXđ - XXX.XXXđ" hoặc "Từ XXX.XXXđ" hoặc "Miễn phí"
- Nếu KHÔNG CÓ thông tin hoặc KHÔNG CHẮC CHẮN: trả về "UNKNOWN"
- Chỉ ước tính dựa trên kiến thức thực tế, KHÔNG bịa đặt

CHỈ TRẢ LỜI JSON, KHÔNG GIẢI THÍCH THÊM."""
        
        response = gemini_client.models.generate_content(
            model=AI_MODEL,
            contents=prompt
        )
        
        # Parse JSON response
        response_text = response.text.strip()
        
        # Extract JSON từ response (có thể có ```json wrapper)
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        prices_dict = json.loads(response_text)
        
        # Map từ số thứ tự về tên địa điểm
        result = {}
        for i, place in enumerate(places_info, 1):
            place_name = place.get("name", "")
            price = prices_dict.get(str(i), "UNKNOWN")
            
            # Kiểm tra nếu không có giá
            if price == "UNKNOWN" or "không" in price.lower() or len(price) > 100:
                result[place_name] = None
            else:
                result[place_name] = price
                print(f"    Gemini batch price for {place_name}: {price}")
        
        return result
        
    except Exception as e:
        print(f"    Error getting batch prices from Gemini: {e}")
        # Fallback: trả về dict rỗng
        return {place.get("name", ""): None for place in places_info}
