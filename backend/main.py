"""VietSpot AI - Main FastAPI Application."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import ChatInput, ChatOutput, NearbyInput
from services.gemini_service import detect_nearby_intent, detect_place_type_from_message
from workflows.normal_chat import process_normal_chat
from workflows.nearby_search import process_nearby_search

# Initialize FastAPI app
app = FastAPI(title="VietSpot AI - New Algorithm", version="1.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "VietSpot AI - New Algorithm API",
        "version": "1.0",
        "workflow": "User Prompt → Gemini Response → Track-Asia Geocoding → Google Maps Scraping"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatOutput)
async def chat_endpoint(input_data: ChatInput):
    """Main chat endpoint - Tự động phát hiện nearby search hoặc normal chat.
    
    Request:
        - message: Câu hỏi của user
        - user_lat, user_lon: Tọa độ user (optional, cần cho nearby search)
    
    Examples:
        - "cho tôi các quán cà phê gần tôi 2km" + tọa độ → Nearby search
        - "giới thiệu về Chùa Một Cột" → Normal chat
    """
    try:
        print(f"\n === SMART WORKFLOW ===")
        print(f" User message: {input_data.message}")
        if input_data.user_lat and input_data.user_lon:
            print(f" User location: ({input_data.user_lat}, {input_data.user_lon})")
        
        # STEP 0: Phát hiện nearby intent (nếu có tọa độ user)
        if input_data.user_lat and input_data.user_lon:
            print(f"\n STEP 0: Detecting nearby search intent...")
            intent = await detect_nearby_intent(input_data.message)
            
            if intent.get("is_nearby_search"):
                print(f"    Nearby search detected! Using nearby workflow...")
                # Chuyển sang nearby search workflow
                return await process_nearby_search(
                    user_message=input_data.message,
                    user_lat=input_data.user_lat,
                    user_lon=input_data.user_lon,
                    radius=intent.get("radius", 2000),
                    place_type=intent.get("place_type", "")
                )
        
        # Normal chat workflow
        return await process_normal_chat(
            user_message=input_data.message,
            user_lat=input_data.user_lat,
            user_lon=input_data.user_lon
        )
        
    except Exception as e:
        print(f" Error in chat_endpoint: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/nearby", response_model=ChatOutput)
async def nearby_endpoint(input_data: NearbyInput):
    """[DEPRECATED] Endpoint riêng cho nearby search - Nên dùng /chat thay thế.
    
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
