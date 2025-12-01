"""Normal chat workflow."""
from typing import Optional
from models import ChatOutput, PlaceWithImage
from services.gemini_service import gemini_answer_and_extract_places, detect_itinerary_intent, get_prices_batch_from_gemini
from services.trackasia_service import get_coordinates_from_trackasia
from services.enrichment_service import get_place_enrichment
from services.weather_service import get_weather_advice
from services.google_maps_scraper_optimized import cleanup_scraper
from utils import calculate_distance


async def process_normal_chat(
    user_message: str,
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None
) -> ChatOutput:
    """Normal chat workflow - Gemini trả lời và extract địa điểm.
    
    Args:
        user_message: Câu hỏi của người dùng
        user_lat: Vĩ độ người dùng (optional)
        user_lon: Kinh độ người dùng (optional)
    
    Returns:
        ChatOutput với response và danh sách địa điểm có hình ảnh
    """
    print(f"\n STEP 1: Normal chat workflow - Gemini answer and extract places...")
    
    # Detect itinerary intent
    is_itinerary = await detect_itinerary_intent(user_message)
    
    gemini_result = await gemini_answer_and_extract_places(user_message)
    response_text = gemini_result["response"]
    places_data = gemini_result["places"]
    
    if not places_data:
        print("    No places extracted")
        return ChatOutput(
            response=response_text,
            places=[],
            itinerary=is_itinerary
        )
    
    # STEP 2 & 3: Geocoding + Enrichment + Weather cho TẤT CẢ địa điểm trước
    places_data_processed = []
    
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
            print(f"    No coordinates found, skipping")
            places_data_processed.append({
                "name": place_name,
                "address": place_address,
                "type": place_type,
                "coords": None,
                "enrichment": None,
                "weather": None,
                "distance": None
            })
            continue
        
        # Step 3: Get enrichment data (images, phone, website, description, reviews)
        print(f"    STEP 3: Getting place enrichment from Google Maps scraper...")
        enrichment = await get_place_enrichment(
            place_name=place_name,
            address=coords.get("address", "")
        )
        
        # Step 4: Lấy thông tin thời tiết và lời khuyên
        weather_advice = None
        if coords.get("lat") and coords.get("lon"):
            print(f"    STEP 4: Getting weather advice...")
            weather_data = await get_weather_advice(
                lat=coords["lat"],
                lon=coords["lon"],
                place_name=place_name
            )
            if weather_data:
                weather_advice = weather_data["advice"]
        
        # Tính khoảng cách nếu có tọa độ user
        distance = None
        if user_lat and user_lon and coords.get("lat") and coords.get("lon"):
            distance = calculate_distance(user_lat, user_lon, coords["lat"], coords["lon"])
            print(f"    Distance: {distance} km")
        
        # Lưu thông tin đã xử lý
        places_data_processed.append({
            "name": place_name,
            "address": coords.get("address", ""),
            "type": place_type,
            "coords": coords,
            "enrichment": enrichment,
            "weather": weather_advice,
            "distance": distance
        })
    
    # STEP 5: Batch pricing - Tìm những địa điểm không có giá và gọi Gemini 1 lần
    print(f"\n === STEP 5: BATCH PRICING WITH GEMINI ===")
    places_without_price = []
    for place_data in places_data_processed:
        if place_data["enrichment"] and not place_data["enrichment"].get("price"):
            places_without_price.append({
                "name": place_data["name"],
                "address": place_data["address"],
                "type": place_data["type"]
            })
    
    # Gọi Gemini batch nếu có địa điểm thiếu giá
    gemini_prices = {}
    if places_without_price:
        print(f" Found {len(places_without_price)} places without price, asking Gemini batch...")
        gemini_prices = await get_prices_batch_from_gemini(places_without_price)
    else:
        print(f" All places have price from scraper!")
    
    # STEP 6: Build final places list với price đã hoàn thiện
    places_with_images = []
    for place_data in places_data_processed:
        # Skip nếu không có coords
        if not place_data["coords"]:
            places_with_images.append(PlaceWithImage(
                name=place_data["name"],
                images=[]
            ))
            continue
        
        # Lấy price: ưu tiên từ scraper, fallback từ Gemini batch
        price = None
        if place_data["enrichment"]:
            price = place_data["enrichment"].get("price")
        
        if not price:
            price = gemini_prices.get(place_data["name"])
        
        if price:
            print(f" Final price for {place_data['name']}: {price}")
        
        places_with_images.append(PlaceWithImage(
            name=place_data["name"],
            address=place_data["address"],
            lat=place_data["coords"]["lat"],
            lon=place_data["coords"]["lon"],
            images=place_data["enrichment"]["images"] if place_data["enrichment"] else [],
            rating=place_data["enrichment"]["rating"] if place_data["enrichment"] else None,
            phone=place_data["enrichment"]["phone"] if place_data["enrichment"] else None,
            website=place_data["enrichment"]["website"] if place_data["enrichment"] else None,
            description=place_data["enrichment"]["description"] if place_data["enrichment"] else None,
            reviews=place_data["enrichment"]["reviews"] if place_data["enrichment"] else None,
            distance=place_data["distance"],
            price=price,
            weather_advice=place_data["weather"]
        ))
    
    print(f"\n === WORKFLOW COMPLETE ===")
    print(f" Processed {len(places_with_images)} places")
    print(f" Total images: {sum(len(p.images) for p in places_with_images)}")
    print(f" Is itinerary: {is_itinerary}")
    
    # Cleanup scraper để giải phóng memory
    cleanup_scraper()
    
    return ChatOutput(
        response=response_text,
        places=places_with_images,
        itinerary=is_itinerary
    )
