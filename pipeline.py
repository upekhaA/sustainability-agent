"""
Pipeline - Orchestrates the full flow:
  Email → Parse → Extract → Store
"""

import json
from datetime import datetime
from pathlib import Path

from email_monitor import fetch_invoices
from invoice_parser import extract_text
from data_extractor import extract_consumption_data
from emission_calculator import process_extraction
from report_generator import generate_report

OUTPUT_DIR = Path("extracted_data")
EMISSIONS_DIR = Path("emissions_data")
EMISSIONS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def process_invoice(attachment: dict) -> dict:
    """Process a single invoice attachment through the pipeline."""
    filepath = attachment["path"]
    filename = attachment["filename"]

    print(f"\n📄 Processing: {filename}")

    # Step 1: Extract text
    print("   → Extracting text...")
    text = extract_text(filepath)
    if not text.strip():
        print("   ⚠️  No text extracted")
        return {"filename": filename, "error": "No text could be extracted"}

    print(f"   → Extracted {len(text)} characters")

    # Step 2: LLM classification & data extraction
    print("   → Classifying and extracting data...")
    data = extract_consumption_data(text)

    if "error" in data:
        print(f"   ⚠️  Extraction error: {data['error']}")
    else:
        print(f"   ✅ Type: {data.get('invoice_type', 'unknown')}")
        for item in data.get("consumption", []):
            print(f"      {item['category']}: {item['value']} {item['unit']}")

    # Add metadata
    data["source_file"] = filename
    data["processed_at"] = datetime.now().isoformat()
    data["raw_text_length"] = len(text)

    return data


def run_pipeline():
    """Run the full pipeline: fetch emails → process invoices → save results."""
    print("🚀 Starting invoice processing pipeline\n")

    # Fetch emails
    print("📧 Checking inbox for new invoices...")
    emails = fetch_invoices()

    if not emails:
        print("No new invoices found.")
        return []

    all_results = []

    for email_data in emails:
        print(f"\n{'='*60}")
        print(f"📨 Email: {email_data['subject']}")
        print(f"   From: {email_data['sender']}")

        for attachment in email_data["attachments"]:
            result = process_invoice(attachment)
            result["email_subject"] = email_data["subject"]
            result["email_sender"] = email_data["sender"]
            all_results.append(result)

    # Save extraction results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = OUTPUT_DIR / f"extraction_{timestamp}.json"
    output_file.write_text(json.dumps(all_results, indent=2))
    print(f"\n💾 Extraction results saved to {output_file}")

    # Calculate emissions
    print(f"\n🌍 Calculating emissions...")
    emission_results = []
    for r in all_results:
        if "error" not in r:
            emission = process_extraction(r, state="SA")
            emission_results.append(emission)

    emissions_file = EMISSIONS_DIR / f"emissions_{timestamp}.json"
    emissions_file.write_text(json.dumps(emission_results, indent=2))
    print(f"💾 Emission results saved to {emissions_file}")

    # Summary
    print(f"\n{'='*60}")
    print(f"📊 Summary: Processed {len(all_results)} invoices")
    total_kg = 0
    scope_totals = {}
    for e in emission_results:
        inv_type = e.get("invoice_type", "unknown")
        supplier = e.get("supplier", "unknown")
        kg = e["totals"]["emissions_kg_co2e"]
        total_kg += kg
        print(f"   {supplier} ({inv_type}): {kg} kg CO2-e")
        for scope, val in e["totals"]["by_scope"].items():
            scope_totals[scope] = scope_totals.get(scope, 0) + val

    print(f"\n   🔥 Total emissions: {round(total_kg, 2)} kg CO2-e ({round(total_kg/1000, 4)} tonnes)")
    for scope, val in sorted(scope_totals.items()):
        print(f"      {scope}: {round(val, 2)} kg CO2-e")

    # Generate IFRS S2 report
    if emission_results:
        report_path = generate_report(
            emission_results,
            entity_name="Reporting Entity",
            state="SA",
        )
        print(f"📋 IFRS S2 report generated: {report_path}")

    return {"extractions": all_results, "emissions": emission_results}


def process_local_file(filepath: str, state: str = "SA") -> dict:
    """Process a single local file (for testing without email)."""
    attachment = {
        "path": filepath,
        "filename": Path(filepath).name,
        "content_type": "application/pdf",
    }
    extraction = process_invoice(attachment)

    print(f"\n📋 Extraction:")
    print(json.dumps(extraction, indent=2))

    if "error" not in extraction:
        emission = process_extraction(extraction, state=state)
        print(f"\n🌍 Emissions:")
        print(json.dumps(emission, indent=2))
        return {"extraction": extraction, "emission": emission}

    return {"extraction": extraction}


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Process a local file for testing
        process_local_file(sys.argv[1])
    else:
        # Run full email pipeline
        run_pipeline()
