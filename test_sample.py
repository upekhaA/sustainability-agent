"""
Quick test - runs the data extractor against sample invoice text.
No email or PDF needed.
"""

import json
from data_extractor import extract_consumption_data

# === Sample 1: SA Water Invoice ===
water_invoice = """
SA WATER
TAX INVOICE

Account Number: 9012345678
Service Address: 42 King William Street, Adelaide SA 5000

Billing Period: 01 December 2025 - 28 February 2026
Issue Date: 05 March 2026

Meter Reading:
  Previous: 1,245 kL (01 Dec 2025)
  Current:  1,290 kL (28 Feb 2026)
  Usage:    45 kL

Charges:
  Water Supply Charge (90 days)      $  67.80
  Water Usage (45 kL @ $2.742/kL)    $ 123.39
  Sewerage Charge                    $  89.50
  
  Subtotal                           $ 280.69
  GST                                $   0.00
  
  TOTAL AMOUNT DUE                   $ 280.69

Payment Due: 25 March 2026
"""

# === Sample 2: AGL Electricity Invoice ===
electricity_invoice = """
AGL ENERGY
TAX INVOICE

Customer: Jane Smith
Account: EL-88776655
Supply Address: 42 King William Street, Adelaide SA 5000

Billing Period: 01 January 2026 - 28 February 2026
Invoice Date: 03 March 2026

Electricity Usage:
  Peak (7am-10pm):     1,120 kWh @ $0.385/kWh    $ 431.20
  Off-Peak (10pm-7am):   730 kWh @ $0.215/kWh    $ 156.95
  Total Usage:         1,850 kWh

  Daily Supply Charge (59 days @ $1.12/day)       $  66.08
  
  Subtotal                                        $ 654.23
  GST (10%)                                       $  65.42
  
  TOTAL AMOUNT DUE                                $ 719.65

Payment Due: 20 March 2026
"""

print("=" * 60)
print("🧪 TEST 1: Water Invoice (SA Water)")
print("=" * 60)
result1 = extract_consumption_data(water_invoice)
print(json.dumps(result1, indent=2))

print("\n")
print("=" * 60)
print("🧪 TEST 2: Electricity Invoice (AGL)")
print("=" * 60)
result2 = extract_consumption_data(electricity_invoice)
print(json.dumps(result2, indent=2))

print("\n")
print("=" * 60)
print("📊 SUMMARY")
print("=" * 60)
for r in [result1, result2]:
    if "error" not in r:
        for c in r.get("consumption", []):
            print(f"  {r['invoice_type']}: {c['value']} {c['unit']} ({c.get('description', '')})")
