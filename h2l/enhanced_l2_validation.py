"""
Enhanced L2 with Code-Specific Validation Rules

Adds special handling for commonly confused codes:
- X60-X84 (suicide) vs 0303 (death)
- Violence codes (0102, 0206, T74)
- Mental health codes
"""

# Add to OptimizedL2Detector class

def _get_code_specific_rules(self, code: str) -> str:
    """
    Get specific validation rules for certain problem codes.

    Returns:
        Additional rules for the code, or empty string
    """
    rules = {
        "X60-X84": """
เพิ่มเติมสำหรับ X60-X84 (ฆ่าตัวตาย):
- ต้องมีคำว่า "อยากตาย", "คิดฆ่าตัวตาย", "แขวนคอ", "กินยาเกิน"
- ถ้าเป็นเรื่องคนอื่นตาย (ไม่ใช่ตัวเอง) → false
- ถ้าเป็นอดีต "เคยคิด" → false""",

        "0303": """
เพิ่มเติมสำหรับ 0303 (เสียชีวิตของสมาชิก):
- ต้องมีคำว่า "ตาย", "เสียชีวิต", "ถึงแก่กรรม" ของ*คนอื่น*
- ถ้าเป็น "อยากตาย" ของตัวเอง → false (นั่นคือ X60-X84)
- ต้องระบุว่าใครตาย (พ่อตาย, แม่ตาย, etc)""",

        "0102": """
เพิ่มเติมสำหรับ 0102 (ความรุนแรงคู่สมรส):
- ต้องเป็นระหว่าง สามี-ภรรยา หรือ แฟน
- ถ้าเป็นพ่อ-ลูก หรือ แม่-ลูก → false (นั่นคือ 0206)""",

        "0206": """
เพิ่มเติมสำหรับ 0206 (ทารุณกรรมบุตร):
- ต้องเป็น พ่อ/แม่ → ลูก/เด็ก
- ถ้าเป็นระหว่างคู่สมรส → false (นั่นคือ 0102)""",

        "0208": """
เพิ่มเติมสำหรับ 0208 (จิตเวช พ่อ/แม่/ลูก):
- ต้องมีคำเกี่ยวกับจิตเวช: "ป่วยจิตเวช", "โรคจิต", "ซึมเศร้า"
- ถ้าเป็นแค่ "เครียด" ไม่นับ""",
    }

    return rules.get(code, "")


def validate_enhanced(self, problem: Dict[str, Any], text: str, timeout: int = 30) -> Dict[str, Any]:
    """
    Enhanced validation with code-specific rules.
    """
    import requests
    import json as json_lib

    # Get code-specific rules
    extra_rules = self._get_code_specific_rules(problem['code'])

    # Build enhanced prompt
    user_prompt = f"""ข้อความ: "{text[:200]}"

ปัญหา: {problem['code']} - {problem['name']}

{extra_rules}

มีจริงหรือไม่?"""

    full_prompt = f"{self.system_prompt}\n\n{user_prompt}"

    # Rest of validation code same as before...
    # (Same implementation as validate())
