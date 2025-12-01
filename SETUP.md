# 🚀 Hướng dẫn Setup Nhanh

## Bước 1: Cài đặt thư viện
```bash
pip install -r requirements.txt
```

## Bước 2: Lấy API Keys

### 2.1. Gemini API (ĐÃ CÓ)
✅ Bạn đã có: `AIzaSyDsd30AUgtRK2PmMc6eHluwPkPcV0qYOdY`

### 2.2. Foursquare API
1. Truy cập: https://foursquare.com/developers/apps
2. Đăng nhập hoặc tạo tài khoản
3. Click "Create a new app"
4. Điền thông tin:
   - App Name: "Travel Advisor" (hoặc tên bất kỳ)
   - App Description: "Find travel places"
5. Click "Create"
6. Copy **API Key** (dạng: `fsq3...`)

### 2.3. Unsplash API
1. Truy cập: https://unsplash.com/developers
2. Đăng nhập hoặc tạo tài khoản
3. Click "New Application"
4. Chấp nhận điều khoản
5. Điền thông tin:
   - Application name: "Travel Advisor"
   - Description: "Get travel images"
6. Click "Create Application"
7. Copy **Access Key**

## Bước 3: Cấu hình API Keys

### Cách 1: Dùng file .env (KHUYẾN NGHỊ)
```bash
# Tạo file .env
cp .env.example .env
```

Sau đó mở file `.env` và điền:
```env
GEMINI_API_KEY=AIzaSyDsd30AUgtRK2PmMc6eHluwPkPcV0qYOdY
FOURSQUARE_API_KEY=fsq3xxxxxxxxxxxxxxxx
UNSPLASH_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxx
```

### Cách 2: Hardcode (nhanh nhưng không an toàn)
Mở file `travel_advisor.py`, tìm dòng 229-231 và thay:
```python
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDsd30AUgtRK2PmMc6eHluwPkPcV0qYOdY")
FOURSQUARE_API_KEY = os.getenv("FOURSQUARE_API_KEY", "fsq3_YOUR_KEY_HERE")  # Thay ở đây
UNSPLASH_API_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "YOUR_KEY_HERE")  # Thay ở đây
```

## Bước 4: Chạy thử
```bash
python travel_advisor.py
```

Hoặc chạy file example với nhiều ví dụ hơn:
```bash
python example.py
```

## ⚠️ Nếu gặp lỗi

### Lỗi: Module not found
```bash
pip install google-genai requests python-dotenv
```

### Lỗi: API key invalid
- Kiểm tra lại API key đã copy đúng chưa
- Đảm bảo không có khoảng trắng thừa
- Foursquare key phải bắt đầu bằng `fsq3`

### Lỗi: 429 Quota exceeded (Gemini)
- Đổi model sang `gemini-1.5-flash` (đã làm rồi)
- Đợi 1 phút rồi thử lại
- Kiểm tra quota tại: https://ai.dev/usage

### Lỗi: Unsplash rate limit
- Free tier chỉ cho 50 requests/hour
- Đợi 1 tiếng hoặc bỏ qua tính năng lấy ảnh tạm thời

## 🎯 Sử dụng trong code của bạn

```python
from travel_advisor import TravelAdvisor, print_recommendations

# Khởi tạo
advisor = TravelAdvisor(
    gemini_api_key="YOUR_KEY",
    foursquare_api_key="YOUR_KEY",
    unsplash_api_key="YOUR_KEY"
)

# Tìm địa điểm
places = advisor.get_travel_suggestions(
    user_input="Quán café view đẹp",
    location="Ho Chi Minh City, Vietnam"
)

# In kết quả
print_recommendations(places)

# Hoặc tự xử lý
for place in places:
    print(place.name)
    print(place.description)
    print(place.image_url)
```

## 📊 Chi phí API

| API | Free Tier | Đủ cho |
|-----|-----------|--------|
| Gemini | 15 requests/min | ~1000 requests/day |
| Foursquare | 99,000 calls/month | ~3000 requests/day |
| Unsplash | 50 requests/hour | Cần cẩn thận |

## ✅ Checklist

- [ ] Đã cài `pip install -r requirements.txt`
- [ ] Đã có Gemini API key
- [ ] Đã tạo Foursquare API key
- [ ] Đã tạo Unsplash API key
- [ ] Đã cấu hình vào file `.env` hoặc hardcode
- [ ] Chạy thử `python travel_advisor.py` thành công

## 🆘 Cần giúp?

Nếu gặp vấn đề, check:
1. README.md - Hướng dẫn chi tiết
2. example.py - Ví dụ sử dụng
3. travel_advisor.py - Code chính
