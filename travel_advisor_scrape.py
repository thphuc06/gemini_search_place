# -*- coding: utf-8 -*-
import os
import sys
import json
import time
import urllib.parse
import hashlib
import re
import math
from typing import List, Optional, Tuple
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
import requests
from fuzzywuzzy import fuzz  # For fuzzy string matching
import unidecode  # For removing diacritics

# Fix encoding on Windows
if sys.platform == 'win32':
    import codecs
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    if hasattr(sys.stderr, 'buffer'):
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


def geocode_address(address: str) -> Optional[Tuple[float, float]]:
    """
    Convert địa chỉ thành tọa độ (lat, lon) sử dụng Nominatim (OpenStreetMap)

    Args:
        address: Địa chỉ cần geocode

    Returns:
        (latitude, longitude) hoặc None nếu không tìm thấy
    """
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": address,
            "format": "json",
            "limit": 1
        }
        headers = {
            "User-Agent": "TravelAdvisorSaigon/1.0"
        }

        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()

        if data and len(data) > 0:
            lat = float(data[0]["lat"])
            lon = float(data[0]["lon"])
            return (lat, lon)

        return None
    except Exception as e:
        print(f"   [WARNING] Geocoding failed: {e}")
        return None


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Tính khoảng cách giữa 2 điểm GPS bằng công thức Haversine

    Args:
        lat1, lon1: Tọa độ điểm 1
        lat2, lon2: Tọa độ điểm 2

    Returns:
        Khoảng cách tính bằng km
    """
    # Bán kính Trái Đất (km)
    R = 6371.0

    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    distance = R * c
    return distance


def normalize_place_name(name: str) -> str:
    """
    Chuẩn hóa tên địa điểm để so sánh

    Args:
        name: Tên địa điểm gốc

    Returns:
        Tên đã được chuẩn hóa (lowercase, không dấu, không ký tự đặc biệt)
    """
    if not name:
        return ""

    # Lowercase
    name = name.lower()

    # Remove diacritics (dấu tiếng Việt)
    name = unidecode.unidecode(name)

    # Remove common suffixes and location info after "-"
    name = re.sub(r'\s*-\s*chi nhanh.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*-\s*branch.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*-\s*[a-z\s]+$', '', name)  # Remove location after dash

    # Remove punctuation except spaces
    name = re.sub(r'[^\w\s]', ' ', name)

    # Remove extra spaces
    name = ' '.join(name.split())

    return name


def extract_brand_name(full_name: str) -> str:
    """
    Trích xuất brand name từ tên đầy đủ

    Args:
        full_name: "The Coffee House - Pasteur", "Highlands Coffee Bitexco"

    Returns:
        Brand name: "The Coffee House", "Highlands Coffee"
    """
    # Known chain brands
    known_brands = [
        "the coffee house",
        "highlands coffee",
        "starbucks",
        "phuc long",
        "cong caphe",
        "trung nguyen",
    ]

    full_name_lower = full_name.lower()

    # Check if known brand exists in name
    for brand in known_brands:
        if brand in full_name_lower:
            return brand

    # Fallback: Extract before dash
    match = re.search(r'^([^-]+)\s*-', full_name)
    if match:
        return match.group(1).strip()

    # Fallback: First 3 words
    words = full_name.split()
    return ' '.join(words[:min(3, len(words))])


def extract_name_from_google_maps_url(url: str) -> Optional[str]:
    """
    Trích xuất tên địa điểm từ Google Maps URL

    Args:
        url: "https://www.google.com/maps/place/Au+Parc+Café/@..."

    Returns:
        "Au Parc Café"
    """
    if not url:
        return None

    try:
        # Pattern: /place/NAME/@...
        match = re.search(r'/place/([^/@]+)', url)
        if match:
            # Decode URL encoding
            encoded_name = match.group(1)
            decoded_name = urllib.parse.unquote(encoded_name)
            # Replace + with space
            decoded_name = decoded_name.replace('+', ' ')
            return decoded_name
    except Exception as e:
        print(f"   [WARNING] Cannot extract name from URL: {e}")

    return None


def validate_place_name(expected_name: str, scraped_url: str, scraped_address: Optional[str] = None) -> Tuple[bool, str]:
    """
    Kiểm tra xem tên địa điểm scraped có khớp với expected không

    Args:
        expected_name: Tên từ Gemini gợi ý
        scraped_url: Google Maps URL đã scrape
        scraped_address: Address đã scrape (optional)

    Returns:
        (is_valid, reason) - (True/False, lý do)
    """
    # Extract name from URL
    scraped_name = extract_name_from_google_maps_url(scraped_url)

    if not scraped_name:
        return False, "Cannot extract name from URL"

    # Normalize both names
    expected_norm = normalize_place_name(expected_name)
    scraped_norm = normalize_place_name(scraped_name)

    # Strategy 1: Exact match (sau khi normalize)
    if expected_norm == scraped_norm:
        return True, f"Exact match: '{scraped_name}'"

    # Strategy 2: Brand name match
    expected_brand = normalize_place_name(extract_brand_name(expected_name))
    scraped_brand = normalize_place_name(extract_brand_name(scraped_name))

    if expected_brand and expected_brand in scraped_norm:
        return True, f"Brand match: '{expected_brand}' in '{scraped_name}'"

    # Strategy 3: Fuzzy match (similarity >= 70%)
    similarity = fuzz.ratio(expected_norm, scraped_norm)
    if similarity >= 70:
        return True, f"Fuzzy match ({similarity}%): '{scraped_name}'"

    # FAILED: Không match
    return False, f"No match (similarity: {similarity}%): Expected '{expected_name}' but got '{scraped_name}'"


def clean_json_string(text: str) -> str:
    """
    Clean và fix common JSON issues từ LLM response

    Args:
        text: Raw JSON string từ LLM

    Returns:
        Cleaned JSON string
    """
    # Remove markdown code blocks
    text = text.strip()
    if text.startswith("```json"):
        text = text.replace("```json", "", 1).strip()
    if text.startswith("```"):
        text = text.replace("```", "", 1).strip()
    if text.endswith("```"):
        text = text[:-3].strip()

    # Remove any text before first [ or {
    import re
    match = re.search(r'[\[\{]', text)
    if match:
        text = text[match.start():]

    # Remove any text after last ] or }
    last_bracket = max(text.rfind(']'), text.rfind('}'))
    if last_bracket != -1:
        text = text[:last_bracket + 1]

    # Fix common issues
    # 1. Remove trailing commas before } or ]
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)

    # 2. Replace smart quotes with regular quotes
    text = text.replace('"', '"').replace('"', '"')
    text = text.replace(''', "'").replace(''', "'")

    # 3. Remove control characters that break JSON
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)

    return text


def extract_radius_from_query(query: str) -> Optional[float]:
    """
    Trích xuất bán kính (km) từ query

    Args:
        query: "Tìm quán cafe gần tôi trong bán kính 2km"

    Returns:
        Bán kính (km) hoặc None
    """
    # Pattern: "2km", "2 km", "trong bán kính 2km", "cách tôi 2km"
    patterns = [
        r'(\d+\.?\d*)\s*km',
        r'bán kính\s*(\d+\.?\d*)',
        r'cách.*?(\d+\.?\d*)\s*km',
        r'trong vòng\s*(\d+\.?\d*)'
    ]

    for pattern in patterns:
        match = re.search(pattern, query.lower())
        if match:
            return float(match.group(1))

    return None

def extract_intent_with_gemini(query: str) -> dict:
    """
    Dùng Gemini để parse intent: radius (km), user_location, keyword, near_me.
    Trả về dict với keys: keyword, radius_km (float|None), user_location (str|None), near_me (bool).
    """
    prompt = f"""
Phân tích query tiếng Việt sau và trả về CHỈ JSON đúng định dạng (không giải thích gì thêm):

Query: "{query}"

Trả về JSON với các field sau (nếu không có thì để null):
{{
  "keyword": str,
  "radius_km": float hoặc null,
  "user_location": str hoặc null,
  "near_me": bool
}}
"""

    try:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise Exception("GEMINI_API_KEY not set")

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=200
            )
        )

        text = getattr(response, "text", "") or ""
        # Remove code fences if present
        text = re.sub(r'^```(?:json)?\s*', '', text.strip())
        text = re.sub(r'\s*```$', '', text).strip()

        data = json.loads(text)

        # Normalize fields
        radius = data.get("radius_km")
        if isinstance(radius, str) and radius.strip() == "":
            radius = None
        if radius is not None:
            try:
                radius = float(radius)
            except Exception:
                radius = None

        result = {
            "keyword": data.get("keyword") or query,
            "radius_km": radius,
            "user_location": data.get("user_location") or None,
            "near_me": bool(data.get("near_me"))
        }
        return result

    except Exception as e:
        print(f"[Gemini Parse Error] Fallback to regex: {e}")

        # Fallback simple heuristics
        radius = extract_radius_from_query(query)
        near_me = bool(re.search(r'\b(gần tôi|gần đây|quanh đây|near me|nearby)\b', query.lower()))

        # Try to extract a short user_location after prepositions like "ở", "tại"
        # NHƯNG KHÔNG lấy "tôi", "đây", "mình" làm địa điểm
        m = re.search(r'\b(?:ở|tại)\s+([^\.,;]+)', query, flags=re.IGNORECASE)
        user_loc = None
        if m:
            extracted = m.group(1).strip()
            # Loại bỏ các từ không phải địa điểm
            if not re.search(r'\b(tôi|đây|mình|ta)\b', extracted, flags=re.IGNORECASE):
                user_loc = extracted

        # Build a keyword by removing location and radius snippets
        keyword = query
        if m and user_loc:
            keyword = re.sub(re.escape(m.group(0)), '', keyword, flags=re.IGNORECASE)
        keyword = re.sub(r'(\d+\.?\d*\s*km|\btrong bán kính\b|\bgần (tôi|đây)\b|\bquanh đây\b)', '', keyword, flags=re.IGNORECASE).strip()
        if not keyword:
            keyword = query

        return {
            "keyword": keyword,
            "radius_km": radius,
            "user_location": user_loc,  # None nếu "gần tôi" mà không có địa điểm cụ thể
            "near_me": near_me
        }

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

        # Set language to Vietnamese to get Vietnamese reviews
        chrome_options.add_argument('--lang=vi')
        chrome_options.add_experimental_option('prefs', {'intl.accept_languages': 'vi,vi-VN'})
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
            current_url = self.driver.current_url
            result["google_maps_url"] = current_url

            # === PHÁT HIỆN VÀ XỬ LÝ CHAIN STORE PAGE ===
            # Chain store page có pattern: /search/ hoặc có nhiều kết quả thay vì 1 place cụ thể
            is_chain_page = "/search/" in current_url or not re.search(r'/place/[^/]+/@', current_url)

            if is_chain_page:
                print(f"   [CHAIN] Phat hien chain store hoac search results, tim location phu hop nhat...")
                try:
                    # Tìm tất cả kết quả trong sidebar
                    wait = WebDriverWait(self.driver, 5)

                    # Lấy tất cả kết quả
                    result_links = wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a[href*='/place/']"))
                    )

                    if result_links and len(result_links) > 0:
                        print(f"   [CHAIN] Tim thay {len(result_links)} ket qua, dang chon location tot nhat...")

                        # SMART SELECTION với FuzzyWuzzy
                        best_match = None
                        best_score = 0
                        best_link = None

                        # Chuẩn hóa tên query
                        query_normalized = normalize_place_name(place_name)

                        for link in result_links[:10]:  # Chỉ check 10 kết quả đầu tiên (tốc độ)
                            try:
                                # Lấy tên từ href
                                href = link.get_attribute("href")
                                candidate_name = extract_name_from_google_maps_url(href)

                                if candidate_name:
                                    candidate_normalized = normalize_place_name(candidate_name)

                                    # Strategy 1: Exact match (sau khi normalize)
                                    if query_normalized == candidate_normalized:
                                        best_match = candidate_name
                                        best_score = 100
                                        best_link = link
                                        print(f"   [MATCH] Exact match: '{candidate_name}'")
                                        break  # Tìm thấy exact match, dừng ngay

                                    # Strategy 2: Fuzzy match
                                    score = fuzz.ratio(query_normalized, candidate_normalized)

                                    # Bonus: Token set ratio (xử lý thứ tự từ khác nhau)
                                    token_score = fuzz.token_set_ratio(query_normalized, candidate_normalized)
                                    final_score = max(score, token_score)

                                    if final_score > best_score:
                                        best_score = final_score
                                        best_match = candidate_name
                                        best_link = link

                            except Exception:
                                continue  # Skip lỗi, tiếp tục với result khác

                        # Quyết định click vào location nào
                        if best_match and best_score >= 60:  # Threshold: 60%
                            print(f"   [OK] Chon: '{best_match}' (match: {best_score}%)")
                            best_link.click()
                            time.sleep(3)  # Wait for place details to load

                            # Update URL
                            result["google_maps_url"] = self.driver.current_url

                            # Validate tên địa điểm sau khi chọn
                            is_valid, reason = validate_place_name(
                                expected_name=place_name,
                                scraped_url=result["google_maps_url"]
                            )

                            if is_valid:
                                print(f"   [VALIDATE] ✅ {reason}")
                            else:
                                print(f"   [VALIDATE] ⚠️ {reason}")
                                print(f"   [INFO] Tiep tuc scrape (best effort)")

                        else:
                            # Không tìm thấy match tốt, fallback về kết quả đầu tiên
                            print(f"   [WARNING] Khong tim thay match tot (best: {best_score}%), chon ket qua dau tien")
                            result_links[0].click()
                            time.sleep(3)
                            result["google_maps_url"] = self.driver.current_url

                    else:
                        print(f"   [WARNING] Khong tim thay ket qua cu the, su dung trang search")

                except Exception as e:
                    print(f"   [WARNING] Khong the chon specific location: {e}")
                    # Tiếp tục với trang search (best effort)

            # === 1. LẤY HÌNH ẢNH (TỐI ĐA 5 ẢNH, CHỌN ẢNH TỐT NHẤT) ===
            # IMPROVED: Click vào Photos tab, scroll, wait, và retry logic với exponential backoff
            max_image_retries = 3

            # Step 1: Click vào Photos tab để load đầy đủ ảnh (nếu có)
            try:
                print("   [PHOTOS] Dang mo tab Photos...")
                # Tìm button Photos/Hình ảnh
                photo_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button[role='tab']")
                for btn in photo_buttons:
                    btn_text = btn.text.lower()
                    if "photo" in btn_text or "hình" in btn_text or "ảnh" in btn_text:
                        btn.click()
                        time.sleep(2)  # Wait for photos to load
                        print("   [OK] Da mo tab Photos!")
                        break
            except Exception as e:
                print(f"   [INFO] Khong tim thay tab Photos, su dung anh tu trang chinh: {e}")

            # Step 2: Scroll nhẹ để trigger lazy-loading
            try:
                for _ in range(2):
                    self.driver.execute_script("window.scrollBy(0, 300)")
                    time.sleep(0.3)
            except:
                pass

            # Step 3: Retry logic với exponential backoff và multiple selectors
            for img_attempt in range(max_image_retries):
                try:
                    # Exponential backoff: 1s, 2s, 4s
                    if img_attempt > 0:
                        delay = 2 ** img_attempt
                        time.sleep(delay)
                        print(f"   [RETRY] Thu lai lay hinh anh, lan {img_attempt + 1}/{max_image_retries}...")

                    # Wait for at least 1 high-quality image to load (chỉ lần đầu)
                    if img_attempt == 0:
                        try:
                            wait = WebDriverWait(self.driver, 8)
                            wait.until(lambda driver: any(
                                ("googleusercontent.com" in img.get_attribute("src") or "ggpht.com" in img.get_attribute("src"))
                                and "=w" in img.get_attribute("src")
                                for img in driver.find_elements(By.TAG_NAME, "img")
                            ))
                            print("   [OK] Da phat hien hinh anh chat luong cao!")
                        except:
                            print("   [INFO] Timeout waiting for high-quality images, thu crawl luon...")

                    # Strategy 1: Tìm ảnh từ <img> tags (primary method)
                    images = self.driver.find_elements(By.TAG_NAME, "img")
                    candidate_images = []

                    for img in images:
                        try:
                            src = img.get_attribute("src")
                            if src and ("googleusercontent.com" in src or "ggpht.com" in src):
                                # Filter: Phải có size parameter
                                if "=w" in src:
                                    # Loại bỏ icon nhỏ
                                    if any(x in src for x in ["=w30", "=w48", "=w24", "=w32", "=w64"]):
                                        continue

                                    # Parse size từ URL
                                    import re
                                    size_match = re.search(r'=w(\d+)(?:-h(\d+))?', src)
                                    if size_match:
                                        width = int(size_match.group(1))
                                        height = int(size_match.group(2)) if size_match.group(2) else width

                                        resolution = width * height

                                        # Filter: Chỉ lấy ảnh có resolution >= 100x100
                                        if resolution >= 10000:
                                            # Loại trùng lặp: Kiểm tra xem URL đã tồn tại chưa
                                            url_base = src.split('=w')[0]  # Lấy base URL
                                            if not any(img["url"].startswith(url_base) for img in candidate_images):
                                                candidate_images.append({
                                                    "url": src,
                                                    "width": width,
                                                    "height": height,
                                                    "resolution": resolution
                                                })

                                        if len(candidate_images) >= 5:  # Đủ 5 ảnh, dừng
                                            break
                        except:
                            # Bỏ qua ảnh lỗi, tiếp tục với ảnh khác
                            continue

                    # Strategy 2: Fallback - Tìm ảnh từ background-image CSS (nếu không đủ ảnh)
                    if len(candidate_images) < 3 and img_attempt == max_image_retries - 1:
                        print("   [INFO] Thu fallback: Tim anh tu CSS background-image...")
                        try:
                            elements_with_bg = self.driver.find_elements(By.CSS_SELECTOR, "div[style*='background-image']")
                            for elem in elements_with_bg:
                                style = elem.get_attribute("style")
                                if style:
                                    import re
                                    url_match = re.search(r'url\(["\']?(https?://[^"\']+)["\']?\)', style)
                                    if url_match:
                                        bg_url = url_match.group(1)
                                        if "googleusercontent.com" in bg_url or "ggpht.com" in bg_url:
                                            # Parse size tương tự
                                            size_match = re.search(r'=w(\d+)(?:-h(\d+))?', bg_url)
                                            if size_match:
                                                width = int(size_match.group(1))
                                                height = int(size_match.group(2)) if size_match.group(2) else width
                                                if width * height >= 10000:
                                                    candidate_images.append({
                                                        "url": bg_url,
                                                        "width": width,
                                                        "height": height,
                                                        "resolution": width * height
                                                    })
                                                    if len(candidate_images) >= 5:
                                                        break
                        except Exception:
                            pass

                    # Xử lý kết quả
                    if candidate_images:
                        # Sắp xếp theo resolution giảm dần
                        candidate_images.sort(key=lambda x: x["resolution"], reverse=True)

                        # Loại bỏ duplicate URLs
                        seen_urls = set()
                        unique_images = []
                        for img in candidate_images:
                            url_key = img["url"].split('=w')[0]  # Base URL làm key
                            if url_key not in seen_urls:
                                seen_urls.add(url_key)
                                unique_images.append(img)

                        # Lưu kết quả
                        result["image_urls"] = [img["url"] for img in unique_images[:5]]  # Max 5 ảnh
                        result["image_url"] = unique_images[0]["url"]  # Ảnh tốt nhất

                        print(f"   [OK] Da lay {len(result['image_urls'])} hinh anh! (Anh tot nhat: {unique_images[0]['width']}x{unique_images[0]['height']})")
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

    def _detect_location_query(self, user_input: str) -> bool:
        """Kiểm tra xem query có cần vị trí cụ thể không"""
        location_keywords = [
            "gần tôi", "gần đây", "xung quanh tôi", "quanh đây",
            "nearby", "near me", "around me", "trong bán kính",
            "cách tôi", "gần vị trí"
        ]
        return any(keyword in user_input.lower() for keyword in location_keywords)

    def get_gemini_recommendations(self, user_input: str, user_location: str = None, max_retries: int = 3, num_places: int = 10) -> List[dict]:
        """
        Dùng Gemini làm travel expert để suggest địa điểm

        Args:
            user_input: Query từ user
            user_location: Vị trí cụ thể của user (nếu có)
            max_retries: Số lần retry nếu lỗi
            num_places: Số lượng địa điểm muốn suggest (default: 10)
        """

        # Kiểm tra nếu query cần vị trí nhưng không có
        if self._detect_location_query(user_input) and not user_location:
            raise ValueError(
                "Query yêu cầu vị trí cụ thể. Vui lòng cung cấp địa chỉ hoặc khu vực của bạn.\n"
                "Ví dụ: 'Tìm địa điểm vui chơi gần Quận 1' hoặc chọn location trong sidebar."
            )

        # Xây dựng context về location
        location_context = ""
        if user_location:
            location_context = f"\n\nVị trí của người dùng: {user_location}"
            location_context += "\nHãy ưu tiên các địa điểm GẦN vị trí này nhất."

        prompt = f"""You are an experienced travel expert in Vietnam. You understand BOTH Vietnamese and English queries.

User query: {user_input}{location_context}

IMPORTANT - Language Understanding:
- If query is in English (e.g., "Bun Bo Hue", "good pho", "coffee shop"), understand Vietnamese dish names and locations
- If query is in Vietnamese (e.g., "Bún Bò Huế", "phở ngon", "quán cafe"), work normally
- Common translations: Bun Bo = Bún Bò, Pho = Phở, Banh Mi = Bánh Mì, Coffee = Cafe/Cà phê

Suggest EXACTLY {num_places} REAL, EXISTING places in Vietnam. Each place must have:
- name: Exact place name (searchable on Google Maps - use VIETNAMESE name with proper diacritics)
- address: Specific address (street number, street name, district)
- description: Brief description (1-2 sentences) why to visit
- category: Place type (restaurant, cafe, museum, park, shopping, nightlife)
- price_range: Price range (e.g., "50,000 - 150,000 VND" or "Free" for public places)
- specialty: Signature dish or highlight

Return as JSON array in this format:
[
  {{
    "name": "Place name in Vietnamese",
    "address": "Specific address",
    "description": "Description",
    "category": "restaurant",
    "price_range": "50,000 - 150,000 VND",
    "specialty": "Signature dish"
  }}
]

CRITICAL JSON RULES:
- ONLY return valid JSON array, NO explanatory text before or after
- Use DOUBLE QUOTES (") for all strings, NEVER single quotes (')
- NO newlines (\n) inside strings - write everything on one line
- NO unescaped quotes inside strings - use \\" if needed
- NO trailing commas in arrays or objects
- Keep description SHORT (max 100 characters) in 1 sentence
- Escape special characters properly: \\" for quotes, \\\\ for backslash
- Use proper Vietnamese place names (with diacritics) even if query is in English

EXAMPLE of VALID JSON:
[
  {{"name": "Phở Hòa", "address": "260 Pasteur, Q1", "description": "Famous pho restaurant with authentic flavors.", "category": "restaurant", "price_range": "50,000 - 100,000 VND", "specialty": "Phở bò"}}
]"""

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

                # Clean JSON string
                text = clean_json_string(text)

                # Try to parse JSON với multiple fallback methods
                try:
                    # Attempt 1: Standard json.loads()
                    return json.loads(text)
                except json.JSONDecodeError as e:
                    print(f"   [WARNING] JSON parse error: {e}")
                    print(f"   [DEBUG] Response text (first 300 chars): {text[:300]}...")

                    # Attempt 2: json5 - Supports more flexible JSON syntax
                    try:
                        import json5
                        parsed = json5.loads(text)
                        print(f"   [OK] Parsed with json5!")
                        return parsed
                    except Exception as e2:
                        print(f"   [WARNING] json5 failed: {e2}")

                    # Attempt 3: json-repair - Auto-repairs broken JSON
                    try:
                        from json_repair import repair_json
                        repaired = repair_json(text)
                        parsed = json.loads(repaired)
                        print(f"   [OK] Repaired and parsed with json-repair!")
                        return parsed
                    except Exception as e3:
                        print(f"   [WARNING] json-repair failed: {e3}")

                    # Attempt 4: demjson3 - Very lenient JSON parser
                    try:
                        import demjson3
                        parsed = demjson3.decode(text)
                        print(f"   [OK] Parsed with demjson3!")
                        return parsed
                    except Exception as e4:
                        print(f"   [WARNING] demjson3 failed: {e4}")

                    # Attempt 5: Manual fixes
                    try:
                        import re
                        # Fix single quotes → double quotes
                        text_fixed = text.replace("'", '"')
                        # Remove trailing commas
                        text_fixed = re.sub(r',\s*}', '}', text_fixed)
                        text_fixed = re.sub(r',\s*]', ']', text_fixed)

                        parsed = json.loads(text_fixed)
                        print(f"   [OK] Manual fix worked!")
                        return parsed
                    except json.JSONDecodeError:
                        print(f"   [WARNING] Manual fix failed")

                    # Attempt 6: Extract JSON array with regex
                    try:
                        print(f"   [INFO] Attempting regex extraction...")
                        import re
                        match = re.search(r'\[\s*\{.*\}\s*\]', text, re.DOTALL)
                        if match:
                            json_str = match.group(0)
                            parsed = json.loads(json_str)
                            print(f"   [OK] Extracted JSON with regex!")
                            return parsed
                    except Exception:
                        pass

                    # If all attempts fail, retry or raise
                    if attempt < max_retries - 1:
                        print(f"   [RETRY] All parse methods failed, retrying with Gemini... ({attempt + 2}/{max_retries})")
                        time.sleep(2)
                        continue
                    else:
                        # Last resort: Save raw response for debugging
                        debug_file = Path(".cache") / f"gemini_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                        try:
                            with open(debug_file, 'w', encoding='utf-8') as f:
                                f.write(text)
                            print(f"   [DEBUG] Saved raw response to: {debug_file}")
                        except:
                            pass
                        raise Exception(f"Failed to parse JSON after trying all methods: {e}")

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
        gemini_address = gemini_rec.get("address")  # Get address from Gemini if available

        cache_key = self._get_cache_key(place_name, location)

        # Thử load từ cache trước
        scraped_data = self._load_from_cache(cache_key)

        if scraped_data is None:
            # Nếu không có cache, scrape mới
            print(f"   [SCRAPE] Scraping Google Maps cho '{place_name}'...")

            # Nếu Gemini cung cấp address cụ thể, dùng nó để tăng độ chính xác
            search_query = place_name
            if gemini_address:
                # Thêm address vào query để tránh trúng chain store page
                search_query = f"{place_name}, {gemini_address}"
                print(f"   [INFO] Su dung address tu Gemini: {gemini_address}")

            scraped_data = self.scraper.scrape_place_info(search_query, location, num_reviews=num_reviews)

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

    def _requires_specific_location(self, query: str, intent: dict) -> bool:
        """
        Kiểm tra xem query có YÊU CẦU vị trí cụ thể không

        Trả về True nếu:
        - Có "gần tôi", "quanh đây" (near_me=True)
        - HOẶC là activity query chung chung ("đi dạo", "vui chơi") mà KHÔNG có địa điểm cụ thể
        """
        # Case 1: Có "gần tôi", "quanh đây"
        if intent["near_me"]:
            return True

        # Case 2: Activity queries chung chung (không có địa điểm cụ thể)
        # VD: "tôi muốn đi dạo", "tìm địa điểm vui chơi", "ăn gì"
        activity_keywords = [
            r'\b(đi dạo|dạo chơi|đi chơi|vui chơi|giải trí|thư giãn|hóng gió|ngắm cảnh)\b',
            r'\b(ăn gì|ăn uống|đi ăn|tìm quán|tìm nhà hàng|tìm cafe|tìm quán)\b',
            r'\b(mua sắm|shopping|mua đồ)\b',
            r'\b(tìm địa điểm|gợi ý|recommend)\b'
        ]

        has_activity = any(re.search(pattern, query.lower()) for pattern in activity_keywords)

        # Nếu có activity keyword NHƯNG KHÔNG có địa điểm cụ thể
        if has_activity and not intent["user_location"]:
            # Kiểm tra xem có mention địa điểm cụ thể không
            # VD: "đi dạo ở Quận 1" → có địa điểm → OK
            # VD: "tôi muốn đi dạo" → không có → BLOCK
            location_patterns = [
                r'\b(ở|tại|quận|phường|đường|phố)\s+\w+',
                r'\b(quận \d+|district \d+)\b',
                r'\b(sài gòn|hà nội|đà nẵng)\b'
            ]
            has_location_mention = any(re.search(pattern, query.lower()) for pattern in location_patterns)

            if not has_location_mention:
                return True  # Cần location!

        return False

    def get_travel_suggestions(self, user_input: str, location: str, user_location: str = None, radius_km: float = None, num_places: int = 10):
        print(f"\n[AI] Đang phân tích ý định người dùng...")

        # ⚡ QUICK PRE-VALIDATION: Check for obvious "near me" queries without location
        # This catches common cases BEFORE expensive Gemini API call
        near_me_patterns = [
            r'\b(gần tôi|quanh đây|gần mình|quanh tôi)\b',
        ]
        has_near_me_phrase = any(re.search(pattern, user_input.lower()) for pattern in near_me_patterns)

        if has_near_me_phrase and not user_location:
            raise ValueError(
                "❌ Bạn cần cung cấp vị trí cụ thể!\n\n"
                "Vui lòng:\n"
                "1. Nhập địa chỉ vào ô 'Vị trí của bạn' trong sidebar\n"
                "   VD: Quận 1, Nguyễn Huệ, Bến Thành Market, Nhà Thờ Đức Bà\n\n"
                "2. Hoặc sửa lại câu query với vị trí cụ thể:\n"
                f"   VD: '{user_input.replace('gần tôi', 'ở Quận 1').replace('quanh đây', 'ở Quận 1')}'\n"
                f"   VD: 'Tìm quán cafe gần Bến Thành Market'"
            )

        # Bước 1: Dùng Gemini parse intent
        intent = extract_intent_with_gemini(user_input)

        # Bước 2: Kiểm tra nếu query yêu cầu location cụ thể (FULL validation)
        extracted_user_location = intent["user_location"] or user_location

        if self._requires_specific_location(user_input, intent):
            # BLOCK nếu không có vị trí
            if not extracted_user_location:
                # Tạo example dựa trên keyword
                keyword = intent['keyword']
                raise ValueError(
                    "❌ Bạn cần cung cấp vị trí cụ thể!\n\n"
                    "Vui lòng:\n"
                    "1. Nhập địa chỉ vào ô 'Vị trí của bạn' trong sidebar\n"
                    "   VD: Quận 1, Nguyễn Huệ, Bến Thành Market, Nhà Thờ Đức Bà\n\n"
                    "2. Hoặc sửa lại câu query với vị trí cụ thể:\n"
                    f"   VD: '{keyword} ở Quận 1'\n"
                    f"   VD: '{keyword} gần Bến Thành Market'\n"
                    f"   VD: '{keyword} khu vực trung tâm'"
                )

            # Xác định bán kính: ưu tiên query > UI > default
            final_radius_km = intent["radius_km"] or radius_km or 2.0
            if not intent["radius_km"]:
                if radius_km:
                    print(f"→ Sử dụng bán kính từ UI: {final_radius_km}km")
                else:
                    print(f"→ Sử dụng bán kính mặc định: {final_radius_km}km")
                    print(f"   (Bạn có thể chỉ định: '{user_input} trong bán kính 5km')")
        else:
            # Không yêu cầu location-based search
            final_radius_km = intent["radius_km"] or radius_km

        print(f"→ Tìm: {intent['keyword']}")
        if final_radius_km: print(f"→ Bán kính: {final_radius_km}km")
        if extracted_user_location: print(f"→ Vị trí: {extracted_user_location}")
        if intent["near_me"]: print(f"→ Gần người dùng")

        # Bước 3: Geocode vị trí người dùng (nếu có)
        user_coords = None
        if extracted_user_location:
            print(f"\n[GEOCODE] Đang xác định tọa độ của '{extracted_user_location}'...")
            user_coords = geocode_address(f"{extracted_user_location}, {location}")
            if user_coords:
                print(f"   [OK] Tọa độ: {user_coords[0]:.4f}, {user_coords[1]:.4f}")
            else:
                print(f"   [WARNING] Không tìm thấy tọa độ cho '{extracted_user_location}'")
                # Thử geocode với location mặc định
                user_coords = geocode_address(extracted_user_location)
                if user_coords:
                    print(f"   [OK] Tìm thấy tọa độ: {user_coords[0]:.4f}, {user_coords[1]:.4f}")
                elif intent["near_me"]:
                    # Nếu vẫn không tìm được và là location-based query → ERROR
                    raise ValueError(
                        f"❌ Không thể xác định vị trí '{extracted_user_location}'!\n\n"
                        "Vui lòng kiểm tra lại địa chỉ:\n"
                        "- Thử thêm thông tin: 'Quận 1, HCM' thay vì chỉ 'Quận 1'\n"
                        "- Hoặc dùng tên địa điểm nổi tiếng: 'Bến Thành Market', 'Nhà Thờ Đức Bà'\n"
                        "- Hoặc sử dụng địa chỉ đầy đủ: '123 Nguyễn Huệ, Quận 1'"
                    )

        # Bước 4: Xây dựng prompt với thông tin location đầy đủ
        location_instruction = ""
        if extracted_user_location:
            location_instruction = f"\n\nNgười dùng đang ở: {extracted_user_location}"
            if final_radius_km:
                location_instruction += f"\nHãy ưu tiên các địa điểm GẦN VỊ TRÍ NÀY trong bán kính {final_radius_km}km."
            else:
                location_instruction += f"\nHãy ưu tiên các địa điểm GẦN vị trí này nhất."

        # Gọi Gemini để lấy recommendations
        gemini_recommendations = self.get_gemini_recommendations(
            user_input=intent['keyword'] + location_instruction,
            user_location=extracted_user_location,
            num_places=num_places
        )

        print(f"\n[OK] Gemini da goi y {len(gemini_recommendations)} dia diem\n")

        # Bước 5: Enrich mỗi recommendation bằng scraping
        # ⚡ PARALLEL SCRAPING để tăng tốc
        enriched_recommendations = []

        # Check if parallel scraping is beneficial (>2 places)
        use_parallel = len(gemini_recommendations) > 2

        if use_parallel:
            import concurrent.futures

            print(f"⚡ [PARALLEL] Scraping {len(gemini_recommendations)} địa điểm cùng lúc...")

            # Function wrapper for parallel execution
            def scrape_with_index(idx_rec):
                i, rec = idx_rec
                print(f"[{i}/{len(gemini_recommendations)}] Dang xu ly: {rec['name']}")
                return self.enrich_recommendation(rec, location)

            # Use ThreadPoolExecutor for parallel scraping
            max_workers = min(3, len(gemini_recommendations))  # Max 3 threads to avoid overwhelming
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Submit all tasks
                indexed_recs = list(enumerate(gemini_recommendations, 1))
                enriched_recommendations = list(executor.map(scrape_with_index, indexed_recs))

            print(f"⚡ [PARALLEL] Hoàn thành scraping song song!")
        else:
            # Sequential scraping for <= 2 places
            for i, rec in enumerate(gemini_recommendations, 1):
                print(f"[{i}/{len(gemini_recommendations)}] Dang xu ly: {rec['name']}")
                enriched = self.enrich_recommendation(rec, location)
                enriched_recommendations.append(enriched)

        # Continue với filtering
        filtered_recommendations = []
        for i, enriched in enumerate(enriched_recommendations, 1):
            # Filter theo radius nếu có
            if user_coords and final_radius_km and enriched.address:
                # Geocode địa chỉ của place
                place_coords = geocode_address(enriched.address)

                if place_coords:
                    distance = haversine_distance(
                        user_coords[0], user_coords[1],
                        place_coords[0], place_coords[1]
                    )
                    print(f"[{i}/{len(enriched_recommendations)}] {enriched.name} - Cach {distance:.2f} km")

                    # Chỉ thêm nếu trong bán kính
                    if distance <= final_radius_km:
                        filtered_recommendations.append(enriched)
                    else:
                        print(f"   [SKIP] Ngoai ban kinh {final_radius_km} km")
                else:
                    # Không geocode được, vẫn giữ lại
                    filtered_recommendations.append(enriched)
            else:
                # Không filter, thêm tất cả
                filtered_recommendations.append(enriched)

        print(f"\n[OK] Hoan thanh! Tim duoc {len(filtered_recommendations)} dia diem")
        if final_radius_km and user_coords:
            print(f"     (Trong ban kinh {final_radius_km} km)\n")
        else:
            print()

        return filtered_recommendations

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
