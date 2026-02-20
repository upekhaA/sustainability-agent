"""
Emission Factors Database

Based on Australian National Greenhouse Accounts (NGA) Factors 2024.
Factors are in kg CO2-e per unit of consumption.

Sources:
- Department of Climate Change, Energy, the Environment and Water
- National Greenhouse Accounts Factors (August 2024)
- https://www.dcceew.gov.au/climate-change/publications/national-greenhouse-accounts-factors-2024
"""

# Scope 2 — Electricity (kg CO2-e per kWh) by state/territory
# Includes Scope 2 (indirect) emissions from purchased electricity
ELECTRICITY_FACTORS = {
    "SA":  0.41,   # South Australia
    "VIC": 0.79,   # Victoria (brown coal heavy)
    "NSW": 0.68,   # New South Wales
    "QLD": 0.73,   # Queensland
    "WA":  0.54,   # Western Australia (SWIS)
    "TAS": 0.13,   # Tasmania (hydro dominant)
    "NT":  0.54,   # Northern Territory
    "ACT": 0.41,   # ACT (uses NSW grid but has renewables offsets)
    "AU":  0.68,   # National average fallback
}

# Scope 1 — Natural Gas (kg CO2-e per unit)
GAS_FACTORS = {
    "GJ":  51.4,   # per gigajoule
    "m3":  2.08,   # per cubic metre (natural gas ~38.7 MJ/m³)
    "MJ":  0.0514, # per megajoule
}

# Scope 1 — Fuel combustion (kg CO2-e per litre)
FUEL_FACTORS = {
    "diesel":   2.68,
    "petrol":   2.31,
    "lpg":      1.56,
    "biodiesel": 0.27,  # B100 biogenic component excluded per NGA
    "ethanol":  0.0,    # biogenic — zero under NGA Scope 1
}

# Scope 3 — Water supply & treatment (kg CO2-e per kL)
# Varies by utility; these are indicative Australian averages
WATER_FACTORS = {
    "supply":    0.42,   # per kilolitre supplied
    "sewerage":  0.55,   # per kilolitre treated
    "recycled":  0.15,   # per kilolitre recycled water
    "default":   0.42,   # fallback if type unknown
}

# Scope 3 — Waste disposal (kg CO2-e per tonne)
WASTE_FACTORS = {
    "general_landfill":   1100.0,  # mixed municipal solid waste
    "paper_cardboard":    1200.0,
    "food_organic":       1500.0,  # high methane potential
    "construction":        500.0,
    "recycled":             21.0,  # transport + processing only
    "default":            1100.0,
}

# Scope classification for each category
SCOPE_MAP = {
    "electricity": "Scope 2",
    "gas":         "Scope 1",
    "fuel":        "Scope 1",
    "water":       "Scope 3",
    "waste":       "Scope 3",
}


def get_electricity_factor(state: str = "AU") -> float:
    """Get electricity emission factor for a given state."""
    return ELECTRICITY_FACTORS.get(state.upper(), ELECTRICITY_FACTORS["AU"])


def get_gas_factor(unit: str = "GJ") -> float:
    """Get gas emission factor for given unit."""
    return GAS_FACTORS.get(unit, GAS_FACTORS["GJ"])


def get_fuel_factor(fuel_type: str = "diesel") -> float:
    """Get fuel emission factor for given fuel type."""
    return FUEL_FACTORS.get(fuel_type.lower(), FUEL_FACTORS["diesel"])


def get_water_factor(water_type: str = "default") -> float:
    """Get water emission factor."""
    return WATER_FACTORS.get(water_type.lower(), WATER_FACTORS["default"])


def get_waste_factor(waste_type: str = "default") -> float:
    """Get waste emission factor."""
    return WASTE_FACTORS.get(waste_type.lower(), WASTE_FACTORS["default"])
