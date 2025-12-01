"""Weather service using OpenWeather API."""
import aiohttp
from typing import Optional, Dict
from config import OPENWEATHER_API_KEY


async def get_weather_advice(lat: float, lon: float, place_name: str = "") -> Optional[Dict]:
    """Lấy thông tin thời tiết và lời khuyên cho địa điểm.
    
    Args:
        lat: Vĩ độ
        lon: Kinh độ
        place_name: Tên địa điểm (optional, để log)
    
    Returns:
        Dict với weather info và advice, hoặc None nếu không lấy được
        {
            "temp": 28.5,  # Nhiệt độ (°C)
            "feels_like": 32.1,  # Cảm giác như (°C)
            "humidity": 75,  # Độ ẩm (%)
            "weather": "Clouds",  # Tình trạng: Clear, Clouds, Rain, etc.
            "description": "scattered clouds",  # Mô tả chi tiết
            "advice": "Thời tiết đẹp, phù hợp đi chơi! 🌤️ Nhiệt độ 28°C..."
        }
    """
    if not OPENWEATHER_API_KEY:
        print("    ⚠️ OpenWeather API key not configured")
        return None
    
    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": OPENWEATHER_API_KEY,
            "units": "metric",  # Celsius
            "lang": "vi"  # Vietnamese
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    print(f"    ⚠️ OpenWeather API error: {response.status}")
                    return None
                
                data = await response.json()
                
                # Extract thông tin chính
                temp = round(data["main"]["temp"], 1)
                feels_like = round(data["main"]["feels_like"], 1)
                humidity = data["main"]["humidity"]
                weather_main = data["weather"][0]["main"]
                weather_desc = data["weather"][0]["description"]
                
                # Tạo lời khuyên dễ hiểu
                advice = _generate_weather_advice(
                    temp=temp,
                    feels_like=feels_like,
                    humidity=humidity,
                    weather=weather_main,
                    description=weather_desc,
                    place_name=place_name
                )
                
                result = {
                    "temp": temp,
                    "feels_like": feels_like,
                    "humidity": humidity,
                    "weather": weather_main,
                    "description": weather_desc,
                    "advice": advice
                }
                
                print(f"    ☀️ Weather: {temp}°C, {weather_desc}")
                return result
                
    except Exception as e:
        print(f"    ⚠️ Error fetching weather: {e}")
        return None


def _generate_weather_advice(
    temp: float,
    feels_like: float,
    humidity: int,
    weather: str,
    description: str,
    place_name: str = ""
) -> str:
    """Tạo lời khuyên về thời tiết dễ hiểu cho người dùng."""
    
    location_text = f"tại {place_name}" if place_name else "ở đây"
    advice_parts = []
    
    # 1. Tình trạng thời tiết chính
    weather_status = {
        "Clear": "☀️ **Trời nắng đẹp**",
        "Clouds": "🌤️ **Trời nhiều mây**",
        "Rain": "🌧️ **Trời mưa**",
        "Drizzle": "🌦️ **Trời mưa phùn**",
        "Thunderstorm": "⛈️ **Có dông**",
        "Snow": "❄️ **Có tuyết**",
        "Mist": "🌫️ **Có sương mù**",
        "Fog": "🌫️ **Có sương mù**",
        "Haze": "😶‍🌫️ **Trời có khói mù**"
    }
    
    status = weather_status.get(weather, f"🌡️ **{description.capitalize()}**")
    advice_parts.append(status + f" {location_text}")
    
    # 2. Nhiệt độ
    if temp >= 35:
        advice_parts.append(f"🔥 Rất nóng ({temp}°C)! Cần uống nhiều nước, đội mũ, thoa kem chống nắng.")
    elif temp >= 30:
        advice_parts.append(f"🌡️ Khá nóng ({temp}°C). Nên mặc quần áo thoáng mát, mang theo nước.")
    elif temp >= 25:
        advice_parts.append(f"😊 Nhiệt độ dễ chịu ({temp}°C), thời tiết lý tưởng để đi chơi!")
    elif temp >= 20:
        advice_parts.append(f"🌤️ Mát mẻ ({temp}°C), nên mang theo áo khoác nhẹ.")
    elif temp >= 15:
        advice_parts.append(f"🧥 Hơi lạnh ({temp}°C), nên mặc áo dài tay hoặc áo khoác.")
    else:
        advice_parts.append(f"🥶 Lạnh ({temp}°C)! Cần mặc ấm, mang theo áo khoác dày.")
    
    # 3. Cảm giác thực tế vs nhiệt độ
    temp_diff = abs(feels_like - temp)
    if temp_diff >= 3:
        if feels_like > temp:
            advice_parts.append(f"💦 Cảm giác như {feels_like}°C (nóng hơn do độ ẩm cao).")
        else:
            advice_parts.append(f"💨 Cảm giác như {feels_like}°C (lạnh hơn do gió).")
    
    # 4. Độ ẩm
    if humidity >= 80:
        advice_parts.append(f"💧 Độ ẩm rất cao ({humidity}%), có thể cảm thấy oi bức.")
    elif humidity <= 30:
        advice_parts.append(f"🏜️ Độ ẩm thấp ({humidity}%), nên dưỡng ẩm da.")
    
    # 5. Lời khuyên theo tình trạng thời tiết
    if weather == "Rain" or weather == "Drizzle":
        advice_parts.append("☔ Nhớ mang theo áo mưa hoặc ô!")
    elif weather == "Thunderstorm":
        advice_parts.append("⚠️ Có dông, tránh ra ngoài nếu không cần thiết. Nếu phải đi, tìm nơi trú ẩn an toàn.")
    elif weather == "Clear" and temp >= 30:
        advice_parts.append("🕶️ Trời nắng gắt, đeo kính râm và thoa kem chống nắng!")
    elif weather == "Fog" or weather == "Mist":
        advice_parts.append("⚠️ Tầm nhìn hạn chế, cẩn thận khi di chuyển.")
    elif weather == "Haze":
        advice_parts.append("😷 Chất lượng không khí có thể không tốt, nên đeo khẩu trang.")
    
    return " ".join(advice_parts)
