# 🚀 Hướng dẫn Setup Scraping Version

## Version này sử dụng:
- ✅ Gemini AI (đã có key)
- ✅ Selenium + BeautifulSoup để scrape Google Maps
- ✅ KHÔNG cần API key nào khác!

## Bước 1: Cài đặt thư viện

```bash
pip install -r requirements.txt
```

Sẽ cài:
- `selenium` - Điều khiển Chrome browser
- `beautifulsoup4` - Parse HTML
- `webdriver-manager` - Tự động tải ChromeDriver

## Bước 2: Cài Google Chrome

Đảm bảo máy bạn đã cài **Google Chrome** browser.

Download tại: https://www.google.com/chrome/

## Bước 3: (Optional) Cài ChromeDriver thủ công

**webdriver-manager** sẽ tự động tải ChromeDriver, nhưng nếu gặp lỗi:

1. Kiểm tra version Chrome: Menu > Help > About Google Chrome
2. Tải ChromeDriver tương ứng: https://chromedriver.chromium.org/downloads
3. Giải nén và thêm vào PATH

## Bước 4: Chạy thử

```bash
python travel_advisor_scrape.py
```

### Chế độ hiển thị browser:

**Headless mode (mặc định):**
```python
advisor = TravelAdvisorScrape(
    gemini_api_key=GEMINI_API_KEY,
    headless=True  # Chạy ngầm, không hiện browser
)
```

**Debug mode (xem browser hoạt động):**
```python
advisor = TravelAdvisorScrape(
    gemini_api_key=GEMINI_API_KEY,
    headless=False  # Hiện browser để xem scraping
)
```

## Cách hoạt động:

1. **Gemini** suggest 5 địa điểm với thông tin cơ bản
2. **Selenium** mở Google Maps và search từng địa điểm
3. **BeautifulSoup** parse HTML để lấy:
   - Hình ảnh (từ Google Maps photos)
   - Rating (đánh giá)
   - Địa chỉ chính xác
   - Google Maps URL

## Ưu điểm:

✅ Không cần API key (ngoài Gemini)
✅ Hình ảnh thật từ Google Maps
✅ Rating real-time
✅ Hoàn toàn miễn phí

## Nhược điểm:

⚠️ Chậm hơn API (mỗi place ~3-5 giây)
⚠️ Có thể bị Google block nếu scrape quá nhiều
⚠️ Cần cài Chrome và ChromeDriver
⚠️ HTML structure có thể thay đổi

## Lưu ý:

1. **Rate limiting**: Không nên scrape quá 100 requests/ngày
2. **User-Agent**: Code đã set user-agent giống browser thật
3. **Delay**: Đã có delay 3 giây giữa các request
4. **Error handling**: Nếu scrape fail, vẫn trả về data từ Gemini

## Troubleshooting:

### Lỗi: "chromedriver not found"
```bash
pip install webdriver-manager --upgrade
```

### Lỗi: "Chrome version mismatch"
Cập nhật Chrome hoặc tải ChromeDriver phù hợp

### Lỗi: "Element not found"
Google Maps đã đổi HTML structure. Cần update CSS selectors.

### Scrape chậm quá?
- Giảm số địa điểm từ 5 xuống 3
- Tăng headless mode
- Bỏ qua scraping nếu không cần ảnh

## Customization:

### Chỉ scrape hình ảnh, bỏ rating/địa chỉ:

Sửa function `scrape_place_info()`:
```python
# Comment out phần scrape rating và địa chỉ
# Chỉ giữ lại phần scrape image
```

### Tăng tốc độ:

Giảm delay trong `scrape_place_info()`:
```python
time.sleep(1)  # Thay vì 3
```

### Scrape nhiều ảnh hơn:

```python
# Thay vì lấy 1 ảnh đầu tiên:
result["image_urls"] = []
for img in images[:5]:  # Lấy 5 ảnh
    if src and "googleusercontent.com" in src:
        result["image_urls"].append(src)
```

## So sánh với các version khác:

| Feature | Scrape | Google Places API | Gemini Only |
|---------|--------|-------------------|-------------|
| Cần API key | Gemini | Gemini + Places | Gemini |
| Tốc độ | Chậm | Nhanh | Rất nhanh |
| Độ chính xác | Cao | Rất cao | Trung bình |
| Chi phí | Free | Free tier limited | Free |
| Ổn định | Trung bình | Cao | Cao |
| Hình ảnh | Thật (Google) | Thật (Google) | Không có |

## Khi nào dùng version này?

✅ Khi không muốn đăng ký thêm API
✅ Cần hình ảnh thật từ Google Maps
✅ OK với tốc độ chậm hơn
✅ Scrape volume nhỏ (<100/ngày)

## Các file liên quan:

- `travel_advisor_scrape.py` - Version scraping (FILE NÀY)
- `travel_advisor.py` - Version Foursquare + Unsplash
- `travel_advisor_google_places.py` - Version Google Places API
- `test_gemini_only.py` - Version chỉ Gemini
