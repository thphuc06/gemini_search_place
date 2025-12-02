# -*- coding: utf-8 -*-
"""
Image Carousel Component with Auto-Slide
Sử dụng Streamlit components để tạo carousel tự động trượt
"""
import streamlit as st
import streamlit.components.v1 as components


def display_auto_carousel(images: list, place_name: str, carousel_id: str, autoplay: bool = True):
    """
    Hiển thị image carousel với auto-slide sử dụng HTML/CSS/JS

    Args:
        images: List of image URLs
        place_name: Tên địa điểm
        carousel_id: Unique ID cho carousel
        autoplay: Tự động chuyển ảnh (default: True)
    """
    if not images or len(images) == 0:
        st.info("📷 Không có hình ảnh")
        return

    # Lấy tối đa 4 ảnh
    images = images[:4]
    num_images = len(images)

    if num_images == 1:
        # Chỉ 1 ảnh → Hiển thị trực tiếp
        st.image(images[0], use_container_width=True, caption=place_name)
        return

    # HTML/CSS/JS cho carousel
    carousel_html = f"""
    <style>
        .carousel-container-{carousel_id} {{
            position: relative;
            width: 100%;
            max-width: 600px;
            margin: 0 auto;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}

        .carousel-slides-{carousel_id} {{
            position: relative;
            width: 100%;
            aspect-ratio: 4/3;
            overflow: hidden;
        }}

        .carousel-slide-{carousel_id} {{
            display: none;
            width: 100%;
            height: 100%;
        }}

        .carousel-slide-{carousel_id}.active {{
            display: block;
            animation: fadeIn 0.5s;
        }}

        .carousel-slide-{carousel_id} img {{
            width: 100%;
            height: 100%;
            object-fit: cover;
        }}

        @keyframes fadeIn {{
            from {{ opacity: 0; }}
            to {{ opacity: 1; }}
        }}

        .carousel-controls-{carousel_id} {{
            position: absolute;
            top: 50%;
            width: 100%;
            display: flex;
            justify-content: space-between;
            transform: translateY(-50%);
            padding: 0 10px;
            z-index: 10;
        }}

        .carousel-btn-{carousel_id} {{
            background-color: rgba(255, 107, 107, 0.8);
            color: white;
            border: none;
            padding: 10px 15px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 18px;
            transition: all 0.3s;
        }}

        .carousel-btn-{carousel_id}:hover {{
            background-color: rgba(255, 107, 107, 1);
            transform: scale(1.1);
        }}

        .carousel-indicators-{carousel_id} {{
            text-align: center;
            padding: 10px 0;
            background-color: rgba(0,0,0,0.05);
        }}

        .carousel-dot-{carousel_id} {{
            display: inline-block;
            width: 10px;
            height: 10px;
            margin: 0 5px;
            background-color: #ccc;
            border-radius: 50%;
            cursor: pointer;
            transition: all 0.3s;
        }}

        .carousel-dot-{carousel_id}.active {{
            background-color: #FF6B6B;
            transform: scale(1.3);
        }}

        .carousel-counter-{carousel_id} {{
            position: absolute;
            top: 10px;
            right: 10px;
            background-color: rgba(0,0,0,0.6);
            color: white;
            padding: 5px 10px;
            border-radius: 15px;
            font-size: 0.85rem;
            z-index: 10;
        }}
    </style>

    <div class="carousel-container-{carousel_id}">
        <div class="carousel-counter-{carousel_id}">
            <span id="current-{carousel_id}">1</span> / {num_images}
        </div>

        <div class="carousel-slides-{carousel_id}">
            {"".join([f'''
            <div class="carousel-slide-{carousel_id} {'active' if i == 0 else ''}">
                <img src="{img}" alt="{place_name} - Ảnh {i+1}">
            </div>
            ''' for i, img in enumerate(images)])}
        </div>

        <div class="carousel-controls-{carousel_id}">
            <button class="carousel-btn-{carousel_id}" onclick="changeSlide_{carousel_id}(-1)">❮</button>
            <button class="carousel-btn-{carousel_id}" onclick="changeSlide_{carousel_id}(1)">❯</button>
        </div>

        <div class="carousel-indicators-{carousel_id}">
            {"".join([f'<span class="carousel-dot-{carousel_id} {"active" if i == 0 else ""}" onclick="goToSlide_{carousel_id}({i})"></span>' for i in range(num_images)])}
        </div>
    </div>

    <script>
        let currentSlide_{carousel_id} = 0;
        const slides_{carousel_id} = document.querySelectorAll('.carousel-slide-{carousel_id}');
        const dots_{carousel_id} = document.querySelectorAll('.carousel-dot-{carousel_id}');
        const counter_{carousel_id} = document.getElementById('current-{carousel_id}');
        let autoplayInterval_{carousel_id} = null;

        function showSlide_{carousel_id}(n) {{
            // Hide all slides
            slides_{carousel_id}.forEach(slide => slide.classList.remove('active'));
            dots_{carousel_id}.forEach(dot => dot.classList.remove('active'));

            // Wrap around
            if (n >= slides_{carousel_id}.length) {{ currentSlide_{carousel_id} = 0; }}
            if (n < 0) {{ currentSlide_{carousel_id} = slides_{carousel_id}.length - 1; }}
            else {{ currentSlide_{carousel_id} = n; }}

            // Show current slide
            slides_{carousel_id}[currentSlide_{carousel_id}].classList.add('active');
            dots_{carousel_id}[currentSlide_{carousel_id}].classList.add('active');
            counter_{carousel_id}.textContent = currentSlide_{carousel_id} + 1;
        }}

        function changeSlide_{carousel_id}(direction) {{
            showSlide_{carousel_id}(currentSlide_{carousel_id} + direction);

            // Reset autoplay on manual navigation
            if (autoplayInterval_{carousel_id}) {{
                clearInterval(autoplayInterval_{carousel_id});
                startAutoplay_{carousel_id}();
            }}
        }}

        function goToSlide_{carousel_id}(n) {{
            showSlide_{carousel_id}(n);

            // Reset autoplay on manual navigation
            if (autoplayInterval_{carousel_id}) {{
                clearInterval(autoplayInterval_{carousel_id});
                startAutoplay_{carousel_id}();
            }}
        }}

        function startAutoplay_{carousel_id}() {{
            {"" if not autoplay else f'''
            autoplayInterval_{carousel_id} = setInterval(() => {{
                showSlide_{carousel_id}(currentSlide_{carousel_id} + 1);
            }}, 3000); // Change every 3 seconds
            '''}
        }}

        // Start autoplay on load
        {"startAutoplay_" + carousel_id + "();" if autoplay else ""}
    </script>

    <p style="text-align: center; color: #7F8C8D; font-size: 0.85rem; margin-top: 5px;">
        {"⏸️ Click ❮/❯ để điều khiển | Tự động chuyển sau 3s" if autoplay else "Click ❮/❯ hoặc dấu chấm để xem ảnh"}
    </p>
    """

    components.html(carousel_html, height=450)


def display_simple_carousel(images: list, place_name: str, index: int):
    """
    Hiển thị carousel đơn giản với tabs (không cần JS)

    Args:
        images: List of image URLs
        place_name: Tên địa điểm
        index: Index của place card
    """
    if not images or len(images) == 0:
        st.info("📷 Không có hình ảnh")
        return

    # Lấy tối đa 4 ảnh
    images_to_show = images[:4]
    num_images = len(images_to_show)

    if num_images == 1:
        # Chỉ 1 ảnh → Hiển thị trực tiếp
        st.image(images_to_show[0], use_container_width=True, caption=place_name)
    else:
        # Nhiều ảnh → Hiển thị carousel với tabs
        st.markdown(f"<p style='text-align: center; color: #7F8C8D; font-size: 0.9rem;'>📷 {num_images} ảnh</p>", unsafe_allow_html=True)

        # Sử dụng tabs để tạo carousel effect
        tab_labels = [f"Ảnh {i+1}" for i in range(num_images)]
        tabs = st.tabs(tab_labels)

        for i, tab in enumerate(tabs):
            with tab:
                st.image(images_to_show[i], use_container_width=True, caption=f"{place_name} - Ảnh {i+1}")

        st.caption("💡 Click vào tab để xem ảnh khác")
