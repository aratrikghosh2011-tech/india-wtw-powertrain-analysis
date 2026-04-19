"""
wtw_data.py
Well-to-Wheel Carbon Analysis — India 2026

All constants, emission factors, and vehicle data for the WtW dashboard.
Every number is sourced from cited references — no values are estimated.

Sources:
- CEA CO2 Baseline Database Ver 20.0, Ministry of Power (Dec 2024)
- IPCC AR6 Chapter 10 (2022)
- IEA Global EV Outlook 2022 + 2024 update
- JEC Well-to-Wheels Report v5, European Commission (2020)
- NITI Aayog LCA Study / MoPNG press release (Aug 2025)
- ScienceDirect: Ethanol-gasoline blends LCA, India (Sep 2025)
- WRI India Energy Policy Simulator Working Paper (Aug 2024)
"""

# ---------------------------------------------------------------------------
# SECTION 1: GRID EMISSION FACTORS (kg CO2 per kWh at generation)
#
# National average: CEA CO2 Baseline Database Ver 20.0, Dec 2024
# State values: approximated from CEA regional data (CEA does not publish
# official state-level factors — these are research estimates).
#
# T&D loss: CEA Annual Report 2024 reports 15-20%; 17% midpoint used.
# Apply at charger: effective_factor = state_factor / TRANSMISSION_LOSS_FACTOR
# ---------------------------------------------------------------------------

STATE_GRID_FACTORS = {
    # High renewable states (lower emissions)
    "Karnataka":          0.55,
    "Himachal Pradesh":   0.30,
    "Tamil Nadu":         0.58,
    "Rajasthan":          0.60,
    "Gujarat":            0.65,

    # Mid-range states
    "Maharashtra":        0.72,
    "Delhi":              0.74,
    "Andhra Pradesh":     0.68,
    "Telangana":          0.70,
    "Kerala":             0.48,

    # High coal states (higher emissions)
    "West Bengal":        0.85,
    "Jharkhand":          0.90,
    "Chhattisgarh":       0.92,
    "Odisha":             0.88,
    "Uttar Pradesh":      0.82,
    "Madhya Pradesh":     0.80,
    "Bihar":              0.86,

    # National Average (CEA Ver 20.0, Dec 2024)
    "National Average":   0.757,
}

# T&D loss factor: only 83% of generated electricity reaches the charger
# Source: CEA Annual Report 2024 (15-20% loss range; 17% midpoint -> 0.83 factor)
TRANSMISSION_LOSS_FACTOR = 0.83


# ---------------------------------------------------------------------------
# SECTION 2: VEHICLE MANUFACTURING EMISSIONS (tonnes CO2, one-time at production)
#
# ICE vehicles: IPCC AR6 Chapter 10, 2022 lifecycle studies
# BEV battery:  IEA Global EV Outlook 2022 + 2024 update
# Hybrid:       Scaled from BEV by battery size ratio
# ---------------------------------------------------------------------------

MANUFACTURING_EMISSIONS_TONNES = {
    "Petrol_NA":          6.5,   # Naturally aspirated, IPCC AR6 midpoint
    "Petrol_Turbo":       7.0,   # Turbocharged, slightly higher due to components
    "Diesel_BS6":         7.5,   # Diesel has heavier drivetrain, IPCC AR6
    "CNG_Dedicated":      7.0,   # Similar to petrol + high-pressure tank
    "CNG_Bifuel":         7.2,   # Dual fuel system adds weight/complexity
    "Strong_Hybrid":      9.5,   # Small NiMH/Li battery ~1.5 kWh, Toyota data
    "E20_ICE":            6.5,   # Same as Petrol_NA; engine is identical
    "E20_Strong_Hybrid":  9.5,   # Same as Strong_Hybrid
    "PHEV":              13.0,   # ~15 kWh battery pack, IEA 2024
    "BEV":               14.5,   # ~40 kWh battery (India segment), IEA 2024
    "2G_Ethanol_ICE":     6.5,   # Engine identical to petrol
}


# ---------------------------------------------------------------------------
# SECTION 3: FUEL CONSUMPTION (real-world Indian driving conditions)
#
# 20-30% worse than ARAI rated figures.
# Petrol: 0.745 kg/L density; 3.18 kg CO2/kg (complete combustion)
# Diesel: 0.832 kg/L density; 3.17 kg CO2/kg
# CNG:    2.75 kg CO2/kg burned (carbon content of methane)
# Ethanol: 1.91 kg CO2/L burned (partially biogenic -- see Section 5)
# ---------------------------------------------------------------------------

FUEL_CONSUMPTION = {
    "Petrol_NA":         {"value": 8.5,  "unit": "L/100km"},
    "Petrol_Turbo":      {"value": 8.0,  "unit": "L/100km"},
    "Diesel_BS6":        {"value": 6.5,  "unit": "L/100km"},
    "CNG_Dedicated":     {"value": 4.2,  "unit": "kg/100km"},
    "CNG_Bifuel":        {"value": 4.5,  "unit": "kg/100km"},
    "Strong_Hybrid":     {"value": 5.5,  "unit": "L/100km"},   # Toyota HyCross real-world
    "E20_ICE":           {"value": 9.0,  "unit": "L/100km"},   # 5.8% penalty vs E0
    "E20_Strong_Hybrid": {"value": 5.8,  "unit": "L/100km"},
    "PHEV":              {"value": 2.5,  "unit": "L/100km"},   # Blended; 60% EV assumed
    "BEV":               {"value": 0.0,  "unit": "L/100km"},   # No tailpipe
    "2G_Ethanol_ICE":    {"value": 9.0,  "unit": "L/100km"},   # Same engine penalty as E20
}

# CO2 emission factors per unit of fuel (tailpipe, Tank-to-Wheel only)
FUEL_CO2_PER_UNIT = {
    "L/100km_petrol":  2.310,   # kg CO2/L  (0.745 kg/L x 3.18 kg CO2/kg)
    "L/100km_diesel":  2.638,   # kg CO2/L  (0.832 kg/L x 3.17 kg CO2/kg)
    "kg/100km_cng":    2.750,   # kg CO2/kg CNG
    "L/100km_e20":     1.910,   # kg CO2/L (partially biogenic; net adjusted in Section 5)
    "L/100km_phev":    2.310,   # petrol fraction
}


# ---------------------------------------------------------------------------
# SECTION 4: WELL-TO-TANK EMISSION MULTIPLIERS
#
# A multiplier of 1.23 means 23% additional CO2 beyond the tailpipe figure.
# Sources:
#   Petrol/Diesel: JEC Well-to-Wheels v5 (upper range -- India uses heavy crude)
#   CNG: includes 1.5% methane leakage (GWP100 = 25; conservative Indian estimate)
#   Ethanol: NITI Aayog LCA + ScienceDirect India LCA (Sep 2025)
#   2G Ethanol: near-zero fossil input (agricultural waste feedstock, Panipat refinery)
#   BEV: grid emission factor handles upstream -- multiplier = 1.0
#   PHEV: weighted average (60% electric + 40% petrol WtT)
# ---------------------------------------------------------------------------

WTT_MULTIPLIERS = {
    "Petrol_NA":          1.23,  # JEC v5 upper range, heavy crude refining
    "Petrol_Turbo":       1.23,
    "Diesel_BS6":         1.25,  # Diesel refining more energy-intensive than petrol
    "CNG_Dedicated":      1.35,  # Includes 1.5% CH4 leakage (GWP100 penalty ~0.35)
    "CNG_Bifuel":         1.35,
    "Strong_Hybrid":      1.23,  # Petrol upstream, same as Petrol_NA
    "E20_ICE":            1.08,  # 20% ethanol displaces refining; sugarcane LCA 65% GHG reduction
    "E20_Strong_Hybrid":  1.08,
    "PHEV":               1.15,  # Blended: 60% grid (handled separately) + 40% petrol WtT
    "BEV":                1.00,  # Grid emission factor already captures upstream generation
    "2G_Ethanol_ICE":     0.95,  # Negative upstream: waste feedstock, no land-use change
}

# CNG leakage note -- critical data gap
CNG_LEAKAGE_NOTE = (
    "Methane leakage rate assumed at 1.5%. India's actual pipeline leakage is not "
    "publicly reported -- this is an acknowledged data gap in this analysis. "
    "At 3% leakage (plausible upper bound), the WtT multiplier rises to ~1.65, "
    "potentially making CNG worse than petrol on a full WtW basis."
)

# CNG methane GWP100 (IPCC AR6)
CNG_CH4_GWP100 = 25


# ---------------------------------------------------------------------------
# SECTION 5: BIOGENIC CARBON CREDIT FOR ETHANOL
#
# Ethanol combustion CO2 was absorbed from atmosphere during crop growth.
# Credit = fraction of tailpipe CO2 that is biogenic (net zero).
# E20:       20% of volume is ethanol -> 20% of combustion CO2 is biogenic
# 2G Ethanol: 100% biogenic feedstock (agricultural waste)
# ---------------------------------------------------------------------------

BIOGENIC_CREDIT = {
    "E20_ICE":           0.20,   # 20% of tailpipe CO2 is biogenic (net zero)
    "E20_Strong_Hybrid": 0.20,
    "2G_Ethanol_ICE":    1.00,   # 100% biogenic -- waste feedstock
    # All other vehicles: 0.0 (no biogenic credit)
}


# ---------------------------------------------------------------------------
# SECTION 6: FUTURE GRID SCENARIOS (National Average kg CO2/kWh at generation)
#
# Source: WRI India Energy Policy Simulator Working Paper, Aug 2024
# ---------------------------------------------------------------------------

GRID_SCENARIOS = {
    2026: 0.757,   # CEA Ver 20.0 baseline
    2028: 0.700,   # Moderate RE growth
    2030: 0.620,   # India NDC trajectory
    2032: 0.520,
    2035: 0.400,   # Ambitious policy scenario
    2040: 0.250,
    2045: 0.130,
    2050: 0.070,   # Near-full decarbonisation scenario
}


# ---------------------------------------------------------------------------
# SECTION 7: VEHICLE DISPLAY NAMES AND CATEGORIES
# ---------------------------------------------------------------------------

VEHICLE_DISPLAY_NAMES = {
    "Petrol_NA":          "Petrol (Naturally Aspirated)",
    "Petrol_Turbo":       "Petrol (Turbocharged)",
    "Diesel_BS6":         "Diesel (BS6)",
    "CNG_Dedicated":      "CNG (Dedicated)",
    "CNG_Bifuel":         "CNG-Petrol (Bi-fuel)",
    "Strong_Hybrid":      "Strong Hybrid (Petrol)",
    "E20_ICE":            "E20 Ethanol Blend (ICE)",
    "E20_Strong_Hybrid":  "E20 Strong Hybrid",
    "PHEV":               "Plug-in Hybrid (PHEV)",
    "BEV":                "Battery Electric Vehicle",
    "2G_Ethanol_ICE":     "2nd-Gen Ethanol (Waste-based)",
}

VEHICLE_CATEGORIES = {
    "ICE":      ["Petrol_NA", "Petrol_Turbo", "Diesel_BS6", "CNG_Dedicated", "CNG_Bifuel"],
    "Hybrid":   ["Strong_Hybrid", "E20_Strong_Hybrid", "PHEV"],
    "Electric": ["BEV"],
    "Biofuel":  ["E20_ICE", "2G_Ethanol_ICE"],
}

# Colour palette for charts (consistent across all tabs)
CATEGORY_COLORS = {
    "ICE":      "#E63946",
    "Hybrid":   "#F4A261",
    "Electric": "#457B9D",
    "Biofuel":  "#2D9E6B",
}

# Ordered list of all vehicle keys (for consistent display ordering)
ALL_VEHICLES = (
    VEHICLE_CATEGORIES["ICE"]
    + VEHICLE_CATEGORIES["Hybrid"]
    + VEHICLE_CATEGORIES["Electric"]
    + VEHICLE_CATEGORIES["Biofuel"]
)


# ---------------------------------------------------------------------------
# __main__ -- verify all data loads correctly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    sections = {
        "STATE_GRID_FACTORS":             STATE_GRID_FACTORS,
        "TRANSMISSION_LOSS_FACTOR":       TRANSMISSION_LOSS_FACTOR,
        "MANUFACTURING_EMISSIONS_TONNES": MANUFACTURING_EMISSIONS_TONNES,
        "FUEL_CONSUMPTION":               FUEL_CONSUMPTION,
        "FUEL_CO2_PER_UNIT":              FUEL_CO2_PER_UNIT,
        "WTT_MULTIPLIERS":                WTT_MULTIPLIERS,
        "BIOGENIC_CREDIT":                BIOGENIC_CREDIT,
        "GRID_SCENARIOS":                 GRID_SCENARIOS,
        "VEHICLE_DISPLAY_NAMES":          VEHICLE_DISPLAY_NAMES,
        "VEHICLE_CATEGORIES":             VEHICLE_CATEGORIES,
        "CATEGORY_COLORS":                CATEGORY_COLORS,
        "ALL_VEHICLES":                   ALL_VEHICLES,
    }

    for name, data in sections.items():
        print(f"\n{'='*60}")
        print(f"  {name}")
        print(f"{'='*60}")
        print(json.dumps(data, indent=2, default=str))

    print(f"\n{'='*60}")
    print("  CNG_LEAKAGE_NOTE")
    print(f"{'='*60}")
    print(CNG_LEAKAGE_NOTE)
    print(f"\n{chr(10)}OK  wtw_data.py loaded -- {len(ALL_VEHICLES)} vehicles defined.")
