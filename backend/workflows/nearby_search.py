"""Nearby search workflow."""
from models import ChatOutput, PlaceWithImage
from services.gemini_service import get_prices_batch_from_gemini
from services.trackasia_service import search_nearby_places
from services.enrichment_service import get_place_enrichment
from services.weather_service import get_weather_advice
from services.google_maps_scraper_optimized import cleanup_scraper
from utils import calculate_distance


async def process_nearby_search(
    user_message: str,
    user_lat: float,
    user_lon: float,
    radius: int,
    place_type: str
) -> ChatOutput:
    """Workflow cho nearby search: Tìm địa điểm gần → Get details → Get images.
    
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
            places=[],
            itinerary=False
        )
    
    # Step 2: Lấy enrichment + weather cho TẤT CẢ địa điểm trước
    places_data_processed = []
    
    for place in nearby_places[:10]:  # Giới hạn 10 địa điểm
        print(f"\n Processing: {place['name']}")
        
        # Lấy enrichment data (images, phone, website, description, reviews)
        enrichment = await get_place_enrichment(
            place_name=place['name'],
            address=place['address']
        )
        
        # Lấy thông tin thời tiết
        weather_advice = None
        weather_data = await get_weather_advice(
            lat=place['lat'],
            lon=place['lon'],
            place_name=place['name']
        )
        if weather_data:
            weather_advice = weather_data["advice"]
        
        # Tính khoảng cách từ user đến place
        distance = calculate_distance(user_lat, user_lon, place['lat'], place['lon'])
        print(f"    Distance: {distance} km")
        
        # Lưu thông tin đã xử lý
        places_data_processed.append({
            "name": place['name'],
            "address": place['address'],
            "lat": place['lat'],
            "lon": place['lon'],
            "enrichment": enrichment,
            "weather": weather_advice,
            "distance": distance
        })
    
    # Step 3: Batch pricing - Tìm những địa điểm không có giá và gọi Gemini 1 lần
    print(f"\n === BATCH PRICING WITH GEMINI ===")
    places_without_price = []
    for place_data in places_data_processed:
        if not place_data["enrichment"].get("price"):
            places_without_price.append({
                "name": place_data["name"],
                "address": place_data["address"],
                "type": place_type
            })
    
    # Gọi Gemini batch nếu có địa điểm thiếu giá
    gemini_prices = {}
    if places_without_price:
        print(f" Found {len(places_without_price)} places without price, asking Gemini batch...")
        gemini_prices = await get_prices_batch_from_gemini(places_without_price)
    else:
        print(f" All places have price from scraper!")
    
    # Step 4: Build final places list với price đã hoàn thiện
    places_with_images = []
    for place_data in places_data_processed:
        # Lấy price: ưu tiên từ scraper, fallback từ Gemini batch
        price = place_data["enrichment"].get("price")
        if not price:
            price = gemini_prices.get(place_data["name"])
        
        if price:
            print(f" Final price for {place_data['name']}: {price}")
        
        places_with_images.append(PlaceWithImage(
            name=place_data["name"],
            address=place_data["address"],
            lat=place_data["lat"],
            lon=place_data["lon"],
            images=place_data["enrichment"]["images"],
            rating=place_data["enrichment"]["rating"],
            phone=place_data["enrichment"]["phone"],
            website=place_data["enrichment"]["website"],
            description=place_data["enrichment"]["description"],
            reviews=place_data["enrichment"]["reviews"],
            distance=place_data["distance"],
            price=price,  # Dùng price từ scraper hoặc Gemini batch
            weather_advice=place_data["weather"]  # Thêm lời khuyên thời tiết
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
        places=places_with_images,
        itinerary=False  # Nearby search không phải itinerary
    )
