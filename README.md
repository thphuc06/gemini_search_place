# 🗺️ Travel Advisor Saigon

AI-powered travel recommendation system với **Gemini AI** và **Google Maps Scraping** - Tìm kiếm và gợi ý địa điểm du lịch tại Việt Nam với thông tin chi tiết và hình ảnh thực tế.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Tính năng nổi bật

- 🤖 **AI Expert**: Gemini AI phân tích nhu cầu và gợi ý địa điểm phù hợp
- 🗺️ **Google Maps Scraping**: Thu thập thông tin thực tế (địa chỉ, rating, reviews, hình ảnh)
- 📸 **Image Carousel**: Hiển thị 3-5 hình ảnh cho mỗi địa điểm với carousel tương tác
- 💬 **Real Reviews**: Hiển thị reviews thực từ Google Maps
- 💾 **Smart Caching**: Lưu cache 7 ngày, tăng tốc độ tìm kiếm
- ⚡ **Performance Optimized**: Tùy chỉnh số lượng kết quả (3-10 địa điểm)
- 🎨 **Beautiful UI**: Giao diện Streamlit hiện đại, responsive
- 🔍 **Smart Location Matching**: FuzzyWuzzy matching cho chain locations
- 📍 **Radius Search**: Tìm kiếm theo bán kính từ vị trí cụ thể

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
- `streamlit` - Web UI
- `fuzzywuzzy` - Fuzzy string matching
- `json5`, `json-repair`, `demjson3` - Robust JSON parsing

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

### Streamlit Web App (Khuyến nghị)

```bash
streamlit run app.py
```

Mở browser tại `http://localhost:8501`:

**Cài đặt sidebar:**
- 📍 **Chọn khu vực**: HCM, Hà Nội, Đà Nẵng
- 📏 **Vị trí của bạn**: Nhập địa chỉ cụ thể (bắt buộc cho tìm kiếm "gần tôi")
- 🔢 **Số lượng kết quả**: 3-10 địa điểm (default: 5)
- 💬 **Số reviews**: 0-10 reviews (default: 3)
- 🎨 **Kiểu carousel**: Auto-Slide hoặc Tabs (Click)

**Ví dụ queries:**
- "Tôi muốn ăn phở ngon"
- "Quán cafe view đẹp gần tôi" (cần nhập vị trí)
- "Địa điểm vui chơi tại Đà Lạt"
- "Bún bò Huế quận 1"

### Command Line

```python
from travel_advisor_scrape import TravelAdvisorScrape

# Khởi tạo
advisor = TravelAdvisorScrape(
    gemini_api_key="YOUR_API_KEY",
    headless=True  # False để xem browser
)

# Tìm kiếm
recommendations = advisor.get_travel_suggestions(
    user_input="Tôi muốn ăn bún bò Huế ngon",
    location="Ho Chi Minh City, Vietnam",
    num_places=5  # Số địa điểm (3-10)
)

# Cleanup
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
│   Gemini AI     │ ◄─── Phân tích & gợi ý địa điểm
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
│ Google Maps     │ ◄─── Scrape thông tin
│   Scraping      │      - Smart chain location matching
└────────┬────────┘      - Multiple image selection
         │               - Reviews with Vietnamese support
         ▼
┌─────────────────┐
│ Image Carousel  │ ◄─── Hiển thị 3-5 ảnh/địa điểm
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Streamlit UI   │ ◄─── Kết quả với carousel tương tác
└─────────────────┘
```

## 🔧 Cấu trúc project

```
.
├── app.py                         # Streamlit web app
├── travel_advisor_scrape.py       # Core: Gemini + Scraping
├── image_carousel_component.py    # Carousel components
├── requirements.txt               # Dependencies
├── .env.example                   # API key template
├── .gitignore                     # Git ignore
├── README.md                      # Documentation
├── SETUP.md                       # Setup guide
└── .cache/                        # Cache folder (auto)
```

## 🎯 Tính năng nâng cao

### 1. Smart Chain Location Matching
Sử dụng FuzzyWuzzy để chọn đúng chi nhánh khi có nhiều kết quả:
- Exact match: 100% score
- Fuzzy match: Token set ratio + partial ratio
- Threshold: 60% similarity

### 2. Robust JSON Parsing
Cascading fallback cho Gemini responses:
1. `json.loads()` - Standard parser
2. `json5` - Flexible syntax (trailing commas, comments)
3. `json-repair` - Auto-repair broken JSON
4. `demjson3` - Very lenient parser
5. Manual regex fixes
6. Retry with Gemini

**Success rate: ~99.9%**

### 3. Performance Optimization
- **Default**: 5 địa điểm, ~30s (2x nhanh hơn)
- **Quick**: 3 địa điểm, ~18s (3.3x nhanh hơn)
- **Full**: 10 địa điểm, ~60s
- User control via sidebar slider

### 4. Image Scraping Strategy
- Scrape 3-5 images per place
- Filter by resolution (min 10000 pixels²)
- Deduplication by base URL
- Exponential backoff retry
- Fallback to CSS background-image

### 5. Vietnamese Reviews Support
- Encoding fix for Windows
- Display Vietnamese text correctly
- Time parsing (relative time)

## 📊 Hiệu năng

| Metric | Value |
|--------|-------|
| Gemini API calls | 1 lần/query |
| Scraping time | ~6s/địa điểm |
| Default speed | ~30s (5 địa điểm) |
| Cache duration | 7 ngày |
| Images per place | 3-5 ảnh (high quality) |
| Reviews per place | 0-10 (tuỳ chỉnh) |
| JSON parse success | ~99.9% |

## ⚠️ Lưu ý

### Scraping Ethics
- ✅ Mục đích học tập, nghiên cứu
- ✅ Có delay giữa requests
- ❌ Không spam Google Maps
- ❌ Không thương mại hóa lớn

### API Limits
- **Gemini Free Tier**: 60 requests/minute
- Nếu vượt quota, chờ vài phút

### ChromeDriver
- Phải khớp phiên bản Chrome
- Update cả Chrome và ChromeDriver nếu lỗi

### Cache
- Lưu trong `.cache/` folder
- Xóa cache: `rm -rf .cache/`

## 🐛 Troubleshooting

### ChromeDriver not found
```bash
# Download: https://chromedriver.chromium.org/
# Đặt vào PATH hoặc cùng folder
```

### Gemini API quota exceeded
```bash
# Chờ 1 phút hoặc tạo key mới
# https://aistudio.google.com/
```

### Carousel không hiển thị
- Đã có error handling và fallback
- Sẽ hiển thị ảnh đơn nếu carousel lỗi

### Không có hình ảnh
- Một số địa điểm thực sự không có ảnh trên Google Maps
- UI sẽ hiển thị "📷 Không có hình ảnh"

### Encoding errors (Windows)
- Đã fix tự động trong code
- Nếu vẫn lỗi, chạy trong PowerShell với UTF-8

## 🤝 Đóng góp

Contributions, issues và feature requests được chào đón!

1. Fork repo
2. Tạo branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📝 License

MIT License

## 👨‍💻 Tác giả

**Tran Hoang Phuc**
- HCMUS - Computational Thinking
- 2025

## 🙏 Acknowledgments

- Google Gemini AI
- Google Maps
- Streamlit
- FuzzyWuzzy
- Selenium

---

⭐ Nếu project hữu ích, hãy cho 1 star nhé!
