import subprocess
import json
import re
import logging
from datetime import date

logger = logging.getLogger(__name__)

PARSE_PROMPT = """Read the receipt or invoice image at this exact file path: {image_path}

Extract every item, price, and all receipt metadata. Return ONLY a valid JSON object — no markdown fences, no explanation, just raw JSON — using this exact structure:

{{
    "store": "store or restaurant or vendor name, or null if not visible",
    "date": "YYYY-MM-DD, or null if not visible",
    "time": "HH:MM, or null if not visible",
    "items": [
        {{
            "name": "item name",
            "price": 0.00,
            "quantity": 1,
            "category": "see category list below"
        }}
    ],
    "subtotal": 0.00,
    "tax": 0.00,
    "total": 0.00
}}

Category list — pick the best fit, infer from the item name if needed:
  Groceries: vegetable / fruit / meat / seafood / dairy / eggs / bread / beverage / alcohol / snack / frozen / canned / condiment
  Household: cleaning / personal_care / home_repair / garden / furniture / appliance
  Dining: restaurant / takeout / cafe / bakery
  Children: education / kids_activity / toys / kids_clothing
  Health: pharmacy / healthcare / supplement
  Other: clothing / electronics / transportation / other

Rules:
- price is the total line price for that item (unit price × quantity)
- If you can't read a value, use null
- Categorize every item — infer from the name if needed
- Do not include coupons or discounts as items
- This may be any type of receipt (grocery, restaurant, hardware store, etc.) — extract everything
"""


def parse_receipt(image_path: str) -> dict:
    prompt = PARSE_PROMPT.format(image_path=image_path)

    result = subprocess.run(
        ["claude", "-p", prompt, "--allowedTools", "Read"],
        capture_output=True,
        text=True,
        timeout=180,
    )

    output = result.stdout.strip()
    if not output:
        raise ValueError(f"Claude returned no output. stderr: {result.stderr[:500]}")

    logger.debug(f"Claude raw output: {output[:300]}")

    # Strip markdown code fences if present
    output = re.sub(r"^```(?:json)?\s*", "", output)
    output = re.sub(r"\s*```$", "", output)

    match = re.search(r"\{[\s\S]*\}", output)
    if match:
        data = json.loads(match.group())
    else:
        data = json.loads(output)

    # Default missing date to today
    if not data.get("date"):
        data["date"] = date.today().isoformat()

    return data
