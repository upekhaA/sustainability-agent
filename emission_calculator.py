"""
Emission Calculator

Takes extracted invoice consumption data and calculates GHG emissions (kg CO2-e).
Classifies by Scope 1/2/3 per GHG Protocol.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from emission_factors import (
    get_electricity_factor,
    get_gas_factor,
    get_fuel_factor,
    get_water_factor,
    get_waste_factor,
    SCOPE_MAP,
)


# Unit normalisation — convert everything to the base unit expected by factors
UNIT_CONVERSIONS = {
    # Electricity → kWh
    "kwh": ("kWh", 1.0),
    "mwh": ("kWh", 1000.0),
    "wh":  ("kWh", 0.001),
    # Water → kL
    "l":   ("kL", 0.001),
    "kl":  ("kL", 1.0),
    "ml":  ("kL", 1e-6),
    "litres": ("kL", 0.001),
    "liters": ("kL", 0.001),
    "kilolitres": ("kL", 1.0),
    # Gas
    "gj":  ("GJ", 1.0),
    "mj":  ("MJ", 1.0),
    "m3":  ("m3", 1.0),
    "m³":  ("m3", 1.0),
    # Fuel → L
    "l_fuel": ("L", 1.0),
    # Waste → tonnes
    "kg":     ("tonnes", 0.001),
    "tonnes": ("tonnes", 1.0),
    "t":      ("tonnes", 1.0),
}


def normalise_unit(value: float, unit: str, category: str) -> tuple[float, str]:
    """Normalise value to the base unit for its category."""
    unit_lower = unit.lower().strip()

    # Handle fuel litres vs water litres
    if category == "fuel" and unit_lower in ("l", "litres", "liters"):
        return value, "L"

    key = unit_lower
    if key in UNIT_CONVERSIONS:
        base_unit, factor = UNIT_CONVERSIONS[key]
        return value * factor, base_unit

    # Return as-is if unknown
    return value, unit


def calculate_emission(
    category: str,
    value: float,
    unit: str,
    state: str = "SA",
    fuel_type: str = "diesel",
    water_type: str = "default",
    waste_type: str = "default",
) -> dict:
    """
    Calculate emissions for a single consumption line item.
    Returns kg CO2-e and metadata.
    """
    category_lower = category.lower()
    norm_value, norm_unit = normalise_unit(value, unit, category_lower)

    if category_lower == "electricity":
        factor = get_electricity_factor(state)
        # Factor is per kWh
        emissions_kg = norm_value * factor

    elif category_lower == "gas":
        factor = get_gas_factor(norm_unit)
        emissions_kg = norm_value * factor

    elif category_lower == "fuel":
        factor = get_fuel_factor(fuel_type)
        emissions_kg = norm_value * factor

    elif category_lower == "water":
        factor = get_water_factor(water_type)
        # Factor is per kL
        emissions_kg = norm_value * factor

    elif category_lower == "waste":
        factor = get_waste_factor(waste_type)
        # Factor is per tonne
        emissions_kg = norm_value * factor

    else:
        return {
            "category": category,
            "error": f"Unknown category: {category}",
            "emissions_kg_co2e": 0,
        }

    scope = SCOPE_MAP.get(category_lower, "Unknown")

    return {
        "category": category_lower,
        "scope": scope,
        "original_value": value,
        "original_unit": unit,
        "normalised_value": round(norm_value, 4),
        "normalised_unit": norm_unit,
        "emission_factor": factor,
        "emission_factor_unit": f"kg CO2-e/{norm_unit}",
        "emissions_kg_co2e": round(emissions_kg, 4),
        "emissions_t_co2e": round(emissions_kg / 1000, 6),
    }


def process_extraction(extraction: dict, state: str = "SA") -> dict:
    """
    Process a full extraction result and calculate emissions for all consumption items.
    """
    results = {
        "source_file": extraction.get("source_file", "unknown"),
        "invoice_type": extraction.get("invoice_type", "unknown"),
        "supplier": extraction.get("supplier", "unknown"),
        "billing_period": extraction.get("billing_period"),
        "calculated_at": datetime.now().isoformat(),
        "state": state,
        "line_items": [],
        "totals": {
            "emissions_kg_co2e": 0,
            "emissions_t_co2e": 0,
            "by_scope": {},
        },
    }

    for item in extraction.get("consumption", []):
        category = item.get("category", extraction.get("invoice_type", "other"))
        value = item.get("value", 0)
        unit = item.get("unit", "")

        emission = calculate_emission(
            category=category,
            value=value,
            unit=unit,
            state=state,
        )
        emission["description"] = item.get("description", "")
        results["line_items"].append(emission)

        # Accumulate totals
        kg = emission.get("emissions_kg_co2e", 0)
        results["totals"]["emissions_kg_co2e"] += kg
        results["totals"]["emissions_t_co2e"] += kg / 1000

        scope = emission.get("scope", "Unknown")
        if scope not in results["totals"]["by_scope"]:
            results["totals"]["by_scope"][scope] = 0
        results["totals"]["by_scope"][scope] += kg

    # Round totals
    results["totals"]["emissions_kg_co2e"] = round(results["totals"]["emissions_kg_co2e"], 4)
    results["totals"]["emissions_t_co2e"] = round(results["totals"]["emissions_t_co2e"], 6)
    for scope in results["totals"]["by_scope"]:
        results["totals"]["by_scope"][scope] = round(results["totals"]["by_scope"][scope], 4)

    return results


def process_extraction_file(filepath: str, state: str = "SA") -> list[dict]:
    """Process all extractions from a JSON file."""
    data = json.loads(Path(filepath).read_text())
    if isinstance(data, dict):
        data = [data]

    results = []
    for extraction in data:
        if "error" in extraction:
            continue
        result = process_extraction(extraction, state=state)
        results.append(result)

    return results


if __name__ == "__main__":
    # Demo with sample extracted data
    sample_extraction = {
        "invoice_type": "electricity",
        "supplier": "AGL Energy",
        "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
        "consumption": [
            {"category": "electricity", "value": 1200, "unit": "kWh", "description": "Peak usage"},
            {"category": "electricity", "value": 650, "unit": "kWh", "description": "Off-peak usage"},
        ],
        "total_cost": {"amount": 450.00, "currency": "AUD"},
        "source_file": "sample_electricity.pdf",
    }

    water_extraction = {
        "invoice_type": "water",
        "supplier": "SA Water",
        "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
        "consumption": [
            {"category": "water", "value": 45, "unit": "kL", "description": "Water usage"},
        ],
        "total_cost": {"amount": 280.75, "currency": "AUD"},
        "source_file": "sample_water.pdf",
    }

    gas_extraction = {
        "invoice_type": "gas",
        "supplier": "AGL Gas",
        "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
        "consumption": [
            {"category": "gas", "value": 8.5, "unit": "GJ", "description": "Natural gas"},
        ],
        "total_cost": {"amount": 195.00, "currency": "AUD"},
        "source_file": "sample_gas.pdf",
    }

    print("🌍 Emission Calculator Demo\n")
    print("=" * 60)

    for extraction in [sample_extraction, water_extraction, gas_extraction]:
        result = process_extraction(extraction, state="SA")
        print(f"\n📄 {result['supplier']} ({result['invoice_type']})")
        print(f"   Period: {result['billing_period']['start']} → {result['billing_period']['end']}")
        for item in result["line_items"]:
            print(f"   {item['description']}: {item['original_value']} {item['original_unit']}")
            print(f"     → {item['emissions_kg_co2e']} kg CO2-e ({item['scope']})")
        print(f"   TOTAL: {result['totals']['emissions_kg_co2e']} kg CO2-e "
              f"({result['totals']['emissions_t_co2e']} tonnes)")
        print(f"   By scope: {result['totals']['by_scope']}")

    print(f"\n{'=' * 60}")
