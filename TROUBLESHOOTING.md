# 🔧 Xử lý các lỗi thường gặp

## 1. ❌ Lỗi: `AttributeError: 'NoneType' object has no attribute 'strip'`

### Nguyên nhân:
Gemini API đôi khi **không trả về response** hoặc trả về `None`. Có thể do:
- Rate limit (quá nhiều requests)
- Gemini API tạm thời lỗi
- Prompt chứa nội dung không hợp lệ
- Network issue

### Giải pháp:
✅ **Đã fix trong code mới** với retry logic:
```python
def get_gemini_recommendations(self, user_input: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            response = self.gemini_client.models.generate_content(...)

            # Kiểm tra response hợp lệ
            if not response or not response.text:
                print("Gemini trả về rỗng, thử lại...")
                time.sleep(2)
                continue

            return json.loads(response.text)
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Thử lại lần {attempt + 2}...")
                time.sleep(3)
            else:
                raise
```

### Nếu vẫn lỗi:
1. Kiểm tra API key còn hợp lệ
2. Đợi 1-2 phút rồi chạy lại
3. Giảm số lượng requests (từ 5 xuống 3 địa điểm)

---

## 2. ❌ Lỗi: `JSONDecodeError: Unterminated string`

### Nguyên nhân:
Gemini trả về JSON **không hợp lệ**, thường do:
- Description chứa dấu nháy đơn `'` làm break JSON
- Gemini thêm text giải thích ngoài JSON
- JSON bị cắt ngang (exceed token limit)

### Ví dụ JSON lỗi:
```json
{
  "description": "Quán này nổi tiếng với món 'phở bò'"  ❌ Dấu ' làm lỗi
}
```

### Giải pháp:
✅ **Đã fix** trong prompt:
```python
prompt = """...
QUAN TRỌNG: CHỈ trả về JSON array, KHÔNG thêm text giải thích, KHÔNG dùng dấu nháy đơn trong description.
"""
```

✅ **Đã thêm** error handling:
```python
try:
    return json.loads(text)
except json.JSONDecodeError as e:
    print(f"JSON parse error: {e}")
    print(f"Response text: {text[:200]}...")
    # Retry...
```

### Nếu vẫn lỗi:
1. Check debug output để xem Gemini trả về gì
2. Thử giảm `max_output_tokens` từ 3000 → 2000
3. Thử tăng `temperature` từ 0.3 → 0.5

---

## 3. ❌ Lỗi: `stale element reference`

### Nguyên nhân:
Selenium tìm được element nhưng **element đã thay đổi** trước khi click/read.

### Giải pháp:
```python
# Thêm delay
time.sleep(1)

# Hoặc dùng WebDriverWait
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

element = WebDriverWait(driver, 10).until(
    EC.element_to_be_clickable((By.CSS_SELECTOR, "button"))
)
```

---

## 4. ❌ Lỗi: `401 Unauthorized` (API keys)

### Nguyên nhân:
API key không hợp lệ hoặc chưa được cấu hình.

### Giải pháp:

#### Foursquare:
```bash
# Check file .env
FOURSQUARE_API_KEY=fsq3...  # Phải bắt đầu bằng fsq3
```

#### Unsplash:
```bash
UNSPLASH_ACCESS_KEY=...  # Access Key, KHÔNG phải Secret Key
```

#### Gemini:
```bash
GEMINI_API_KEY=AIza...  # Phải bắt đầu bằng AIza
```

---

## 5. ❌ Lỗi: `chromedriver not found`

### Nguyên nhân:
Chưa cài ChromeDriver hoặc version không khớp.

### Giải pháp:

**Cách 1: Tự động (khuyến nghị)**
```bash
pip install webdriver-manager --upgrade
```

**Cách 2: Thủ công**
1. Check Chrome version: Menu > Help > About
2. Download ChromeDriver: https://chromedriver.chromium.org/
3. Giải nén và thêm vào PATH

**Cách 3: Dùng webdriver-manager trong code**
```python
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager

driver = webdriver.Chrome(ChromeDriverManager().install())
```

---

## 6. ❌ Lỗi: `UnicodeEncodeError` (Windows)

### Nguyên nhân:
Windows console không support UTF-8.

### Giải pháp:
✅ **Đã fix** ở đầu file:
```python
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
```

---

## 7. ⚠️ Warning: Scraping chậm

### Nguyên nhân:
- Phải đợi page load (3-5s)
- Phải click vào reviews tab
- Phải scroll để load reviews

### Tối ưu:
```python
# Giảm delay (rủi ro cao hơn)
time.sleep(2)  # Thay vì 4

# Giảm số reviews
scraped_data = self.scraper.scrape_place_info(place_name, location, num_reviews=3)

# Chạy headless
advisor = TravelAdvisorScrape(gemini_api_key, headless=True)

# Giảm số địa điểm
# Sửa prompt từ "5 địa điểm" thành "3 địa điểm"
```

---

## 8. ❌ Lỗi: `429 RESOURCE_EXHAUSTED` (Gemini)

### Nguyên nhân:
Vượt quá quota miễn phí.

### Giải pháp:
1. **Đợi 1 phút** rồi thử lại
2. **Đổi model** sang `gemini-1.5-flash`
3. Check quota: https://ai.dev/usage

```python
response = self.gemini_client.models.generate_content(
    model="gemini-1.5-flash",  # Thay vì gemini-2.5-flash
    ...
)
```

---

## 9. ⚠️ Google Maps không tìm thấy địa điểm

### Nguyên nhân:
- Tên địa điểm không chính xác
- Địa điểm đã đóng cửa
- Gemini hallucinate (địa điểm không tồn tại)

### Giải pháp:
Code đã handle:
```python
if not google_place:
    print(f"Không tìm thấy '{place_name}' trên Google Places")
    # Vẫn trả về data từ Gemini
    return PlaceRecommendation(
        name=place_name,
        description=gemini_rec["description"],
        address=gemini_rec.get("address"),  # Từ Gemini
        ...
    )
```

---

## 10. 🐛 Debug Tips

### Enable debug mode:
```python
# Thêm vào đầu file
import logging
logging.basicConfig(level=logging.DEBUG)

# Hoặc print response
print(f"[DEBUG] Gemini response: {response.text}")
```

### Xem browser hoạt động:
```python
advisor = TravelAdvisorScrape(
    gemini_api_key=GEMINI_API_KEY,
    headless=False  # Hiện browser
)
```

### Check HTML structure:
```python
# Sau khi driver.get(url)
with open('debug.html', 'w', encoding='utf-8') as f:
    f.write(driver.page_source)
```

---

## 📞 Khi nào cần help?

Nếu gặp lỗi KHÔNG nằm trong list trên:

1. Copy **full error message**
2. Copy **dòng code bị lỗi**
3. Check xem có update gì từ Google Maps không (HTML structure thay đổi)
4. Thử với query khác xem có lỗi tương tự không

---

## ✅ Checklist trước khi chạy:

- [ ] Đã cài `pip install -r requirements.txt`
- [ ] Đã có Chrome browser
- [ ] File `.env` đã có `GEMINI_API_KEY`
- [ ] API key còn hợp lệ
- [ ] Không chạy quá nhiều lần (rate limit)
- [ ] Internet connection ổn định
- [ ] Python >= 3.8

---

## 🎯 Quick Fixes

### Lỗi Gemini API:
```bash
# Thử lại sau 1 phút
sleep 60 && python travel_advisor_scrape.py
```

### Lỗi Selenium:
```bash
# Reinstall
pip uninstall selenium
pip install selenium==4.38.0
```

### Lỗi encoding:
```bash
# Windows command prompt
chcp 65001
python travel_advisor_scrape.py
```

### Reset toàn bộ:
```bash
pip uninstall -r requirements.txt -y
pip install -r requirements.txt
python travel_advisor_scrape.py
```
