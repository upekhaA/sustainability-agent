"""
Data Extractor - Uses Claude to classify invoices and extract structured
consumption data (water in litres, electricity in kWh, etc.)
"""

import json
import os
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

EXTRACTION_PROMPT = """You are an invoice data extraction agent for sustainability reporting.

Analyze the following invoice text and extract:

1. **Invoice type** — classify as one of: electricity, water, gas, fuel, waste, other
2. **Consumption data** — extract numerical consumption with units
3. **Billing period** — start and end dates
4. **Supplier** — company name
5. **Account/site** — location or account identifier if available
6. **Total cost** — monetary amount and currency

Return ONLY valid JSON in this exact format:

{
  "invoice_type": "electricity|water|gas|fuel|waste|other",
  "supplier": "Company Name",
  "account_id": "account or site reference",
  "billing_period": {
    "start": "YYYY-MM-DD",
    "end": "YYYY-MM-DD"
  },
  "consumption": [
    {
      "category": "electricity",
      "value": 1234.5,
      "unit": "kWh",
      "description": "Total electricity consumption"
    }
  ],
  "total_cost": {
    "amount": 250.00,
    "currency": "AUD"
  },
  "confidence": 0.95,
  "notes": "Any relevant observations about data quality"
}

Rules:
- For electricity: extract kWh (kilowatt-hours). If only MWh given, convert to kWh.
- For water: extract litres (L). If kilolitres (kL) given, convert to litres.
- For gas: extract GJ (gigajoules) or cubic metres (m³).
- If multiple consumption line items exist (e.g., peak/off-peak), include each separately.
- If you cannot determine a field, set it to null.
- Confidence should reflect how certain you are about the extraction (0.0 to 1.0).

Invoice text:
"""


def extract_consumption_data(invoice_text: str) -> dict:
    """Send invoice text to Claude for structured data extraction."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": EXTRACTION_PROMPT + invoice_text
            }
        ]
    )

    response_text = response.content[0].text.strip()

    # Handle markdown-wrapped JSON
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])

    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        return {
            "error": "Failed to parse extraction response",
            "raw_response": response_text,
        }


if __name__ == "__main__":
    # Test with sample invoice text
    sample = """
    SA Water
    Tax Invoice
    Account Number: 1234567
    Service Address: 123 Main St, Adelaide SA 5000
    Billing Period: 01/12/2025 - 28/02/2026
    
    Water Usage: 45 kL
    Sewerage Charge: $89.50
    Water Usage Charge: $123.45
    Supply Charge: $67.80
    
    Total Amount Due: $280.75 (inc GST)
    """

    result = extract_consumption_data(sample)
    print(json.dumps(result, indent=2))
