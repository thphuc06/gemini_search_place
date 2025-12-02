# -*- coding: utf-8 -*-
import os
import streamlit as st
from dotenv import load_dotenv
from travel_advisor_scrape import TravelAdvisorScrape, PlaceRecommendation
from itinerary_planner import SimpleItineraryPlanner
from typing import List
from image_carousel_component import display_auto_carousel, display_simple_carousel

# Load environment variables
load_dotenv()

# Page config
st.set_page_config(
    page_title="Travel Advisor - Saigon",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS để làm đẹp giao diện
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #FF6B6B;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #4ECDC4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .place-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 20px;
        border-left: 5px solid #FF6B6B;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .place-name {
        font-size: 1.8rem;
        font-weight: bold;
        color: #2C3E50;
        margin-bottom: 10px;
    }
    .rating-badge {
        background-color: #FFD93D;
        color: #2C3E50;
        padding: 5px 15px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 10px;
    }
    .info-label {
        font-weight: bold;
        color: #34495E;
        margin-right: 5px;
    }
    .review-card {
        background-color: #ffffff;
        border-left: 3px solid #4ECDC4;
        padding: 15px;
        margin: 10px 0;
        border-radius: 5px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .review-author {
        font-weight: bold;
        color: #2C3E50;
    }
    .review-stars {
        color: #FFD93D;
    }
    .category-badge {
        background-color: #4ECDC4;
        color: white;
        padding: 3px 10px;
        border-radius: 15px;
        font-size: 0.9rem;
        margin-right: 5px;
    }
    .stButton>button {
        background-color: #FF6B6B;
        color: white;
        font-size: 1.2rem;
        font-weight: bold;
        border-radius: 10px;
        padding: 10px 30px;
        border: none;
        width: 100%;
    }
    .stButton>button:hover {
        background-color: #E85555;
    }

    /* Image Carousel Styles */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
        justify-content: center;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px;
        white-space: pre-wrap;
        background-color: #f0f2f6;
        border-radius: 5px 5px 0 0;
        font-size: 0.85rem;
        padding: 8px 12px;
        color: #555;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FF6B6B !important;
        color: white !important;
    }
    .image-counter {
        text-align: center;
        color: #7F8C8D;
        font-size: 0.9rem;
        margin-bottom: 5px;
    }
</style>
""", unsafe_allow_html=True)


def display_place_card(place: PlaceRecommendation, index: int):
    """Hiển thị 1 card địa điểm với đầy đủ thông tin"""

    with st.container():
        st.markdown(f'<div class="place-card">', unsafe_allow_html=True)

        # Tên địa điểm
        st.markdown(f'<div class="place-name">📍 {index}. {place.name}</div>', unsafe_allow_html=True)

        # Rating và category
        col1, col2 = st.columns([1, 3])
        with col1:
            if place.rating:
                stars = "⭐" * int(round(place.rating))
                st.markdown(
                    f'<div class="rating-badge">{stars} {place.rating}/5.0</div>',
                    unsafe_allow_html=True
                )
                if place.total_reviews:
                    st.caption(f"({place.total_reviews:,} đánh giá)")

        with col2:
            st.markdown(
                f'<span class="category-badge">{place.category}</span>',
                unsafe_allow_html=True
            )

        st.markdown("---")

        # Layout: Hình ảnh bên trái, thông tin bên phải
        col_img, col_info = st.columns([1, 2])

        with col_img:
            # IMAGE CAROUSEL: Hiển thị nhiều ảnh
            # Lấy carousel style từ session state (được set trong sidebar)
            carousel_style = st.session_state.get('carousel_style', 'Tabs (Click)')  # Default to simpler option

            # Check if we have any images
            has_images = (place.image_urls and len(place.image_urls) > 0) or place.image_url

            if not has_images:
                # No images at all
                st.info("📷 Không có hình ảnh")
            elif place.image_urls and len(place.image_urls) > 0:
                # Has multiple images - use carousel
                try:
                    if carousel_style == 'Auto-Slide':
                        # Auto-slide carousel với HTML/CSS/JS
                        carousel_id = f"place_{index}"
                        display_auto_carousel(
                            images=place.image_urls,
                            place_name=place.name,
                            carousel_id=carousel_id,
                            autoplay=True
                        )
                    else:
                        # Simple tabs carousel
                        display_simple_carousel(
                            images=place.image_urls,
                            place_name=place.name,
                            index=index
                        )
                except Exception as e:
                    # Fallback if carousel fails
                    st.warning(f"⚠️ Lỗi hiển thị carousel: {str(e)[:50]}")
                    if place.image_url:
                        st.image(place.image_url, use_container_width=True, caption=place.name)
            elif place.image_url:
                # Fallback: Chỉ có image_url (không có image_urls)
                st.image(place.image_url, use_container_width=True, caption=place.name)
            else:
                st.info("📷 Không có hình ảnh")

        with col_info:
            # Mô tả
            st.markdown(f"**📝 Mô tả:** {place.description}")

            # Địa chỉ
            if place.address:
                st.markdown(f"**📍 Địa chỉ:** {place.address}")

            # Đặc sản
            if place.specialty:
                st.markdown(f"**🍽️ Đặc sản:** {place.specialty}")

            # Giá
            if place.price_range:
                st.markdown(f"**💰 Giá:** {place.price_range}")

            # Giờ mở cửa
            if place.opening_hours:
                st.markdown(f"**🕒 Giờ mở cửa:** {place.opening_hours[:80]}...")

            # Liên hệ
            contact_info = []
            if place.phone:
                contact_info.append(f"📞 {place.phone}")
            if place.website:
                contact_info.append(f"[🌐 Website]({place.website})")
            if place.google_maps_url:
                contact_info.append(f"[🗺️ Google Maps]({place.google_maps_url})")

            if contact_info:
                st.markdown(" | ".join(contact_info))

        # Reviews Section
        if place.reviews and len(place.reviews) > 0:
            st.markdown("---")
            st.markdown(f"### 💬 Reviews ({len(place.reviews)} bình luận)")

            for idx, review in enumerate(place.reviews[:5], 1):  # Hiển thị tối đa 5 reviews
                review_stars = "⭐" * int(review.rating) if review.rating else ""
                review_time = f" - {review.time}" if review.time else ""

                st.markdown(f"""
                <div class="review-card">
                    <span class="review-author">{review.author}</span>
                    <span class="review-stars">{review_stars}</span> {review.rating}/5.0{review_time}
                    <p style="margin-top: 10px; color: #555;">"{review.text}"</p>
                </div>
                """, unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)


def main():
    # Header
    st.markdown('<div class="main-header">🗺️ Travel Advisor Saigon</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Khám phá những địa điểm tuyệt vời tại Sài Gòn với AI</div>', unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/2917/2917995.png", width=150)
        st.markdown("### ⚙️ Cài đặt")

        # MODE SELECTION
        st.markdown("### 🎯 Chế độ")
        mode = st.radio(
            "Chọn chế độ:",
            ["🔍 Tìm địa điểm", "📅 Lập lịch trình"],
            index=0,
            help="Tìm địa điểm: Gợi ý các địa điểm riêng lẻ\nLập lịch trình: Tạo lịch trình du lịch nhiều ngày"
        )

        st.markdown("---")

        # Location selection
        location = st.selectbox(
            "📍 Chọn khu vực:",
            ["Ho Chi Minh City, Vietnam", "Hanoi, Vietnam", "Da Nang, Vietnam", "Da Lat, Vietnam"],
            index=0
        )

        # Conditional settings based on mode
        if mode == "📅 Lập lịch trình":
            # Settings for itinerary mode
            st.markdown("---")
            st.markdown("### 📅 Cài đặt lịch trình")

            num_days = st.slider(
                "Số ngày du lịch:",
                min_value=1,
                max_value=7,
                value=2,
                step=1,
                help="Số ngày bạn muốn lập lịch trình"
            )

            preferences = st.text_area(
                "💡 Sở thích của bạn:",
                placeholder="VD: Thích ngắm cảnh thiên nhiên, thác nước, núi non...",
                help="Mô tả sở thích để AI gợi ý phù hợp hơn"
            )

            # Skip other settings for itinerary mode
            user_location = None
            search_radius = None
            num_places = None
            num_reviews = 3
            headless_mode = True

        else:
            # Settings for place search mode (original)
            # User specific location (for "near me" queries)
            st.markdown("---")
            st.markdown("### 📍 Vị trí của bạn")
            st.caption("⚠️ **BẮT BUỘC** khi search 'gần tôi', 'quanh đây'")
            user_location = st.text_input(
                "Địa chỉ cụ thể:",
                placeholder="VD: Quận 1, Bến Thành Market, Nhà Thờ Đức Bà",
                help="Nhập địa chỉ hoặc tên địa điểm nổi tiếng tại HCM. Bắt buộc cho tìm kiếm theo vị trí."
            )

            num_days = None
            preferences = None

        # Only show these settings for place search mode
        if mode == "🔍 Tìm địa điểm":
            # Radius setting
            st.markdown("---")
            st.markdown("### 📏 Bán kính tìm kiếm")
            search_radius = st.slider(
                "Khoảng cách tối đa (km):",
                min_value=0.5,
                max_value=10.0,
                value=2.0,
                step=0.5,
                help="Chỉ áp dụng cho tìm kiếm 'gần tôi'. Mặc định: 2km"
            )
            st.caption(f"💡 Mẹo: Bạn cũng có thể ghi trong câu query: '...trong bán kính {search_radius}km'")

            st.markdown("---")

            # Number of places
            st.markdown("### 🔢 Số lượng kết quả")
            num_places = st.slider(
                "Số địa điểm hiển thị:",
                min_value=3,
                max_value=10,
                value=5,
                step=1,
                help="Càng nhiều địa điểm thì càng lâu (mỗi địa điểm ~5-7s)"
            )
            estimated_time = num_places * 6  # 6s per place
            st.caption(f"⏱️ Thời gian ước tính: ~{estimated_time}s ({estimated_time//60}p{estimated_time%60}s)")

            st.markdown("---")

            # Number of reviews
            num_reviews = st.slider(
                "💬 Số lượng reviews hiển thị:",
                min_value=0,
                max_value=10,
                value=3,
                step=1,
                help="Reviews không ảnh hưởng nhiều đến tốc độ"
            )

            # Headless mode
            headless_mode = st.checkbox("🖥️ Chạy ẩn browser (headless)", value=True)

            st.markdown("---")

            # Carousel style selection
            st.markdown("### 🎨 Hiển thị hình ảnh")
            carousel_style = st.radio(
                "Kiểu carousel:",
                ["Auto-Slide", "Tabs (Click)"],
                index=0,
                help="Auto-Slide: Ảnh tự động chuyển sau 3s | Tabs: Click để xem"
            )
            # Lưu vào session state
            st.session_state['carousel_style'] = carousel_style
        else:
            # Set defaults for itinerary mode
            search_radius = None
            carousel_style = "Tabs (Click)"
            st.session_state['carousel_style'] = carousel_style

        st.markdown("---")
        st.markdown("### 📖 Hướng dẫn")
        st.info("""
        1️⃣ Nhập mô tả điều bạn muốn tìm

        2️⃣ Nếu search "gần tôi", điền địa chỉ ở trên

        3️⃣ Nhấn nút "Tìm kiếm"

        4️⃣ Chờ AI tìm kiếm và hiển thị kết quả

        **Ví dụ:**
        - Tôi muốn ăn phở ngon
        - Quán cafe view đẹp gần tôi
        - Địa điểm vui chơi quanh đây
        """)

    # Main content
    st.markdown("---")

    # Search form - Different based on mode
    with st.form(key="search_form"):
        if mode == "📅 Lập lịch trình":
            query = st.text_input(
                "📝 Mô tả chuyến đi:",
                placeholder="VD: Du lịch Đà Lạt, muốn ngắm cảnh thiên nhiên",
                help="Mô tả chuyến đi của bạn"
            )
            submit_button = st.form_submit_button("📅 Tạo lịch trình!")
        else:
            query = st.text_input(
                "🔍 Bạn muốn tìm gì?",
                placeholder="Ví dụ: Tôi muốn ăn bún bò Huế ngon ở Sài Gòn",
                help="Nhập mô tả địa điểm bạn muốn khám phá"
            )
            submit_button = st.form_submit_button("🚀 Tìm kiếm ngay!")

    # Process search
    if submit_button:
        if mode == "📅 Lập lịch trình" and not query:
            query = f"Du lịch {location.split(',')[0]}"  # Default query
        elif not query:
            st.warning("⚠️ Vui lòng nhập thông tin bạn muốn tìm kiếm!")
        else:
            pass  # Continue processing

        if query:
            # Check API key
            GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
            if not GEMINI_API_KEY:
                st.error("❌ Không tìm thấy GEMINI_API_KEY trong file .env")
                st.stop()

            # Different processing based on mode
            if mode == "📅 Lập lịch trình":
                # ITINERARY MODE
                from itinerary_planner import SimpleItineraryPlanner

                planner = SimpleItineraryPlanner(GEMINI_API_KEY)

                try:
                    with st.spinner(f"📅 Đang tạo lịch trình {num_days} ngày..."):
                        itinerary = planner.create_itinerary(
                            location=location.split(',')[0],  # "Da Lat" from "Da Lat, Vietnam"
                            days=num_days,
                            preferences=preferences
                        )

                        # Store in session state
                        st.session_state['itinerary'] = itinerary
                        st.session_state['mode'] = 'itinerary'

                    st.success(f"✅ Đã tạo lịch trình {num_days} ngày với {sum(len(d.activities) for d in itinerary)} hoạt động!")

                except Exception as e:
                    st.error(f"❌ Có lỗi khi tạo lịch trình: {str(e)}")
                    with st.expander("🔍 Chi tiết lỗi"):
                        import traceback
                        st.code(traceback.format_exc())
                    st.stop()

            else:
                # PLACE SEARCH MODE (original)
                advisor = TravelAdvisorScrape(
                    gemini_api_key=GEMINI_API_KEY,
                    headless=headless_mode
                )

                try:
                    with st.spinner(f"🤖 AI đang tìm kiếm '{query}'..."):
                        recommendations = advisor.get_travel_suggestions(
                            user_input=query,
                            location=location,
                            user_location=user_location if user_location else None,
                            radius_km=search_radius,
                            num_places=num_places
                        )

                        # Store in session state
                        st.session_state['recommendations'] = recommendations
                        st.session_state['query'] = query
                        st.session_state['mode'] = 'search'

                        # Cleanup
                        advisor.cleanup()

                    st.success(f"✅ Tìm thấy {len(recommendations)} địa điểm phù hợp!")

                except ValueError as e:
                    st.error(str(e))
                    st.stop()

                except Exception as e:
                    st.error(f"❌ Có lỗi xảy ra: {str(e)}")
                    with st.expander("🔍 Chi tiết lỗi (cho developer)"):
                        import traceback
                        st.code(traceback.format_exc())
                    st.stop()

    # Display results based on mode
    if st.session_state.get('mode') == 'itinerary' and 'itinerary' in st.session_state:
        # DISPLAY ITINERARY
        itinerary = st.session_state['itinerary']

        st.markdown("---")
        st.markdown(f"## 📅 Lịch trình {len(itinerary)} ngày")
        st.markdown("---")

        for day in itinerary:
            st.markdown(f"### 📅 NGÀY {day.day_number}")

            for activity in day.activities:
                # Icon based on type
                if activity.type == "sightseeing":
                    icon = "🏞️"
                    color = "#4ECDC4"
                elif activity.type == "restaurant":
                    icon = "🍽️"
                    color = "#FF6B6B"
                else:
                    icon = "⏸️"
                    color = "#95A5A6"

                # Activity card
                st.markdown(f"""
                <div style="background-color: #f8f9fa; border-left: 5px solid {color}; padding: 15px; margin: 10px 0; border-radius: 5px;">
                    <div style="font-size: 1.2rem; font-weight: bold; color: #2C3E50;">
                        {activity.time} | {icon} {activity.place_name}
                    </div>
                    <div style="margin-top: 8px; color: #555;">
                        📝 {activity.description}
                    </div>
                    <div style="margin-top: 5px; color: #7F8C8D; font-size: 0.9rem;">
                        💡 {activity.reason}
                    </div>
                    <div style="margin-top: 5px; color: #95A5A6; font-size: 0.85rem;">
                        ⏱️ {activity.duration}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

        # Footer
        st.markdown("""
        <div style="text-align: center; color: #7F8C8D; padding: 20px;">
            Made with ❤️ using Streamlit & Gemini AI
        </div>
        """, unsafe_allow_html=True)

    elif st.session_state.get('mode') == 'search' and 'recommendations' in st.session_state:
        # DISPLAY PLACE SEARCH RESULTS (original)
        st.markdown("---")
        st.markdown(f"## 🎯 Kết quả cho: *'{st.session_state['query']}'*")
        st.markdown(f"Tìm thấy **{len(st.session_state['recommendations'])} địa điểm** phù hợp")
        st.markdown("---")

        # Display each place
        for idx, place in enumerate(st.session_state['recommendations'], 1):
            display_place_card(place, idx)

        # Footer
        st.markdown("---")
        st.markdown("""
        <div style="text-align: center; color: #7F8C8D; padding: 20px;">
            Made with ❤️ using Streamlit & Gemini AI | Powered by Google Maps
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
