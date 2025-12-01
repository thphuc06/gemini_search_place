# 🗺️ Travel Advisor Saigon

AI-powered travel recommendation system với **Gemini AI** và **Google Maps Scraping** - Tìm kiếm và gợi ý địa điểm du lịch tại Sài Gòn với thông tin chi tiết và hình ảnh thực tế.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Tính năng nổi bật

- 🤖 **AI Expert**: Gemini AI phân tích nhu cầu và gợi ý 10 địa điểm phù hợp nhất
- 🗺️ **Google Maps Scraping**: Thu thập thông tin thực tế (địa chỉ, rating, reviews, hình ảnh)
- 💾 **Smart Caching**: Lưu cache 7 ngày, tăng tốc độ tìm kiếm
- 📸 **High-Quality Images**: Chọn tự động 2 ảnh có resolution tốt nhất
- 💬 **Real Reviews**: Hiển thị reviews thực từ Google Maps với thời gian cụ thể
- 🎨 **Beautiful UI**: Giao diện Streamlit hiện đại, responsive

## 🎬 Demo

```bash
# Chạy Streamlit app
streamlit run app.py
```

Hoặc chạy command-line:

```bash
python travel_advisor_scrape.py
```

### Ví dụ Output

```
[1] Công viên Bến Bạch Đằng - ⭐⭐⭐⭐⭐ 4.7/5.0 (15,234 reviews)
   📝 Mô tả: Nơi lý tưởng để dạo mát, ngắm sông Sài Gòn
   📍 Địa chỉ: 10B Tôn Đức Thắng, Bến Nghé, Quận 1
   💰 Giá: Miễn phí
   🍽️ Đặc sản: Ngắm cảnh sông Sài Gòn, tượng Trần Hưng Đạo
   📸 Hình ảnh: https://... (408x306 - Best quality)

   === REVIEWS (5 bình luận) ===
   [1] Thai Truong - 5.0/5.0 (03/08/2025)
       "Nice park in a busy area of district 1..."
```

## 🚀 Cài đặt nhanh

### 1. Clone repository

```bash
git clone https://github.com/your-username/travel-advisor-saigon.git
cd travel-advisor-saigon
```

### 2. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

**Dependencies chính:**
- `google-generativeai` - Gemini AI
- `selenium` - Web scraping
- `beautifulsoup4` - HTML parsing
- `streamlit` - Web UI
- `python-dotenv` - Environment variables

### 3. Cài đặt ChromeDriver

**Windows:**
```bash
# Download ChromeDriver từ https://chromedriver.chromium.org/
# Thêm vào PATH hoặc đặt cùng folder với code
```

**Linux/Mac:**
```bash
# Ubuntu/Debian
sudo apt-get install chromium-chromedriver

# Mac
brew install chromedriver
```

### 4. Cấu hình API Keys

Tạo file `.env` từ template:

```bash
cp .env.example .env
```

Sửa file `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

**Lấy Gemini API Key:**
1. Truy cập: https://aistudio.google.com/app/apikey
2. Tạo API key mới (MIỄN PHÍ)
3. Copy và paste vào `.env`

## 📖 Hướng dẫn sử dụng

### Option 1: Streamlit Web App (Khuyến nghị)

```bash
streamlit run app.py
```

Mở browser tại `http://localhost:8501`:
1. Nhập mô tả địa điểm bạn muốn tìm
2. Chọn khu vực (HCM, Hà Nội, Đà Nẵng)
3. Click "Tìm kiếm ngay!"
4. Xem 10 địa điểm gợi ý với đầy đủ thông tin

### Option 2: Command Line

```python
from travel_advisor_scrape import TravelAdvisorScrape, print_recommendations

# Khởi tạo
advisor = TravelAdvisorScrape(
    gemini_api_key="YOUR_API_KEY",
    headless=True  # False để xem browser hoạt động
)

# Tìm kiếm
recommendations = advisor.get_travel_suggestions(
    user_input="Tôi muốn ăn bún bò Huế ngon",
    location="Ho Chi Minh City, Vietnam"
)

# In kết quả
print_recommendations(recommendations)

# Đóng browser
advisor.cleanup()
```

## 🏗️ Kiến trúc hệ thống

```
┌─────────────────┐
│   User Input    │
│ "Quán cafe view │
│      đẹp"       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Gemini AI     │ ◄─── Phân tích & gợi ý 10 địa điểm
│  (2.5 Flash)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Cache Check    │ ◄─── Kiểm tra cache (7 ngày)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Google Maps     │ ◄─── Scrape: address, rating, reviews, images
│   Scraping      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Image Selector  │ ◄─── Chọn 2 ảnh best quality (by resolution)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Streamlit UI   │ ◄─── Hiển thị kết quả đẹp mắt
└─────────────────┘
```

## 🔧 Các file chính

```
.
├── app.py                      # Streamlit web app
├── travel_advisor_scrape.py    # Core logic: Gemini + Scraping
├── requirements.txt            # Python dependencies
├── .env.example               # Template cho API keys
├── .gitignore                 # Git ignore rules
├── .cache/                    # Cache folder (auto-generated)
├── FEATURES.md                # Chi tiết tính năng
├── SETUP_SCRAPE.md           # Hướng dẫn setup scraping
├── SCRAPING_DETAILS.md       # Chi tiết về scraping
└── TROUBLESHOOTING.md        # Hướng dẫn xử lý lỗi
```

## 🎨 Tùy chỉnh

### Thay đổi số lượng địa điểm

Sửa `travel_advisor_scrape.py`:

```python
# Line 427
Hãy gợi ý CHÍNH XÁC 15 địa điểm...  # Thay 10 thành 15
```

### Thay đổi thời gian cache

```python
# Line 521
if datetime.now() - cache_time < timedelta(days=14):  # 14 ngày thay vì 7
```

### Thêm thông tin scraping

Sửa `GoogleMapsScraper.scrape_place_info()` để lấy thêm:
- Menu items
- Popular times
- Parking info
- etc.

## 📊 Hiệu năng

| Metric | Value |
|--------|-------|
| Gemini API calls | 1 lần/query |
| Google Maps scraping | 10 lần (hoặc 0 nếu dùng cache) |
| Thời gian tìm kiếm | ~60s (lần đầu) / ~5s (có cache) |
| Cache duration | 7 ngày |
| Images per place | 2 ảnh (best quality) |
| Reviews per place | 5 reviews |

## ⚠️ Lưu ý quan trọng

### 1. Scraping Ethics
- ✅ Sử dụng cho mục đích học tập, nghiên cứu
- ✅ Có delay giữa các requests
- ❌ Không spam Google Maps
- ❌ Không sử dụng cho mục đích thương mại lớn

### 2. API Limits
- **Gemini Free Tier**: 60 requests/minute
- Nếu vượt quota, chờ vài phút hoặc nâng cấp

### 3. ChromeDriver
- Phải khớp phiên bản Chrome đang dùng
- Nếu lỗi, update Chrome + ChromeDriver

### 4. Cache
- Cache lưu trong `.cache/` folder
- Xóa cache: `rm -rf .cache/`
- Cache giúp tiết kiệm thời gian và tránh bị block

## 🐛 Troubleshooting

### Lỗi "ChromeDriver not found"
```bash
# Download từ: https://chromedriver.chromium.org/
# Thêm vào PATH hoặc đặt cùng folder
```

### Lỗi "Gemini API quota exceeded"
```bash
# Chờ 1 phút rồi thử lại
# Hoặc tạo API key mới tại: https://aistudio.google.com/
```

### Không scrape được reviews
- Một số địa điểm không có reviews trên Google Maps
- Hoặc Google thay đổi HTML structure → Cập nhật selector

Xem thêm: [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

## 📚 Tài liệu thêm

- [FEATURES.md](FEATURES.md) - Danh sách tính năng chi tiết
- [SETUP_SCRAPE.md](SETUP_SCRAPE.md) - Hướng dẫn setup scraping
- [SCRAPING_DETAILS.md](SCRAPING_DETAILS.md) - Chi tiết kỹ thuật scraping
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Xử lý lỗi thường gặp

## 🤝 Đóng góp

Contributions, issues và feature requests được chào đón!

1. Fork repo
2. Tạo branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📝 License

MIT License - Xem file [LICENSE](LICENSE) để biết thêm chi tiết.

## 👨‍💻 Tác giả

**Tran Hoang Phuc**
- HCMUS - Computational Thinking

---

⭐ Nếu project hữu ích, hãy cho 1 star nhé!
