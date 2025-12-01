# -*- coding: utf-8 -*-
import os
import streamlit as st
from dotenv import load_dotenv
from travel_advisor_scrape import TravelAdvisorScrape, PlaceRecommendation
from typing import List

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
            # Hiển thị hình ảnh tốt nhất (hình đầu tiên)
            if place.image_url:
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

        # Location selection
        location = st.selectbox(
            "📍 Chọn khu vực:",
            ["Ho Chi Minh City, Vietnam", "Hanoi, Vietnam", "Da Nang, Vietnam"],
            index=0
        )

        # Number of reviews
        num_reviews = st.slider(
            "💬 Số lượng reviews hiển thị:",
            min_value=0,
            max_value=10,
            value=5,
            step=1
        )

        # Headless mode
        headless_mode = st.checkbox("🖥️ Chạy ẩn browser (headless)", value=True)

        st.markdown("---")
        st.markdown("### 📖 Hướng dẫn")
        st.info("""
        1️⃣ Nhập mô tả điều bạn muốn tìm

        2️⃣ Nhấn nút "Tìm kiếm"

        3️⃣ Chờ AI tìm kiếm và hiển thị kết quả

        **Ví dụ:**
        - Tôi muốn ăn phở ngon
        - Quán cafe view đẹp
        - Nơi hóng gió lãng mạn
        """)

    # Main content
    st.markdown("---")

    # Search form
    with st.form(key="search_form"):
        query = st.text_input(
            "🔍 Bạn muốn tìm gì?",
            placeholder="Ví dụ: Tôi muốn ăn bún bò Huế ngon ở Sài Gòn",
            help="Nhập mô tả địa điểm bạn muốn khám phá"
        )

        submit_button = st.form_submit_button("🚀 Tìm kiếm ngay!")

    # Process search
    if submit_button:
        if not query:
            st.warning("⚠️ Vui lòng nhập thông tin bạn muốn tìm kiếm!")
        else:
            # Check API key
            GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
            if not GEMINI_API_KEY:
                st.error("❌ Không tìm thấy GEMINI_API_KEY trong file .env")
                st.stop()

            # Show loading
            with st.spinner(f"🤖 AI đang tìm kiếm '{query}'..."):
                try:
                    # Initialize advisor
                    advisor = TravelAdvisorScrape(
                        gemini_api_key=GEMINI_API_KEY,
                        headless=headless_mode
                    )

                    # Get recommendations
                    recommendations = advisor.get_travel_suggestions(
                        user_input=query,
                        location=location
                    )

                    # Store in session state
                    st.session_state['recommendations'] = recommendations
                    st.session_state['query'] = query

                    # Cleanup
                    advisor.cleanup()

                    st.success(f"✅ Tìm thấy {len(recommendations)} địa điểm phù hợp!")

                except Exception as e:
                    st.error(f"❌ Có lỗi xảy ra: {str(e)}")
                    st.stop()

    # Display results
    if 'recommendations' in st.session_state and st.session_state['recommendations']:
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
