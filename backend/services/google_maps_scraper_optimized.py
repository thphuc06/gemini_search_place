# -*- coding: utf-8 -*-
"""
Google Maps Scraper - Optimized for low memory usage
Tối ưu để tránh crash máy
"""
import time
import urllib.parse
import hashlib
import re
from typing import List, Optional, Dict
from datetime import datetime, timedelta
from pathlib import Path
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup


def convert_relative_time_to_date(relative_time: str) -> str:
    """Convert 'a month ago' thành DD/MM/YYYY"""
    if not relative_time:
        return None

    now = datetime.now()
    text = relative_time.lower()

    try:
        number_match = re.search(r'(\d+)', text)
        number = int(number_match.group(1)) if number_match else 1

        if 'day' in text or 'ngay' in text or 'ngày' in text:
            date = now - timedelta(days=number)
        elif 'week' in text or 'tuan' in text or 'tuần' in text:
            date = now - timedelta(weeks=number)
        elif 'month' in text or 'thang' in text or 'tháng' in text:
            date = now - timedelta(days=number * 30)
        elif 'year' in text or 'nam' in text or 'năm' in text:
            date = now - timedelta(days=number * 365)
        else:
            return relative_time

        return date.strftime("%d/%m/%Y")
    except Exception:
        return relative_time


class GoogleMapsScraper:
    """Scraper tối ưu để tránh crash máy"""

    def __init__(self, headless: bool = True, cache_dir: str = ".cache"):
        self.headless = headless
        self.driver = None
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_ttl = timedelta(days=7)
        self.max_wait_time = 8  # Giảm timeout
        self._is_initialized = False

    def init_driver(self):
        """Khởi tạo Chrome với cấu hình tối ưu memory"""
        if self.driver and self._is_initialized:
            return
        
        # Cleanup driver cũ
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument('--headless=new')  # Headless mode mới
        
        # Tối ưu memory và performance
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-logging')
        options.add_argument('--disable-software-rasterizer')
        options.add_argument('--disable-background-networking')
        options.add_argument('--disable-default-apps')
        options.add_argument('--disable-sync')
        options.add_argument('--disable-translate')
        options.add_argument('--mute-audio')
        options.add_argument('--no-first-run')
        options.add_argument('--window-size=1920,1080')  # High resolution cho ảnh chất lượng cao
        options.add_argument('--js-flags=--max-old-space-size=512')  # Giới hạn JS heap
        
        # Block content không cần thiết
        options.add_experimental_option('prefs', {
            'profile.default_content_setting_values': {
                'notifications': 2,
                'media_stream': 2,
            }
        })
        
        try:
            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(self.max_wait_time)
            self._is_initialized = True
            print(" Chrome WebDriver initialized (optimized)")
        except Exception as e:
            print(f" Failed to initialize Chrome: {e}")
            raise

    def _get_cache_key(self, place_name: str, address: str) -> str:
        """Generate cache key từ place_name + address"""
        key_str = f"{place_name.lower()}_{address.lower()}"
        return hashlib.md5(key_str.encode('utf-8')).hexdigest()

    def _load_from_cache(self, place_name: str, address: str) -> Optional[Dict]:
        """Load data từ cache nếu còn hạn"""
        cache_key = self._get_cache_key(place_name, address)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached = json.load(f)
            
            cached_time = datetime.fromisoformat(cached['timestamp'])
            if datetime.now() - cached_time < self.cache_ttl:
                return cached['data']
        except Exception as e:
            print(f" Cache load error: {e}")
        
        return None

    def _save_to_cache(self, place_name: str, address: str, data: Dict):
        """Save data vào cache"""
        cache_key = self._get_cache_key(place_name, address)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'data': data
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f" Cache save error: {e}")

    def scrape_place_info(self, place_name: str, address: str = "", num_images: int = 3, num_reviews: int = 5) -> dict:
        """
        Scrape thông tin địa điểm - OPTIMIZED
        
        Args:
            place_name: Tên địa điểm
            address: Địa chỉ (optional)
            num_images: Số ảnh (max 5)
            num_reviews: Số reviews (max 10)
        """
        # Giới hạn để tránh quá tải
        num_images = min(num_images, 5)
        num_reviews = min(num_reviews, 10)
        
        # Check cache trước
        cached = self._load_from_cache(place_name, address)
        if cached:
            print(f" Cache hit: {place_name}")
            return cached
        
        print(f" Scraping: {place_name}")
        if address:
            print(f"    With address: {address}")
        
        try:
            self.init_driver()
            
            # Build search query: Tên + Địa chỉ (nếu có)
            if address:
                search_query = f"{place_name}, {address}"
            else:
                search_query = place_name
            
            print(f"    Search query: {search_query}")
            search_url = f"https://www.google.com/maps/search/{urllib.parse.quote(search_query)}"
            
            self.driver.get(search_url)
            time.sleep(4)  # Tăng wait time để trang load đầy đủ
            
            # Click vào địa điểm đầu tiên - thử nhiều cách
            place_found = False
            
            # Method 1: CSS selector - a[href*="/place/"]
            try:
                first_result = self.driver.find_element(By.CSS_SELECTOR, 'a[href*="/place/"]')
                first_result.click()
                time.sleep(3)
                print(f"    Found and clicked on place (CSS)")
                place_found = True
            except:
                pass
            
            # Method 2: XPath - tìm link có chứa /place/
            if not place_found:
                try:
                    first_result = self.driver.find_element(By.XPATH, '//a[contains(@href, "/place/")]')
                    first_result.click()
                    time.sleep(3)
                    print(f"    Found and clicked on place (XPath)")
                    place_found = True
                except:
                    pass
            
            # Method 3: Tìm theo class name của result item
            if not place_found:
                try:
                    first_result = self.driver.find_element(By.CSS_SELECTOR, 'div.Nv2PK a')
                    first_result.click()
                    time.sleep(3)
                    print(f"    Found and clicked on place (Class)")
                    place_found = True
                except:
                    pass
            
            # Fallback: Thử search chỉ với tên địa điểm
            if not place_found:
                print(f"    No place found with full query")
                
                if address:
                    print(f"    Retrying with place name only...")
                    search_url_fallback = f"https://www.google.com/maps/search/{urllib.parse.quote(place_name)}"
                    self.driver.get(search_url_fallback)
                    time.sleep(4)
                    
                    # Thử lại các methods
                    for method_name, method_fn in [
                        ("CSS", lambda: self.driver.find_element(By.CSS_SELECTOR, 'a[href*="/place/"]')),
                        ("XPath", lambda: self.driver.find_element(By.XPATH, '//a[contains(@href, "/place/")]')),
                        ("Class", lambda: self.driver.find_element(By.CSS_SELECTOR, 'div.Nv2PK a'))
                    ]:
                        try:
                            result = method_fn()
                            result.click()
                            time.sleep(3)
                            print(f"    Found with fallback search ({method_name})")
                            place_found = True
                            break
                        except:
                            continue
            
            if not place_found:
                print(f"    Unable to find place on Google Maps - returning empty result")
                return self._empty_result()
            
            # Get page source
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            print(f"    Scraping details...")
            
            # 1. Images
            print(f"       Getting images...")
            images = self._scrape_images(num_images)
            
            # 2. Phone
            print(f"       Getting phone...")
            phone = self._scrape_phone(soup)
            
            # 3. Website
            print(f"       Getting website...")
            website = self._scrape_website(soup)
            
            # 4. Rating
            print(f"       star Getting rating...")
            rating = self._scrape_rating(soup)
            
            # 5. Price level
            print(f"       Getting price level...")
            price_level = self._scrape_price_level(soup)
            
            # 6. Description
            print(f"       Getting description...")
            description = self._scrape_description()
            
            # 7. Reviews
            print(f"       Getting reviews...")
            reviews = self._scrape_reviews(num_reviews)
            
            result = {
                "images": images,
                "phone": phone,
                "website": website,
                "description": description,
                "reviews": reviews,
                "rating": rating,
                "price": price_level  # Đổi từ price_level thành price
            }
            
            # Save cache
            self._save_to_cache(place_name, address, result)
            
            # Summary log
            summary_parts = []
            if images:
                summary_parts.append(f"{len(images)} images")
            if phone:
                summary_parts.append("phone")
            if website:
                summary_parts.append("website")
            if rating:
                summary_parts.append(f"rating {rating} star")
            if price_level:
                summary_parts.append(f"price: {price_level}")
            if description:
                summary_parts.append("description")
            if reviews:
                summary_parts.append(f"{len(reviews)} reviews")
            
            print(f"    Scraped: {', '.join(summary_parts) if summary_parts else 'no data'}")
            
            return result
            
        except Exception as e:
            print(f" Scrape error: {e}")
            # Cleanup on error
            if self.driver:
                try:
                    self.driver.refresh()
                except:
                    pass
            return self._empty_result()

    def _empty_result(self) -> dict:
        """Return empty result structure"""
        return {
            "images": [],
            "phone": None,
            "website": None,
            "description": None,
            "reviews": [],
            "rating": None,
            "price": None  # Đổi từ price_level thành price
        }

    def _scrape_images(self, num_images: int) -> List[str]:
        """Scrape images - tối ưu"""
        images = []
        try:
            # Try to find and click Photos tab
            photos_button = None
            try:
                # Method 1: By aria-label with "Photo"
                photos_button = self.driver.find_element(By.XPATH, '//button[contains(@aria-label, "Photo") or contains(@aria-label, "Ảnh")]')
            except:
                try:
                    # Method 2: By text content
                    photos_button = self.driver.find_element(By.XPATH, '//button[contains(text(), "Photos") or contains(text(), "Ảnh")]')
                except:
                    print(" Cannot find Photos button, skipping images")
                    return images
            
            if photos_button:
                photos_button.click()
                time.sleep(2)
                
                # Get image elements
                img_elements = self.driver.find_elements(By.CSS_SELECTOR, 'img[src*="googleusercontent"]')
                
                for img in img_elements[:num_images * 2]:  # Get extra để filter
                    src = img.get_attribute('src')
                    if src and 'googleusercontent' in src:
                        # Upgrade to highest resolution (1920x1440)
                        high_res = re.sub(r'=w\d+-h\d+', '=w1920-h1440', src)
                        if high_res not in images:
                            images.append(high_res)
                        if len(images) >= num_images:
                            break
                
                # Back to main view
                self.driver.back()
                time.sleep(1)
            
        except Exception as e:
            print(f" Image scrape error: {e}")
        
        return images[:num_images]

    def _scrape_phone(self, soup: BeautifulSoup) -> Optional[str]:
        """Scrape phone number"""
        try:
            # Method 1: Find phone with regex
            phone_pattern = r'[\+\(]?[0-9][0-9 .\-\(\)]{8,}[0-9]'
            text = soup.get_text()
            matches = re.findall(phone_pattern, text)
            
            for match in matches:
                if len(re.findall(r'\d', match)) >= 9:
                    return match.strip()
            
            # Method 2: Find button with phone
            phone_buttons = soup.find_all('button', {'aria-label': re.compile(r'phone|điện thoại', re.I)})
            if phone_buttons:
                return phone_buttons[0].get_text(strip=True)
                
        except Exception as e:
            print(f" Phone error: {e}")
        
        return None

    def _scrape_website(self, soup: BeautifulSoup) -> Optional[str]:
        """Scrape website"""
        try:
            website_links = soup.find_all('a', {'href': re.compile(r'^https?://')})
            for link in website_links:
                href = link.get('href', '')
                # Exclude Google domains
                if 'google.com' not in href and 'gstatic.com' not in href:
                    aria_label = link.get('aria-label', '').lower()
                    if 'website' in aria_label or 'trang web' in aria_label:
                        return href
        except Exception as e:
            print(f" Website error: {e}")
        
        return None

    def _scrape_rating(self, soup: BeautifulSoup) -> Optional[float]:
        """Scrape overall rating"""
        try:
            rating_pattern = r'(\d+\.?\d*)\s* stars?'
            text = soup.get_text()
            match = re.search(rating_pattern, text, re.I)
            if match:
                return float(match.group(1))
        except Exception as e:
            print(f" Rating error: {e}")
        
        return None

    def _scrape_price_level(self, soup) -> Optional[str]:
        """Scrape specific price information from Google Maps"""
        try:
            text = soup.get_text()
            
            # Pattern 1: Tìm giá Việt Nam (VD: "50.000đ - 200.000đ", "100.000 VNĐ")
            vn_price_patterns = [
                r'(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))\s*[-–—]\s*(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))',  # Range: 50.000đ - 200.000đ
                r'(\d{1,3}(?:\.\d{3})*)\s*[-–—]\s*(\d{1,3}(?:\.\d{3})*)\s*(đ|VNĐ|VND)',  # Range: 50.000 - 200.000 đ
                r'Giá.*?(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))\s*[-–—]\s*(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))',  # Giá: 50.000đ - 200.000đ
                r'Price.*?(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))\s*[-–—]\s*(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))',  # Price: 50.000đ - 200.000đ
            ]
            
            for pattern in vn_price_patterns:
                match = re.search(pattern, text, re.I)
                if match:
                    return match.group(0).strip()
            
            # Pattern 2: Tìm giá USD/quốc tế (VD: "$10 - $30", "$15")
            usd_price_patterns = [
                r'\$\d{1,5}(?:\.\d{2})?\s*[-–—]\s*\$\d{1,5}(?:\.\d{2})?',  # $10 - $30
                r'Price.*?\$\d{1,5}(?:\.\d{2})?\s*[-–—]\s*\$\d{1,5}(?:\.\d{2})?',  # Price: $10 - $30
            ]
            
            for pattern in usd_price_patterns:
                match = re.search(pattern, text, re.I)
                if match:
                    return match.group(0).replace('Price:', '').strip()
            
            # Pattern 3: Tìm giá đơn (VD: "Từ 100.000đ", "From $20")
            single_price_patterns = [
                r'(?:Từ|From)\s+(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))',  # Từ 100.000đ
                r'(?:Từ|From)\s+\$\d{1,5}(?:\.\d{2})?',  # From $20
                r'(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND))\s+(?:trở lên|onwards)',  # 100.000đ trở lên
            ]
            
            for pattern in single_price_patterns:
                match = re.search(pattern, text, re.I)
                if match:
                    return match.group(0).strip()
            
            # Pattern 4: Tìm trong About section hoặc Overview
            # Selenium direct element finding
            try:
                price_elements = self.driver.find_elements(By.XPATH, 
                    '//*[contains(text(), "Price") or contains(text(), "Giá") or contains(text(), "Cost") or contains(text(), "Chi phí")]')
                
                for elem in price_elements:
                    parent_text = elem.find_element(By.XPATH, './..').text
                    # Check if contains actual price
                    if re.search(r'(\d{1,3}(?:\.\d{3})*(?:đ|VNĐ|VND)|\$\d+)', parent_text):
                        # Extract price from parent
                        for vn_pattern in vn_price_patterns[:2]:
                            match = re.search(vn_pattern, parent_text, re.I)
                            if match:
                                return match.group(0).strip()
                        for usd_pattern in usd_price_patterns:
                            match = re.search(usd_pattern, parent_text, re.I)
                            if match:
                                return match.group(0).replace('Price:', '').strip()
            except:
                pass
                    
        except Exception as e:
            print(f" Price error: {e}")
        
        return None

    def _scrape_description(self) -> Optional[str]:
        """Scrape description from About tab"""
        try:
            # Try to find and click About tab - với nhiều cách khác nhau
            about_button = None
            try:
                # Method 1: Find by text content
                about_button = self.driver.find_element(By.XPATH, '//button[contains(text(), "About") or contains(text(), "Giới thiệu")]')
            except:
                try:
                    # Method 2: Find by aria-label
                    about_button = self.driver.find_element(By.XPATH, '//button[contains(@aria-label, "About") or contains(@aria-label, "Giới thiệu")]')
                except:
                    pass
            
            if about_button:
                about_button.click()
                time.sleep(1)
                
                # Get description
                desc_elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="description"]')
                if desc_elements:
                    desc = desc_elements[0].text.strip()
                    # Back
                    self.driver.back()
                    time.sleep(1)
                    return desc
                
                # Back if no description found
                self.driver.back()
                time.sleep(1)
            
        except Exception as e:
            print(f" Description error: {e}")
        
        return None

    def _scrape_reviews(self, num_reviews: int) -> List[Dict]:
        """Scrape reviews"""
        reviews = []
        try:
            # Thử nhiều cách tìm Reviews button
            reviews_button = None
            
            # Method 1: aria-label contains "reviews"
            try:
                reviews_button = self.driver.find_element(By.XPATH, '//button[contains(@aria-label, "reviews")]')
            except:
                pass
            
            # Method 2: Tab với text "Reviews"
            if not reviews_button:
                try:
                    reviews_button = self.driver.find_element(By.XPATH, '//button[contains(., "Reviews")]')
                except:
                    pass
            
            # Method 3: Tab với text "Đánh giá"
            if not reviews_button:
                try:
                    reviews_button = self.driver.find_element(By.XPATH, '//button[contains(., "Đánh giá")]')
                except:
                    pass
            
            # Method 4: Tab thứ 2 (Overview, Reviews, About)
            if not reviews_button:
                try:
                    tabs = self.driver.find_elements(By.CSS_SELECTOR, 'button[role="tab"]')
                    if len(tabs) >= 2:
                        reviews_button = tabs[1]  # Reviews tab thường là tab thứ 2
                except:
                    pass
            
            if not reviews_button:
                print(" Reviews tab not found, skipping reviews")
                return reviews
            
            reviews_button.click()
            time.sleep(2)  # Tăng wait time cho reviews load
            
            # Scroll để load reviews
            try:
                scrollable = self.driver.find_element(By.CSS_SELECTOR, 'div[role="main"]')
                for _ in range(2):  # Giảm scroll
                    self.driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable)
                    time.sleep(0.5)
            except:
                print(" Could not scroll reviews")
            
            # Parse reviews
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Tìm review elements - thử nhiều selector
            review_elements = []
            
            # Method 1: data-review-id
            review_elements = soup.find_all('div', {'data-review-id': True})[:num_reviews]
            
            # Method 2: class chứa "review"
            if not review_elements:
                review_elements = soup.find_all('div', class_=re.compile(r'review', re.I))[:num_reviews]
            
            for elem in review_elements:
                try:
                    author = elem.find('div', class_=re.compile(r'author')).get_text(strip=True) if elem.find('div', class_=re.compile(r'author')) else "Anonymous"
                    
                    rating_elem = elem.find('span', {'role': 'img', 'aria-label': re.compile(r' star')})
                    rating = None
                    if rating_elem:
                        rating_match = re.search(r'(\d+)', rating_elem.get('aria-label', ''))
                        if rating_match:
                            rating = int(rating_match.group(1))
                    
                    text_elem = elem.find('span', class_=re.compile(r'review-text'))
                    text = text_elem.get_text(strip=True) if text_elem else ""
                    
                    time_elem = elem.find('span', class_=re.compile(r'review-date|review-time'))
                    time_str = time_elem.get_text(strip=True) if time_elem else ""
                    time_formatted = convert_relative_time_to_date(time_str)
                    
                    reviews.append({
                        "author": author,
                        "rating": rating,
                        "text": text,
                        "time": time_formatted
                    })
                except Exception as e:
                    print(f" Parse review error: {e}")
                    continue
            
            # Back
            try:
                self.driver.back()
                time.sleep(1)
            except:
                pass
            
        except Exception as e:
            print(f" Reviews scrape error: {e}")
        
        return reviews

    def cleanup(self):
        """Cleanup - đóng browser và giải phóng memory"""
        if self.driver:
            try:
                self.driver.quit()
                print(" Chrome cleaned up")
            except Exception as e:
                print(f" Cleanup error: {e}")
            finally:
                self.driver = None
                self._is_initialized = False

    def __del__(self):
        """Destructor"""
        self.cleanup()


# Singleton instance
_scraper_instance = None

def get_scraper(headless: bool = True) -> GoogleMapsScraper:
    """Get singleton scraper"""
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = GoogleMapsScraper(headless=headless)
    return _scraper_instance

def cleanup_scraper():
    """Cleanup singleton - gọi sau mỗi request để giải phóng memory"""
    global _scraper_instance
    if _scraper_instance:
        _scraper_instance.cleanup()
        _scraper_instance = None
        print(" Scraper instance cleared")
