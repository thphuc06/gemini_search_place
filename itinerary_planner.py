# -*- coding: utf-8 -*-
"""
Simple Itinerary Planner - Single Gemini Prompt
Lập lịch trình du lịch đơn giản, tập trung SIGHTSEEING
"""
import sys
import codecs
from typing import List, Dict
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

# Fix encoding on Windows
if sys.platform == 'win32':
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    if hasattr(sys.stderr, 'buffer'):
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

try:
    import google.generativeai as genai
except ImportError:
    print("Cần cài: pip install google-generativeai")
    sys.exit(1)


@dataclass
class Activity:
    """1 hoạt động trong lịch trình"""
    time: str
    duration: str
    type: str  # sightseeing, restaurant, rest
    place_name: str
    description: str
    reason: str


@dataclass
class DayPlan:
    """Lịch trình 1 ngày"""
    day_number: int
    activities: List[Activity]


class SimpleItineraryPlanner:
    """
    Simple Itinerary Planner - CHỈ 1 GEMINI CALL
    Tập trung: SIGHTSEEING (70%) + Quán ăn (30%)
    """

    def __init__(self, gemini_api_key: str):
        genai.configure(api_key=gemini_api_key)
        # Use gemini-2.5-flash (newest stable)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def create_itinerary(self, location: str, days: int, preferences: str = "") -> List[DayPlan]:
        """
        Tạo lịch trình hoàn chỉnh với 1 Gemini call

        Args:
            location: Thành phố (vd: "Đà Lạt")
            days: Số ngày (1-7)
            preferences: Sở thích (vd: "thích núi non, thác nước")

        Returns:
            Complete itinerary
        """
        print("="*80)
        print(f"📅 ĐANG TẠO LỊCH TRÌNH...")
        print(f"📍 Địa điểm: {location}")
        print(f"📅 Số ngày: {days}")
        print(f"💡 Sở thích: {preferences if preferences else 'Ngắm cảnh, thư giãn'}")
        print("="*80)

        prompt = f"""
Bạn là chuyên gia LẬP LỊCH TRÌNH DU LỊCH tại Việt Nam.

YÊU CẦU:
- Địa điểm: {location}
- Số ngày: {days}
- Sở thích: {preferences if preferences else "Ngắm cảnh, thư giãn, khám phá"}

Hãy tạo lịch trình CHI TIẾT {days} ngày tại {location}.

NGUYÊN TẮC QUAN TRỌNG:
1. **SIGHTSEEING ƯU TIÊN** (70% thời gian)
   - Điểm tham quan, ngắm cảnh, thiên nhiên, văn hóa
   - Chọn điểm CÓ THẬT, nổi tiếng tại {location}

2. **Quán ăn PHỤ** (30% thời gian)
   - Chỉ bữa trưa + tối
   - Chọn quán GẦN điểm tham quan
   - Món đặc sản địa phương

3. **Sắp xếp hợp lý**
   - Các điểm gần nhau trong cùng ngày
   - Tính thời gian di chuyển
   - Buổi sáng: Điểm có view đẹp
   - Buổi chiều: Tham quan, khám phá

4. **Timeline thực tế**
   - Bắt đầu: 08:00
   - Kết thúc: 20:00
   - Mỗi điểm: 1.5-2 giờ
   - Di chuyển: 15-30 phút

TRẢ VỀ JSON THEO FORMAT:

[
  {{
    "day": 1,
    "activities": [
      {{
        "time": "08:00-10:00",
        "duration": "2 giờ",
        "type": "sightseeing",
        "place_name": "Tên địa điểm tiếng Việt",
        "description": "Mô tả ngắn về địa điểm",
        "reason": "Lý do chọn (VD: View đẹp buổi sáng, không khí trong lành)"
      }},
      {{
        "time": "12:00-13:30",
        "duration": "1.5 giờ",
        "type": "restaurant",
        "place_name": "Tên quán",
        "description": "Món đặc sản",
        "reason": "Gần Mê Linh Coffee 2km, món ngon"
      }},
      {{
        "time": "14:00-17:00",
        "duration": "3 giờ",
        "type": "sightseeing",
        "place_name": "Địa điểm khác",
        "description": "...",
        "reason": "..."
      }},
      {{
        "time": "18:00-19:30",
        "duration": "1.5 giờ",
        "type": "restaurant",
        "place_name": "Quán ăn tối",
        "description": "...",
        "reason": "..."
      }}
    ]
  }},
  {{
    "day": 2,
    "activities": [...]
  }}
]

LƯU Ý:
- CHỈ TRẢ VỀ JSON, KHÔNG TEXT KHÁC
- PHẢI có CHÍNH XÁC {days} ngày
- Mỗi ngày 4-5 hoạt động
- 70% sightseeing, 30% restaurant
- Địa điểm THỰC TẾ, nổi tiếng tại {location}
"""

        try:
            print(f"\n🤖 Đang gọi Gemini AI...")
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # DEBUG: Print raw response
            print(f"\n[DEBUG] Raw response length: {len(text)} chars")
            print(f"[DEBUG] First 500 chars: {text[:500]}")

            # Clean JSON - try multiple methods
            original_text = text

            # Method 1: Remove markdown code blocks
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
                print(f"[DEBUG] Cleaned with ```json marker")
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
                print(f"[DEBUG] Cleaned with ``` marker")

            # Method 2: Find JSON array
            import re
            match = re.search(r'\[\s*\{', text)
            if match:
                start = match.start()
                text = text[start:]
                print(f"[DEBUG] Found JSON array at position {start}")

            # Method 3: Try dirty JSON parsers
            data = None

            # Try standard JSON first
            try:
                data = json.loads(text)
                print(f"[DEBUG] ✅ Parsed with json.loads")
            except:
                pass

            # Try json5
            if not data:
                try:
                    import json5
                    data = json5.loads(text)
                    print(f"[DEBUG] ✅ Parsed with json5")
                except:
                    pass

            # Try json-repair
            if not data:
                try:
                    from json_repair import repair_json
                    repaired = repair_json(text)
                    data = json.loads(repaired)
                    print(f"[DEBUG] ✅ Parsed with json-repair")
                except:
                    pass

            if not data:
                print(f"[ERROR] Cannot parse JSON!")
                print(f"[ERROR] Cleaned text (first 1000 chars):\n{text[:1000]}")
                return []

            print(f"✅ Đã nhận lịch trình {len(data)} ngày từ Gemini")

            # Convert to DayPlan objects
            itinerary = []
            for day_data in data:
                print(f"[DEBUG] Processing day {day_data.get('day')}: {len(day_data.get('activities', []))} activities")

                activities = [
                    Activity(
                        time=act.get('time', 'N/A'),
                        duration=act.get('duration', 'N/A'),
                        type=act.get('type', 'sightseeing'),
                        place_name=act.get('place_name', 'Unknown'),
                        description=act.get('description', ''),
                        reason=act.get('reason', '')
                    )
                    for act in day_data.get('activities', [])
                ]

                itinerary.append(DayPlan(
                    day_number=day_data.get('day', len(itinerary) + 1),
                    activities=activities
                ))

            total_activities = sum(len(d.activities) for d in itinerary)
            print(f"✅ Hoàn thành! Tổng {total_activities} hoạt động")

            if total_activities == 0:
                print(f"[ERROR] No activities found!")
                print(f"[ERROR] Raw response:\n{original_text}")

            return itinerary

        except json.JSONDecodeError as e:
            print(f"❌ Lỗi parse JSON: {e}")
            print(f"Response (first 500): {text[:500]}...")
            return []
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            import traceback
            traceback.print_exc()
            return []

    def format_itinerary_text(self, itinerary: List[DayPlan]) -> str:
        """Format lịch trình thành text đẹp"""
        output = []

        for day in itinerary:
            output.append(f"\n{'='*80}")
            output.append(f"📅 NGÀY {day.day_number}")
            output.append(f"{'='*80}\n")

            for activity in day.activities:
                # Icon
                if activity.type == "sightseeing":
                    icon = "🏞️"
                elif activity.type == "restaurant":
                    icon = "🍽️"
                else:
                    icon = "⏸️"

                output.append(f"{activity.time} | {icon} {activity.place_name}")
                output.append(f"   📝 {activity.description}")
                output.append(f"   💡 {activity.reason}")
                output.append(f"   ⏱️  {activity.duration}\n")

        return "\n".join(output)


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()

    # Test
    planner = SimpleItineraryPlanner(os.getenv("GEMINI_API_KEY"))

    itinerary = planner.create_itinerary(
        location="Đà Lạt",
        days=2,
        preferences="thích ngắm cảnh thiên nhiên, thác nước, view đẹp"
    )

    if itinerary:
        print(planner.format_itinerary_text(itinerary))
