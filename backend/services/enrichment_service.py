"""Place enrichment service using Google Maps scraping."""
from typing import Dict
from services.google_maps_scraper_optimized import get_scraper, cleanup_scraper


async def get_place_enrichment(place_name: str, address: str = "", num_images: int = 3, num_reviews: int = 5) -> Dict:
    """Lấy images, phone, website, description, reviews từ Google Maps scraping.
    
    Args:
        place_name: Tên địa điểm
        address: Địa chỉ (để search chính xác hơn)
        num_images: Số ảnh cần lấy (mặc định 3)
        num_reviews: Số reviews cần lấy (mặc định 5)
    
    Returns:
        Dict với images, phone, website, description, reviews
    """
    try:
        # Lấy scraper singleton
        scraper = get_scraper(headless=True)
        
        # Scrape Google Maps
        result = scraper.scrape_place_info(
            place_name=place_name,
            address=address,
            num_images=num_images,
            num_reviews=num_reviews
        )
        
        return result
        
    except Exception as e:
        print(f"    Error in Google Maps scraping: {e}")
        return {
            "images": [],
            "phone": None,
            "website": None,
            "description": None,
            "reviews": [],
            "rating": None,
            "price": None  # Đổi từ price_level thành price
        }
