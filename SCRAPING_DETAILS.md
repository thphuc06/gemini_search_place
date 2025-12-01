# 📊 Chi tiết các dữ liệu Scrape được từ Google Maps

## 🎯 Tổng quan

Version mới scrape được **TẤT CẢ** thông tin sau từ Google Maps:

### ✅ Thông tin cơ bản:
1. **Tên địa điểm** (name)
2. **Địa chỉ đầy đủ** (address)
3. **Rating** (đánh giá, scale 1-5)
4. **Tổng số reviews** (total_reviews)
5. **Google Maps URL**

### ✅ Thông tin liên hệ:
6. **Số điện thoại** (phone)
7. **Website** (nếu có)

### ✅ Giờ hoạt động:
8. **Opening hours** (giờ mở cửa)

### ✅ Hình ảnh:
9. **Image URLs** (nhiều ảnh, tối đa 5 ảnh)
10. **Main image** (ảnh chính)

### ✅ Reviews/Comments (MỚI!):
11. **Reviews** - Danh sách bình luận gồm:
    - Tên người review
    - Rating cá nhân (1-5 sao)
    - Nội dung bình luận
    - Thời gian đánh giá

### ✅ Từ Gemini AI:
12. **Mô tả** (description)
13. **Category** (loại: restaurant, cafe, etc)
14. **Price range** (khoảng giá)
15. **Specialty** (món đặc sản)

---

## 📋 Ví dụ Output Đầy Đủ

```
[1] Phở Quỳnh
   Mo ta: Nổi tiếng với món phở bò truyền thống đậm đà hương vị
   Loai: restaurant
   Dia chi: 323 Phạm Ngũ Lão, Phường Phạm Ngũ Lão, Quận 1
   Dac san: Phở Bò Tái Nạm Gầu
   Gia: 60,000 - 90,000 VND
   Danh gia: 4.3/5.0 (1234 danh gia)
   Dien thoai: 028 3836 8515
   Website: https://phoquynh.com
   Gio mo cua: Mo cua 24/7
   Hinh anh (5 anh):
     [1] https://lh3.googleusercontent.com/...
     [2] https://lh3.googleusercontent.com/...
     [3] https://lh3.googleusercontent.com/...
   Google Maps: https://www.google.com/maps/place/...

   === REVIEWS (5 binh luan) ===
   [1] Nguyen Van A - 5/5.0 (1 thang truoc)
       "Pho ngon, nuoc leo dam da, thit bo tuoi. Gia ca phai chang. Se quay lai!"
   [2] Tran Thi B - 4/5.0 (2 tuan truoc)
       "Quan dong khach nhung phuc vu nhanh. Pho kha on nhung chua phai dac sac nhat."
   ...
```

---

## 🔧 Tùy chỉnh số lượng Reviews

### Lấy 10 reviews thay vì 5:

Sửa trong file `travel_advisor_scrape.py`:

```python
# Tìm dòng này (line ~347)
scraped_data = self.scraper.scrape_place_info(place_name, location, num_reviews=5)

# Đổi thành:
scraped_data = self.scraper.scrape_place_info(place_name, location, num_reviews=10)
```

### Lấy tối đa reviews (không giới hạn):

```python
scraped_data = self.scraper.scrape_place_info(place_name, location, num_reviews=999)
```

**Lưu ý**: Càng nhiều reviews thì càng chậm!

---

## ⚙️ Cách hoạt động

### 1. Scrape hình ảnh:
```python
# Tìm tất cả thẻ <img> có src chứa "googleusercontent.com"
images = driver.find_elements(By.TAG_NAME, "img")
for img in images:
    src = img.get_attribute("src")
    if "googleusercontent.com" in src and "=w" in src:
        # Lọc bỏ icon nhỏ (w30, w48)
        if not any(x in src for x in ["=w30", "=w48", "=w24", "=w32"]):
            image_urls.append(src)
```

### 2. Scrape rating & total reviews:
```python
# Tìm element có aria-label chứa "sao"
rating_element = driver.find_element(By.CSS_SELECTOR, "span[aria-label*='sao']")
rating_text = rating_element.get_attribute("aria-label")
# Text dạng: "4,5 sao 1.234 đánh giá"

# Extract bằng regex:
rating_match = re.search(r'(\d+[,.]?\d*)\s*sao', rating_text)
reviews_match = re.search(r'(\d+[\.,]?\d*)\s*đánh giá', rating_text)
```

### 3. Scrape reviews/comments:
```python
# Bước 1: Click vào tab "Đánh giá"
review_tabs = driver.find_elements(By.CSS_SELECTOR, "button[role='tab']")
for tab in review_tabs:
    if "đánh giá" in tab.text.lower():
        tab.click()
        time.sleep(2)
        break

# Bước 2: Scroll để load thêm reviews
scrollable_div = driver.find_element(By.CSS_SELECTOR, "div[role='main']")
for _ in range(3):
    driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
    time.sleep(1)

# Bước 3: Parse HTML bằng BeautifulSoup
soup = BeautifulSoup(driver.page_source, 'html.parser')
review_divs = soup.find_all('div', {'data-review-id': True})

# Bước 4: Extract thông tin từ mỗi review
for review_div in review_divs:
    author = review_div.find('div', class_=lambda x: 'd4r55' in str(x)).text
    rating = review_div.find('span', {'role': 'img'}).get('aria-label')
    text = review_div.find('span', class_=lambda x: 'wiI7pd' in str(x)).text
    time = review_div.find('span', class_=lambda x: 'rsqaWe' in str(x)).text
```

### 4. Scrape địa chỉ:
```python
address_elements = driver.find_elements(By.CSS_SELECTOR, "button[data-item-id='address']")
if address_elements:
    address = address_elements[0].get_attribute("aria-label")
    address = address.replace("Địa chỉ: ", "").replace("Address: ", "")
```

### 5. Scrape số điện thoại:
```python
phone_buttons = driver.find_elements(By.CSS_SELECTOR, "button[data-item-id*='phone']")
for btn in phone_buttons:
    aria = btn.get_attribute("aria-label")
    if "Điện thoại" in aria or "Phone" in aria:
        phone = re.search(r'[\d\s\-\+\(\)]+', aria).group(0)
```

---

## ⚠️ Lưu ý quan trọng

### 1. CSS Selectors có thể thay đổi
Google Maps thường xuyên update HTML structure. Nếu code bị lỗi:
- Google đã đổi class names
- Cần update CSS selectors

**Cách fix**: Inspect element trên Google Maps và tìm class mới.

### 2. Rate Limiting
- Không scrape quá 50-100 địa điểm/ngày
- Google có thể block IP nếu detect bot
- Thêm delay giữa các requests

### 3. Performance
```
Thời gian scrape cho 1 địa điểm:
- Không reviews: ~3-5 giây
- Có 5 reviews: ~7-10 giây
- Có 10 reviews: ~10-15 giây
```

### 4. Headless vs Display mode
```python
# Headless (nhanh hơn, ít tốn RAM)
advisor = TravelAdvisorScrape(gemini_api_key, headless=True)

# Display (chậm hơn, nhưng dễ debug)
advisor = TravelAdvisorScrape(gemini_api_key, headless=False)
```

---

## 🎨 Tùy chỉnh nâng cao

### Thêm scrape "Popular times":
```python
# Trong function scrape_place_info, thêm:
try:
    popular_times_div = driver.find_element(By.CSS_SELECTOR, "div[aria-label*='Popular times']")
    result["popular_times"] = popular_times_div.get_attribute("aria-label")
except:
    pass
```

### Scrape nhiều ảnh hơn (lên đến 20 ảnh):
```python
# Line 142, đổi:
if image_count >= 5:  # Lấy tối đa 5 ảnh

# Thành:
if image_count >= 20:  # Lấy tối đa 20 ảnh
```

### Scrape review photos (ảnh trong reviews):
```python
# Trong loop parse reviews, thêm:
photo_imgs = review_div.find_all('img', class_=lambda x: 'review-photo' in str(x))
review_photos = [img['src'] for img in photo_imgs if img.get('src')]
```

---

## 🆚 So sánh với các phương pháp khác

| Feature | Scraping | Google Places API | Gemini Only |
|---------|----------|-------------------|-------------|
| **Setup** | Cài Selenium | Đăng ký API key | Chỉ cần Gemini key |
| **Cost** | Free | Free tier 28k/mo | Free |
| **Reviews** | ✅ Có (đầy đủ text) | ✅ Có | ❌ Không |
| **Multiple images** | ✅ 5-20 ảnh | ✅ Nhiều ảnh | ❌ Không |
| **Phone** | ✅ Có | ✅ Có | ❌ Không |
| **Opening hours** | ✅ Có | ✅ Có | ❌ Không |
| **Tốc độ** | 🐢 Chậm (7-10s/place) | ⚡ Nhanh (1-2s) | ⚡⚡ Rất nhanh (<1s) |
| **Độ tin cậy** | ⚠️ Dễ break | ✅ Ổn định | ✅ Ổn định |
| **Rate limit** | ~50/ngày | 28,000/tháng | 15/phút |

---

## 📝 Kết luận

**Khi nào dùng Scraping:**
- Cần reviews/comments chi tiết
- Cần nhiều ảnh
- OK với tốc độ chậm
- Không muốn đăng ký API

**Khi nào KHÔNG nên dùng:**
- Cần production-ready (dùng Google Places API)
- Cần tốc độ nhanh
- Volume lớn (>100 places/ngày)
- Cần độ tin cậy cao

**Best practice:**
Kết hợp cả 2:
- Gemini: Suggest places (nhanh, thông minh)
- Scraping: Lấy thêm reviews khi cần (chi tiết)
