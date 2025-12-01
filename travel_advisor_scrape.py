# -*- coding: utf-8 -*-
import os
import sys
import json
import time
import urllib.parse
import hashlib
from typing import List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from google import genai
from google.genai import types
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup

# Fix encoding on Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


@dataclass
class Review:
    """Cấu trúc dữ liệu cho 1 review"""
    author: str
    rating: float
    text: str
    time: Optional[str] = None


@dataclass
class PlaceRecommendation:
    """Cấu trúc dữ liệu cho 1 địa điểm được recommend"""
    name: str
    description: str
    category: str
    address: Optional[str] = None
    rating: Optional[float] = None
    total_reviews: Optional[int] = None
    image_url: Optional[str] = None
    image_urls: Optional[List[str]] = None  # Nhiều ảnh
    price_range: Optional[str] = None
    specialty: Optional[str] = None
    google_maps_url: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    opening_hours: Optional[str] = None
    reviews: Optional[List[Review]] = None  # Danh sách reviews


def convert_relative_time_to_date(relative_time: str) -> str:
    """
    Convert "a month ago", "2 weeks ago" thành ngày tháng năm cụ thể

    Args:
        relative_time: "a week ago", "2 months ago", etc.

    Returns:
        "DD/MM/YYYY" hoặc original string nếu không parse được
    """
    import re

    if not relative_time:
        return None

    now = datetime.now()
    text = relative_time.lower()

    try:
        # Pattern: "X day/week/month/year ago"
        # Parse số
        number_match = re.search(r'(\d+)', text)
        number = int(number_match.group(1)) if number_match else 1  # "a" = 1

        # Xác định đơn vị thời gian
        if 'day' in text or 'ngay' in text or 'ngày' in text:
            date = now - timedelta(days=number)
        elif 'week' in text or 'tuan' in text or 'tuần' in text:
            date = now - timedelta(weeks=number)
        elif 'month' in text or 'thang' in text or 'tháng' in text:
            # Tính gần đúng: 1 tháng = 30 ngày
            date = now - timedelta(days=number * 30)
        elif 'year' in text or 'nam' in text or 'năm' in text:
            date = now - timedelta(days=number * 365)
        else:
            # Không parse được, trả về original
            return relative_time

        return date.strftime("%d/%m/%Y")

    except Exception:
        # Nếu lỗi, trả về text gốc
        return relative_time


class GoogleMapsScraper:
    """Scraper để lấy hình ảnh từ Google Maps"""

    def __init__(self, headless: bool = True):
        """
        Args:
            headless: Chạy browser ẩn (True) hoặc hiện (False)
        """
        self.headless = headless
        self.driver = None

    def init_driver(self):
        """Khởi tạo Selenium WebDriver"""
        if self.driver:
            return

        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            print("[OK] Da khoi tao Chrome WebDriver")
        except Exception as e:
            print(f"[ERROR] Khong the khoi tao WebDriver: {e}")
            print("Ban can cai ChromeDriver: https://chromedriver.chromium.org/")
            raise

    def scrape_place_info(self, place_name: str, location: str = "Ho Chi Minh City, Vietnam", num_reviews: int = 5) -> dict:
        """
        Scrape thông tin đầy đủ từ Google Maps

        Args:
            place_name: Tên địa điểm
            location: Khu vực
            num_reviews: Số lượng reviews cần lấy

        Returns:
            dict với đầy đủ thông tin
        """
        import re

        if not self.driver:
            self.init_driver()

        result = {
            "address": None,
            "rating": None,
            "total_reviews": None,
            "image_url": None,
            "image_urls": [],
            "google_maps_url": None,
            "phone": None,
            "website": None,
            "opening_hours": None,
            "reviews": []
        }

        try:
            # Tạo search query
            query = f"{place_name} {location}"
            encoded_query = urllib.parse.quote(query)
            url = f"https://www.google.com/maps/search/{encoded_query}"

            print(f"   [SEARCH] Dang truy cap Google Maps...")
            self.driver.get(url)

            # Đợi trang load
            time.sleep(4)

            # Lấy URL sau khi redirect
            result["google_maps_url"] = self.driver.current_url

            # === 1. LẤY HÌNH ẢNH (TỐI ĐA 2 ẢNH, CHỌN ẢNH TỐT NHẤT) ===
            # Retry logic để xử lý stale element
            max_image_retries = 3
            for img_attempt in range(max_image_retries):
                try:
                    # Thêm delay nhỏ để Google Maps load ảnh
                    if img_attempt > 0:
                        time.sleep(1)
                        print(f"   [RETRY] Thu lai lay hinh anh, lan {img_attempt + 1}/{max_image_retries}...")

                    images = self.driver.find_elements(By.TAG_NAME, "img")
                    candidate_images = []

                    for img in images:
                        try:
                            src = img.get_attribute("src")
                            if src and ("googleusercontent.com" in src or "ggpht.com" in src):
                                if "=w" in src and not any(x in src for x in ["=w30", "=w48", "=w24", "=w32"]):
                                    # Lấy kích thước ảnh từ URL (ví dụ: =w408-h306)
                                    import re
                                    size_match = re.search(r'=w(\d+)-h(\d+)', src)
                                    if size_match:
                                        width = int(size_match.group(1))
                                        height = int(size_match.group(2))
                                        resolution = width * height
                                        candidate_images.append({
                                            "url": src,
                                            "width": width,
                                            "height": height,
                                            "resolution": resolution
                                        })

                                    if len(candidate_images) >= 2:  # Chỉ lấy 2 ảnh
                                        break
                        except:
                            # Bỏ qua ảnh lỗi, tiếp tục với ảnh khác
                            continue

                    # Chọn ảnh có resolution cao nhất làm ảnh chính
                    if candidate_images:
                        # Sắp xếp theo resolution giảm dần
                        candidate_images.sort(key=lambda x: x["resolution"], reverse=True)

                        # Lưu tất cả URLs
                        result["image_urls"] = [img["url"] for img in candidate_images]

                        # Ảnh chính = ảnh có resolution cao nhất
                        result["image_url"] = candidate_images[0]["url"]

                        print(f"   [OK] Da lay {len(result['image_urls'])} hinh anh! (Anh tot nhat: {candidate_images[0]['width']}x{candidate_images[0]['height']})")
                        break  # Thành công, thoát vòng lặp retry
                    elif img_attempt == max_image_retries - 1:
                        # Lần thử cuối cùng vẫn không có ảnh
                        print(f"   [WARNING] Khong tim thay hinh anh phu hop sau {max_image_retries} lan thu")

                except Exception as e:
                    if img_attempt == max_image_retries - 1:
                        # Lần thử cuối cùng vẫn lỗi
                        print(f"   [WARNING] Khong lay duoc hinh anh: {e}")
                    # Tiếp tục retry
                    continue

            # === 2. LẤY RATING & TOTAL REVIEWS ===
            try:
                # Thử nhiều cách để lấy rating
                rating_found = False

                # Cách 1: aria-label tiếng Việt
                try:
                    rating_element = self.driver.find_element(By.CSS_SELECTOR, "span[aria-label*='sao']")
                    rating_text = rating_element.get_attribute("aria-label")
                    rating_match = re.search(r'(\d+[,.]?\d*)\s*sao', rating_text)
                    reviews_match = re.search(r'(\d+[\.,]?\d*)\s*đánh giá', rating_text)

                    if rating_match:
                        result["rating"] = float(rating_match.group(1).replace(',', '.'))
                        rating_found = True

                    if reviews_match:
                        reviews_count = reviews_match.group(1).replace('.', '').replace(',', '')
                        result["total_reviews"] = int(reviews_count)
                except:
                    pass

                # Cách 2: aria-label tiếng Anh
                if not rating_found:
                    try:
                        rating_element = self.driver.find_element(By.CSS_SELECTOR, "span[aria-label*='star']")
                        rating_text = rating_element.get_attribute("aria-label")
                        rating_match = re.search(r'(\d+[,.]?\d*)\s*star', rating_text)
                        reviews_match = re.search(r'(\d+[\.,]?\d*)\s*review', rating_text)

                        if rating_match:
                            result["rating"] = float(rating_match.group(1).replace(',', '.'))
                            rating_found = True

                        if reviews_match:
                            reviews_count = reviews_match.group(1).replace('.', '').replace(',', '')
                            result["total_reviews"] = int(reviews_count)
                    except:
                        pass

                # Cách 3: Tìm text chứa số ratings
                if not rating_found:
                    try:
                        # Tìm trong page source
                        page_text = self.driver.page_source
                        # Pattern: "4.5 out of 5 stars" hoặc "4,5 sao"
                        rating_pattern = r'(\d+[,.]?\d*)\s*(?:out of 5|sao|stars?)'
                        match = re.search(rating_pattern, page_text)
                        if match:
                            result["rating"] = float(match.group(1).replace(',', '.'))
                            rating_found = True
                    except:
                        pass

                if result["rating"]:
                    print(f"   [OK] Rating: {result['rating']}/5.0")
                if result["total_reviews"]:
                    print(f"   [OK] Tong so reviews: {result['total_reviews']}")

            except Exception as e:
                print(f"   [WARNING] Khong lay duoc rating: {e}")

            # === 3. LẤY ĐỊA CHỈ ===
            try:
                address_elements = self.driver.find_elements(By.CSS_SELECTOR, "button[data-item-id='address']")
                if address_elements:
                    addr_text = address_elements[0].get_attribute("aria-label")
                    result["address"] = addr_text.replace("Địa chỉ: ", "").replace("Address: ", "")
                    print(f"   [OK] Dia chi: {result['address']}")
            except:
                pass

            # === 4. LẤY SỐ ĐIỆN THOẠI ===
            try:
                phone_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[data-item-id*='phone']")
                for btn in phone_buttons:
                    aria = btn.get_attribute("aria-label")
                    if aria and ("Điện thoại" in aria or "Phone" in aria):
                        phone_match = re.search(r'[\d\s\-\+\(\)]+', aria)
                        if phone_match:
                            result["phone"] = phone_match.group(0).strip()
                            print(f"   [OK] So dien thoai: {result['phone']}")
                            break
            except:
                pass

            # === 5. LẤY WEBSITE ===
            try:
                website_buttons = self.driver.find_elements(By.CSS_SELECTOR, "a[data-item-id='authority']")
                if website_buttons:
                    result["website"] = website_buttons[0].get_attribute("href")
                    print(f"   [OK] Website: {result['website']}")
            except:
                pass

            # === 6. LẤY GIỜ MỞ CỬA ===
            try:
                hours_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[data-item-id*='hours']")
                for btn in hours_buttons:
                    aria = btn.get_attribute("aria-label")
                    if aria:
                        result["opening_hours"] = aria
                        print(f"   [OK] Gio mo cua: {aria[:50]}...")
                        break
            except:
                pass

            # === 7. LẤY REVIEWS/COMMENTS ===
            try:
                # Click vào tab Reviews
                print(f"   [REVIEWS] Dang lay {num_reviews} reviews...")

                # Tìm button "Đánh giá" hoặc "Reviews"
                review_tabs = self.driver.find_elements(By.CSS_SELECTOR, "button[role='tab']")
                for tab in review_tabs:
                    if "đánh giá" in tab.text.lower() or "review" in tab.text.lower():
                        tab.click()
                        time.sleep(2)
                        break

                # Scroll để load thêm reviews
                scrollable_div = self.driver.find_element(By.CSS_SELECTOR, "div[role='main']")
                for _ in range(3):  # Scroll 3 lần
                    self.driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
                    time.sleep(1)

                # Parse reviews
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                review_divs = soup.find_all('div', {'data-review-id': True})

                # Loại bỏ reviews trùng lặp bằng cách dùng set để track review IDs
                seen_review_ids = set()
                unique_review_divs = []

                for div in review_divs:
                    review_id = div.get('data-review-id')
                    if review_id and review_id not in seen_review_ids:
                        seen_review_ids.add(review_id)
                        unique_review_divs.append(div)
                        if len(unique_review_divs) >= num_reviews:
                            break

                for review_div in unique_review_divs:
                    try:
                        # Tìm tên người review
                        author_elem = review_div.find('div', class_=lambda x: x and 'd4r55' in str(x))
                        author = author_elem.text if author_elem else "Anonymous"

                        # Tìm rating
                        rating_elem = review_div.find('span', {'role': 'img', 'aria-label': True})
                        rating_text = rating_elem.get('aria-label', '') if rating_elem else ''
                        rating_match = re.search(r'(\d+)', rating_text)
                        review_rating = float(rating_match.group(1)) if rating_match else 0.0

                        # Tìm nội dung review
                        text_elem = review_div.find('span', class_=lambda x: x and 'wiI7pd' in str(x))
                        review_text = text_elem.text if text_elem else ""

                        # Tìm thời gian
                        time_elem = review_div.find('span', class_=lambda x: x and 'rsqaWe' in str(x))
                        review_time_text = time_elem.text if time_elem else None

                        # Convert sang ngày tháng năm cụ thể
                        review_time_formatted = convert_relative_time_to_date(review_time_text) if review_time_text else None

                        if review_text:  # Chỉ add nếu có text
                            result["reviews"].append({
                                "author": author,
                                "rating": review_rating,
                                "text": review_text,
                                "time": review_time_formatted,  # Ngày tháng năm cụ thể
                                "time_original": review_time_text  # Giữ lại text gốc
                            })
                    except:
                        continue

                print(f"   [OK] Da lay {len(result['reviews'])} reviews!")

            except Exception as e:
                print(f"   [WARNING] Khong lay duoc reviews: {e}")

        except Exception as e:
            print(f"   [ERROR] Scraping failed: {e}")

        return result

    def close(self):
        """Đóng browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            print("[OK] Da dong WebDriver")


class TravelAdvisorScrape:
    """Gemini Travel Expert với Google Maps Scraping"""

    def __init__(self, gemini_api_key: str, headless: bool = True, cache_dir: str = ".cache"):
        self.gemini_client = genai.Client(api_key=gemini_api_key)
        self.scraper = GoogleMapsScraper(headless=headless)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        print(f"[CACHE] Su dung thu muc cache: {self.cache_dir.absolute()}")

    def get_gemini_recommendations(self, user_input: str, max_retries: int = 3) -> List[dict]:
        """Dùng Gemini làm travel expert để suggest 5 địa điểm"""

        prompt = f"""Bạn là một chuyên gia du lịch nhiều kinh nghiệm tại Việt Nam.

Người dùng muốn tìm: {user_input}

Hãy gợi ý CHÍNH XÁC 10 địa điểm THẬT SỰ TỒN TẠI. Mỗi địa điểm phải có:
- name: Tên địa điểm chính xác (để có thể search trên Google Maps)
- address: Địa chỉ cụ thể (số nhà, tên đường, quận/huyện)
- description: Mô tả ngắn gọn (1-2 câu) tại sao nên đến đây
- category: Loại địa điểm (restaurant, cafe, museum, park, shopping, nightlife)
- price_range: Khoảng giá (VD: 50,000 - 150,000 VND hoặc "Mien phi" nếu là địa điểm công cộng)
- specialty: Món đặc sản hoặc điểm nổi bật

Trả về dưới dạng JSON array với format:
[
  {{
    "name": "Tên địa điểm",
    "address": "Địa chỉ cụ thể",
    "description": "Mô tả",
    "category": "restaurant",
    "price_range": "50,000 - 150,000 VND",
    "specialty": "Món đặc sản"
  }}
]

QUAN TRỌNG:
- CHỈ trả về JSON array, KHÔNG thêm text giải thích
- KHÔNG dùng dấu nháy đơn (') trong description
- KHÔNG dùng dấu xuống dòng trong description
- Giữ description ngắn gọn trong 1 câu"""

        # Retry logic
        for attempt in range(max_retries):
            try:
                response = self.gemini_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.3,
                        max_output_tokens=5000,  # Tăng lên để đủ chỗ cho 10 địa điểm
                    )
                )

                # Kiểm tra response có hợp lệ không
                if not response or not hasattr(response, 'text') or not response.text:
                    print(f"   [WARNING] Gemini tra ve response rong, thu lai lan {attempt + 1}/{max_retries}...")
                    time.sleep(2)
                    continue

                # Parse JSON từ response
                text = response.text.strip()

                # Remove markdown code blocks
                if text.startswith("```json"):
                    text = text.replace("```json", "").replace("```", "").strip()
                elif text.startswith("```"):
                    text = text.replace("```", "").strip()

                # Try to parse JSON
                try:
                    return json.loads(text)
                except json.JSONDecodeError as e:
                    print(f"   [WARNING] JSON parse error: {e}")
                    print(f"   [DEBUG] Response text: {text[:200]}...")
                    if attempt < max_retries - 1:
                        print(f"   [RETRY] Thu lai lan {attempt + 2}/{max_retries}...")
                        time.sleep(2)
                        continue
                    else:
                        raise

            except Exception as e:
                print(f"   [ERROR] Gemini API error: {e}")
                if attempt < max_retries - 1:
                    print(f"   [RETRY] Thu lai lan {attempt + 2}/{max_retries}...")
                    time.sleep(3)
                    continue
                else:
                    raise Exception(f"Failed to get recommendations after {max_retries} attempts: {e}")

        raise Exception("Failed to get valid response from Gemini")

    def _get_cache_key(self, place_name: str, location: str) -> str:
        """Tạo cache key từ place_name và location"""
        key_string = f"{place_name}|{location}".lower()
        return hashlib.md5(key_string.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict]:
        """Load dữ liệu từ cache nếu có"""
        cache_file = self.cache_dir / f"{cache_key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Kiểm tra thời gian cache (cache 7 ngày)
                cache_time = datetime.fromisoformat(data["cached_at"])
                if datetime.now() - cache_time < timedelta(days=7):
                    print(f"   [CACHE] Load tu cache (cached {(datetime.now() - cache_time).days} ngay truoc)")
                    return data["scraped_data"]
                else:
                    print(f"   [CACHE] Cache het han, se crawl lai")
            except Exception as e:
                print(f"   [CACHE] Loi khi doc cache: {e}")

        return None

    def _save_to_cache(self, cache_key: str, scraped_data: dict):
        """Lưu dữ liệu vào cache"""
        cache_file = self.cache_dir / f"{cache_key}.json"

        try:
            cache_data = {
                "cached_at": datetime.now().isoformat(),
                "scraped_data": scraped_data
            }
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            print(f"   [CACHE] Da luu vao cache")
        except Exception as e:
            print(f"   [CACHE] Loi khi luu cache: {e}")

    def enrich_recommendation(self, gemini_rec: dict, location: str, num_reviews: int = 5) -> PlaceRecommendation:
        """Làm giàu thông tin từ Gemini bằng scraping Google Maps"""

        place_name = gemini_rec["name"]
        cache_key = self._get_cache_key(place_name, location)

        # Thử load từ cache trước
        scraped_data = self._load_from_cache(cache_key)

        if scraped_data is None:
            # Nếu không có cache, scrape mới
            print(f"   [SCRAPE] Scraping Google Maps cho '{place_name}'...")
            scraped_data = self.scraper.scrape_place_info(place_name, location, num_reviews=num_reviews)

            # Lưu vào cache
            self._save_to_cache(cache_key, scraped_data)
        else:
            print(f"   [OK] Su dung du lieu da cache cho '{place_name}'")

        # Convert reviews dict to Review objects
        reviews = []
        for r in scraped_data.get("reviews", []):
            reviews.append(Review(
                author=r["author"],
                rating=r["rating"],
                text=r["text"],
                time=r.get("time")
            ))

        # Ưu tiên dữ liệu từ Google Maps, fallback về Gemini
        return PlaceRecommendation(
            name=place_name,
            description=gemini_rec["description"],
            category=gemini_rec["category"],
            address=scraped_data["address"] or gemini_rec.get("address"),
            rating=scraped_data["rating"],
            total_reviews=scraped_data["total_reviews"],
            image_url=scraped_data["image_url"],
            image_urls=scraped_data["image_urls"],
            price_range=gemini_rec.get("price_range"),
            specialty=gemini_rec.get("specialty"),
            google_maps_url=scraped_data["google_maps_url"],
            phone=scraped_data["phone"],
            website=scraped_data["website"],
            opening_hours=scraped_data["opening_hours"],
            reviews=reviews
        )

    def get_travel_suggestions(self, user_input: str, location: str = "Ho Chi Minh City, Vietnam") -> List[PlaceRecommendation]:
        """
        Hàm chính: Nhận input từ user, trả về 5 địa điểm đầy đủ thông tin
        """

        print(f"\n[AI] Gemini dang suy nghi ve: '{user_input}'...\n")

        # 1. Gemini suggest 5 places
        gemini_recommendations = self.get_gemini_recommendations(user_input)

        print(f"[OK] Gemini da goi y {len(gemini_recommendations)} dia diem\n")

        # 2. Enrich mỗi recommendation bằng scraping
        enriched_recommendations = []

        for i, rec in enumerate(gemini_recommendations, 1):
            print(f"[{i}/{len(gemini_recommendations)}] Dang xu ly: {rec['name']}")
            enriched = self.enrich_recommendation(rec, location)
            enriched_recommendations.append(enriched)
            print()

        print(f"[OK] Hoan thanh! Tim duoc {len(enriched_recommendations)} dia diem voi day du thong tin\n")

        return enriched_recommendations

    def cleanup(self):
        """Dọn dẹp resources"""
        self.scraper.close()


def print_recommendations(recommendations: List[PlaceRecommendation]):
    """In kết quả đẹp mắt với đầy đủ thông tin"""
    print("="*80)
    print("*** DIA DIEM GOI Y CHO BAN ***")
    print("="*80 + "\n")

    for i, place in enumerate(recommendations, 1):
        # Header với rating nổi bật
        header = f"[{i}] {place.name}"
        if place.rating:
            stars = "⭐" * int(round(place.rating))
            header += f" - {stars} {place.rating}/5.0"
            if place.total_reviews:
                header += f" ({place.total_reviews} reviews)"
        print(header)

        print(f"   Mo ta: {place.description}")
        print(f"   Loai: {place.category}")

        if place.address:
            print(f"   Dia chi: {place.address}")

        if place.specialty:
            print(f"   Dac san: {place.specialty}")

        if place.price_range:
            print(f"   Gia: {place.price_range}")

        if place.phone:
            print(f"   Dien thoai: {place.phone}")

        if place.website:
            print(f"   Website: {place.website}")

        if place.opening_hours:
            print(f"   Gio mo cua: {place.opening_hours}")

        if place.image_urls and len(place.image_urls) > 1:
            print(f"   Hinh anh ({len(place.image_urls)} anh):")
            for idx, img in enumerate(place.image_urls[:3], 1):  # Hiển thị tối đa 3 ảnh
                print(f"     [{idx}] {img}")
        elif place.image_url:
            print(f"   Hinh anh: {place.image_url}")

        if place.google_maps_url:
            print(f"   Google Maps: {place.google_maps_url}")

        # In reviews/comments
        if place.reviews and len(place.reviews) > 0:
            print(f"\n   === REVIEWS ({len(place.reviews)} binh luan) ===")
            for idx, review in enumerate(place.reviews, 1):
                print(f"   [{idx}] {review.author} - {review.rating}/5.0" + (f" ({review.time})" if review.time else ""))
                # Rút gọn text nếu quá dài
                review_text = review.text if len(review.text) <= 150 else review.text[:150] + "..."
                print(f"       \"{review_text}\"")

        print()


# ===== MAIN =====
if __name__ == "__main__":
    from dotenv import load_dotenv

    # Load từ .env file nếu có
    load_dotenv()

    # Cấu hình API keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    if not GEMINI_API_KEY:
        print("[ERROR] Vui long cau hinh GEMINI_API_KEY trong file .env")
        sys.exit(1)

    # Khởi tạo Travel Advisor (headless=False để xem browser hoạt động)
    advisor = TravelAdvisorScrape(
        gemini_api_key=GEMINI_API_KEY,
        headless=True  # Đổi thành False nếu muốn xem browser
    )

    try:
        # Test
        user_query = "Tôi muốn đi hóng gió ở HCM"
        location = "Ho Chi Minh City, Vietnam"

        recommendations = advisor.get_travel_suggestions(user_query, location)
        print_recommendations(recommendations)

    finally:
        # Đóng browser
        advisor.cleanup()
