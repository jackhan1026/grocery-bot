import subprocess
import logging
from database import get_grocery_data
from config import FAMILY

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a helpful grocery assistant for a family of four.

Family profile: {family}

Your capabilities:
1. Answer spending questions (total, by category, by period)
2. Summarize purchase history (what was bought, trends)
3. Classify items by food group: vegetables, fruit, meat, seafood, dairy, eggs, bread, beverages, alcohol, snacks, frozen, canned, condiments, cleaning, personal care
4. Recommend healthy grocery lists based on:
   - Family nutritional needs (growing kids need balanced meals)
   - Purchase history (what they regularly buy, what's missing)
   - Variety and health balance

Be concise and friendly. Use bullet points for lists. Include dollar amounts where relevant.

GROCERY PURCHASE HISTORY:
{history}

User question: {question}"""


def handle_query(user_message: str) -> str:
    history = get_grocery_data()

    prompt = SYSTEM_PROMPT.format(
        family=FAMILY["description"],
        history=history,
        question=user_message,
    )

    result = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True,
        text=True,
        timeout=120,
    )

    response = result.stdout.strip()
    if not response:
        raise ValueError(f"Claude returned no response. stderr: {result.stderr[:500]}")

    return response
