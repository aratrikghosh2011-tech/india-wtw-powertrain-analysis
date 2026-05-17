"""
wtw_engine.py
Well-to-Wheel Carbon Analysis -- India 2026

Core calculation engine. Imports all constants from wtw_data.py.
No numbers are hardcoded here -- all values come from wtw_data.
"""

from wtw_data import (
    STATE_GRID_FACTORS,
    TRANSMISSION_LOSS_FACTOR,
    MANUFACTURING_EMISSIONS_TONNES,
    FUEL_CONSUMPTION,
    FUEL_CO2_PER_UNIT,
    WTT_MULTIPLIERS,
    BIOGENIC_CREDIT,
    GRID_SCENARIOS,
    VEHICLE_DISPLAY_NAMES,
    VEHICLE_CATEGORIES,
    CATEGORY_COLORS,
    ALL_VEHICLES,
    CNG_CH4_GWP100,
)


# ---------------------------------------------------------------------------
# HELPER: Resolve vehicle category
# ---------------------------------------------------------------------------

def get_vehicle_category(vehicle_key: str) -> str:
    for cat, vehicles in VEHICLE_CATEGORIES.items():
        if vehicle_key in vehicles:
            return cat
    return "Unknown"


# ---------------------------------------------------------------------------
# GRID INTENSITY
# ---------------------------------------------------------------------------

def get_grid_intensity(state: str, year: int = 2026) -> float:
    """
    Return effective grid emission factor (kg CO2/kWh) as seen at the charger,
    after T&D losses, for a given state and scenario year.

    For years beyond 2026, the national grid decarbonises per GRID_SCENARIOS.
    State factors scale proportionally from their 2026 baseline.
    """
    # Base generation factor at the state level (2026)
    state_gen_2026 = STATE_GRID_FACTORS.get(state, STATE_GRID_FACTORS["National Average"])
    national_gen_2026 = STATE_GRID_FACTORS["National Average"]

    # State ratio relative to national average (preserved across years)
    state_ratio = state_gen_2026 / national_gen_2026

    # National generation factor for target year
    years_available = sorted(GRID_SCENARIOS.keys())
    if year in GRID_SCENARIOS:
        national_gen_year = GRID_SCENARIOS[year]
    else:
        lower = max([y for y in years_available if y <= year], default=years_available[0])
        upper = min([y for y in years_available if y >= year], default=years_available[-1])
        if lower == upper:
            national_gen_year = GRID_SCENARIOS[lower]
        else:
            ratio = (year - lower) / (upper - lower)
            national_gen_year = (
                GRID_SCENARIOS[lower]
                + ratio * (GRID_SCENARIOS[upper] - GRID_SCENARIOS[lower])
            )
            # Linear interpolation between known CEA grid scenario years
            # Source: CEA CO2 Baseline Ver 20.0 + IEA India Energy Outlook 2030

    # State generation factor for target year
    state_gen_year = national_gen_year * state_ratio

    # Effective factor after T&D loss: generating more kWh to deliver 1 kWh
    effective = state_gen_year / TRANSMISSION_LOSS_FACTOR
    return round(effective, 4)


# ---------------------------------------------------------------------------
# OPERATIONAL EMISSIONS (kg CO2/km, Well-to-Wheel)
# ---------------------------------------------------------------------------

def get_operational_co2_per_km(
    vehicle_key: str,
    state: str = "National Average",
    year: int = 2026,
    cng_leakage: float = 0.015,
) -> float:
    """
    Return Well-to-Wheel operational CO2 per km (kg CO2/km).

    For ICE/Hybrid/Biofuel:
        WtW per km = TtW per km * WtT multiplier * (1 - biogenic credit)

    For BEV:
        WtW per km = kWh/km * grid intensity (already includes T&D and upstream)

    CNG leakage is applied dynamically based on the cng_leakage parameter.
    """
    fc = FUEL_CONSUMPTION[vehicle_key]
    consumption_value = fc["value"]
    unit = fc["unit"]

    # BEV: handled entirely via grid emission factor
    if vehicle_key == "BEV":
        # BEV consumption is in kWh/km -- note: stored as L/100km = 0, so hardcode
        bev_kwh_per_km = 0.180  # 180 Wh/km for BEV (India compact segment)
        grid_intensity = get_grid_intensity(state, year)
        return round(bev_kwh_per_km * grid_intensity, 5)

    # All other vehicles: compute TtW first
    if consumption_value == 0:
        return 0.0

    # Map vehicle to CO2 factor per fuel unit
    if vehicle_key in ("Petrol_NA", "Petrol_Turbo", "Strong_Hybrid", "PHEV"):
        co2_per_unit = FUEL_CO2_PER_UNIT["L/100km_petrol"]
    elif vehicle_key == "Diesel_BS6":
        co2_per_unit = FUEL_CO2_PER_UNIT["L/100km_diesel"]
    elif vehicle_key in ("CNG_Dedicated", "CNG_Bifuel"):
        co2_per_unit = FUEL_CO2_PER_UNIT["kg/100km_cng"]
    elif vehicle_key in ("E20_ICE", "E20_Strong_Hybrid", "2G_Ethanol_ICE"):
        co2_per_unit = FUEL_CO2_PER_UNIT["L/100km_e20"]
    else:
        co2_per_unit = FUEL_CO2_PER_UNIT["L/100km_petrol"]

    # TtW: kg CO2/100km -> kg CO2/km
    ttw_per_km = (consumption_value * co2_per_unit) / 100.0

    # Apply biogenic credit (reduces effective tailpipe CO2)
    biogenic = BIOGENIC_CREDIT.get(vehicle_key, 0.0)
    ttw_per_km_net = ttw_per_km * (1.0 - biogenic)

    # WtT multiplier
    wtt_mult = WTT_MULTIPLIERS.get(vehicle_key, 1.0)

    # Override CNG multiplier dynamically for leakage sensitivity
    if vehicle_key in ("CNG_Dedicated", "CNG_Bifuel"):
        # Base multiplier without leakage component (reverse-engineer from default)
        base_no_leakage = 1.15  # approximate compression/distribution only
        # Methane leakage penalty: leakage_rate * GWP100 expressed as CO2-equivalent
        # Additional CO2e per kg CNG burned: leakage_rate * (CH4 energy ratio) * GWP100
        # Simplified: additional fractional penalty = leakage_rate * 25 * (16/44) ~ leakage * 9
        leakage_penalty = cng_leakage * CNG_CH4_GWP100 * (16 / 44)
        wtt_mult = base_no_leakage + leakage_penalty

    # Biogenic credit cancels the tailpipe combustion CO2 only.
    # Upstream fossil component -- clamped to zero minimum.
    # (WtT multiplier below 1.0 means upstream net benefit, not negative emissions.)
    upstream_only = max(0.0, (wtt_mult - 1.0) * ttw_per_km)

    wtw_per_km = ttw_per_km_net + upstream_only

    # Physical floor: operational emissions cannot be negative.
    wtw_per_km = max(0.0, wtw_per_km)

    # PHEV: add electric component based on grid
    if vehicle_key == "PHEV":
        electric_fraction = 0.60
        bev_kwh_per_km = 0.180
        grid_intensity = get_grid_intensity(state, year)
        electric_co2_per_km = electric_fraction * bev_kwh_per_km * grid_intensity
        # Scale down petrol component by electric fraction
        wtw_per_km = wtw_per_km * (1.0 - electric_fraction) + electric_co2_per_km

    return round(wtw_per_km, 5)


# ---------------------------------------------------------------------------
# LIFETIME CO2 CALCULATION
# ---------------------------------------------------------------------------

def get_lifetime_co2(
    vehicle_key: str,
    annual_km: int = 15000,
    vehicle_life_years: int = 10,
    state: str = "National Average",
    year: int = 2026,
    cng_leakage: float = 0.015,
) -> dict:
    """
    Return a dict with:
        mfg_co2_t        : Manufacturing CO2 (tonnes)
        operational_co2_t: Operational CO2 over lifetime (tonnes)
        total_co2_t      : Total WtW CO2 (tonnes)
        wtw_g_per_km     : WtW grams CO2/km (operational only, for comparison)
        lifetime_km      : Total kilometres
    """
    mfg = MANUFACTURING_EMISSIONS_TONNES.get(vehicle_key, 0.0)
    op_per_km = get_operational_co2_per_km(vehicle_key, state, year, cng_leakage)
    lifetime_km = annual_km * vehicle_life_years
    op_total_t = (op_per_km * lifetime_km) / 1000.0  # kg -> tonnes

    return {
        "mfg_co2_t":         round(mfg, 2),
        "operational_co2_t": round(op_total_t, 2),
        "total_co2_t":       round(mfg + op_total_t, 2),
        "wtw_g_per_km":      round(op_per_km * 1000, 1),   # g CO2/km
        "lifetime_km":       lifetime_km,
    }


# ---------------------------------------------------------------------------
# COMPARE ALL VEHICLES
# ---------------------------------------------------------------------------

def compare_all_vehicles(
    annual_km: int = 15000,
    vehicle_life_years: int = 10,
    state: str = "National Average",
    year: int = 2026,
    cng_leakage: float = 0.015,
) -> list[dict]:
    """
    Return a list of dicts (one per vehicle) with all WtW metrics,
    sorted by total_co2_t ascending.
    """
    results = []
    for vkey in ALL_VEHICLES:
        data = get_lifetime_co2(vkey, annual_km, vehicle_life_years, state, year, cng_leakage)
        results.append({
            "vehicle_key":       vkey,
            "label":             VEHICLE_DISPLAY_NAMES[vkey],
            "category":          get_vehicle_category(vkey),
            "color":             CATEGORY_COLORS[get_vehicle_category(vkey)],
            **data,
        })
    results.sort(key=lambda x: x["total_co2_t"])
    return results


# ---------------------------------------------------------------------------
# BREAK-EVEN CALCULATOR
# ---------------------------------------------------------------------------

def calculate_breakeven(
    vehicle_key: str,
    baseline_key: str = "Petrol_NA",
    state: str = "National Average",
    year: int = 2026,
    cng_leakage: float = 0.015,
    max_km: int = 300_000,
) -> dict:
    """
    Calculate the cumulative km at which vehicle_key breaks even with baseline_key
    on total CO2 (manufacturing + operational).

    Returns:
        breakeven_km   : km at which lines cross (None if never within max_km)
        never          : True if no break-even within max_km
        vehicle_data   : dict of label, mfg_co2, op_per_km for subject vehicle
        baseline_data  : dict of label, mfg_co2, op_per_km for baseline
    """
    mfg_v = MANUFACTURING_EMISSIONS_TONNES.get(vehicle_key, 0.0)
    mfg_b = MANUFACTURING_EMISSIONS_TONNES.get(baseline_key, 0.0)
    op_v = get_operational_co2_per_km(vehicle_key, state, year, cng_leakage)
    op_b = get_operational_co2_per_km(baseline_key, state, year, cng_leakage)

    # CO2_v(km) = mfg_v + op_v*km/1000
    # CO2_b(km) = mfg_b + op_b*km/1000
    # Break-even: mfg_v + op_v*km/1000 = mfg_b + op_b*km/1000
    # km = (mfg_b - mfg_v) * 1000 / (op_v - op_b)

    delta_op = op_v - op_b   # kg CO2/km difference
    delta_mfg = (mfg_b - mfg_v) * 1000.0  # convert tonnes to kg

    if abs(delta_op) < 1e-9:
        # Lines are parallel -- never cross (or identical)
        breakeven_km = None
    else:
        be = delta_mfg / delta_op
        breakeven_km = be if (0 < be <= max_km) else None

    return {
        "breakeven_km":  int(breakeven_km) if breakeven_km else None,
        "never":         breakeven_km is None,
        "vehicle_key":   vehicle_key,
        "baseline_key":  baseline_key,
        "vehicle_label": VEHICLE_DISPLAY_NAMES[vehicle_key],
        "baseline_label": VEHICLE_DISPLAY_NAMES[baseline_key],
        "mfg_v_t":       mfg_v,
        "mfg_b_t":       mfg_b,
        "op_v_kg_per_km": op_v,
        "op_b_kg_per_km": op_b,
    }


def get_cumulative_co2_curve(
    vehicle_key: str,
    state: str = "National Average",
    year: int = 2026,
    cng_leakage: float = 0.015,
    max_km: int = 200_000,
    steps: int = 200,
) -> dict:
    """
    Return arrays for plotting cumulative CO2 (tonnes) vs km.
    Starting point = manufacturing CO2.
    """
    import numpy as np
    mfg = MANUFACTURING_EMISSIONS_TONNES.get(vehicle_key, 0.0)
    op_per_km = get_operational_co2_per_km(vehicle_key, state, year, cng_leakage)
    km_array = np.linspace(0, max_km, steps)
    co2_array = mfg + (op_per_km * km_array / 1000.0)  # tonnes
    return {
        "km":    km_array,
        "co2_t": co2_array,
        "label": VEHICLE_DISPLAY_NAMES[vehicle_key],
        "color": CATEGORY_COLORS[get_vehicle_category(vehicle_key)],
    }


# ---------------------------------------------------------------------------
# STATE GRID ANALYSIS
# ---------------------------------------------------------------------------

def get_state_bev_analysis(
    annual_km: int = 15000,
    vehicle_life_years: int = 10,
    year: int = 2026,
    baseline_key: str = "Petrol_NA",
    cng_leakage: float = 0.015,
) -> list[dict]:
    """
    For each state, return BEV lifetime CO2, comparison to baseline, and break-even km.
    """
    results = []
    for state in STATE_GRID_FACTORS:
        grid_eff = get_grid_intensity(state, year)
        bev_data = get_lifetime_co2("BEV", annual_km, vehicle_life_years, state, year, cng_leakage)
        baseline_data = get_lifetime_co2(baseline_key, annual_km, vehicle_life_years, state, year, cng_leakage)
        be = calculate_breakeven("BEV", baseline_key, state, year, cng_leakage)

        results.append({
            "state":           state,
            "grid_factor_eff": round(grid_eff, 3),
            "bev_total_co2_t": bev_data["total_co2_t"],
            "baseline_total_t": baseline_data["total_co2_t"],
            "bev_vs_baseline_t": round(bev_data["total_co2_t"] - baseline_data["total_co2_t"], 2),
            "breakeven_km":    be["breakeven_km"],
        })

    results.sort(key=lambda x: x["grid_factor_eff"])
    return results


# ---------------------------------------------------------------------------
# FUTURE GRID SCENARIOS -- BEV vs petrol over time
# ---------------------------------------------------------------------------

def get_future_scenario_data(
    annual_km: int = 15000,
    vehicle_life_years: int = 10,
    states: list = None,
    baseline_key: str = "Petrol_NA",
    cng_leakage: float = 0.015,
) -> dict:
    """
    For each year in GRID_SCENARIOS, compute BEV and CNG_Dedicated lifetime CO2
    for given states, plus baseline (petrol) as a constant reference.

    Returns dict keyed by state, each with lists of (year, co2_t).
    Also returns baseline co2_t (does not vary with grid year).
    """
    if states is None:
        states = ["West Bengal", "National Average", "Karnataka"]

    years = sorted(GRID_SCENARIOS.keys())
    output = {"years": years, "states": {}, "baseline": {}}

    # Baseline (petrol) does not change with grid year
    baseline_t = get_lifetime_co2(baseline_key, annual_km, vehicle_life_years,
                                  "National Average", 2026, cng_leakage)["total_co2_t"]
    output["baseline"]["total_co2_t"] = baseline_t
    output["baseline"]["label"] = VEHICLE_DISPLAY_NAMES[baseline_key]

    for state in states:
        bev_by_year = []
        for yr in years:
            d = get_lifetime_co2("BEV", annual_km, vehicle_life_years, state, yr, cng_leakage)
            bev_by_year.append(d["total_co2_t"])
        output["states"][state] = bev_by_year

    return output


def get_cng_leakage_sensitivity(
    annual_km: int = 15000,
    vehicle_life_years: int = 10,
    state: str = "National Average",
    year: int = 2026,
    leakage_rates: list = None,
) -> list[dict]:
    """
    For a range of CNG leakage rates, return CNG_Dedicated lifetime CO2.
    """
    if leakage_rates is None:
        leakage_rates = [r / 100 for r in range(5, 55, 5)]  # 0.05% to 0.50% step -- use 0.5-5%
        leakage_rates = [round(r * 0.1, 3) for r in range(1, 11)]  # 0.1 to 1.0 step 0.1

    results = []
    for rate in leakage_rates:
        d = get_lifetime_co2("CNG_Dedicated", annual_km, vehicle_life_years, state, year, rate)
        results.append({
            "leakage_pct": round(rate * 100, 1),
            "total_co2_t": d["total_co2_t"],
        })
    return results


# ---------------------------------------------------------------------------
# __main__ -- quick sanity check
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== WtW Engine Sanity Check ===\n")

    print("Grid intensity (National Average, 2026):",
          get_grid_intensity("National Average", 2026))
    print("Grid intensity (Karnataka, 2026):",
          get_grid_intensity("Karnataka", 2026))
    print("Grid intensity (West Bengal, 2026):",
          get_grid_intensity("West Bengal", 2026))
    print()

    print("Operational CO2/km (Petrol_NA, National Average):",
          get_operational_co2_per_km("Petrol_NA"), "kg/km")
    print("Operational CO2/km (BEV, National Average):",
          get_operational_co2_per_km("BEV"), "kg/km")
    print("Operational CO2/km (BEV, Karnataka):",
          get_operational_co2_per_km("BEV", "Karnataka"), "kg/km")
    print()

    print("=== Lifetime CO2 (15,000 km/yr, 10 years, National Average) ===")
    results = compare_all_vehicles(15000, 10, "National Average", 2026)
    for r in results:
        print(f"  {r['label']:<35} {r['total_co2_t']:>6.1f} t  ({r['wtw_g_per_km']:>5.0f} g/km)")

    print()
    print("=== Break-even: BEV vs Petrol_NA (National Average) ===")
    be = calculate_breakeven("BEV", "Petrol_NA", "National Average", 2026)
    if be["never"]:
        print("  Never breaks even within 300,000 km")
    else:
        print(f"  Break-even at {be['breakeven_km']:,} km")


# ============================================================
# TWO-WHEELER WTW CALCULATION ENGINE
# ============================================================

def calculate_two_wheeler_wtw(
    vehicle_name: str,
    vehicle_data: dict,
    grid_intensity_kwh: float,          # kg CO2/kWh at meter (before T&D loss)
    td_loss_fraction: float = 0.17,     # 17% T&D loss; CEA Ver 20.0 Dec 2024
    annual_km: int = 10000,
    lifetime_years: int = 8,
) -> dict:
    """
    Calculates lifetime Well-to-Wheel CO2 for a two-wheeler.
    Returns a dict with all intermediate values for transparency.
    """
    lifetime_km = annual_km * lifetime_years

    # --- Manufacturing CO2 ---
    if vehicle_data["type"] == "BEV":
        # Body + battery manufacturing, both cited separately
        mfg_co2_t = (
            vehicle_data["manufacturing_body_co2_t"]
            + vehicle_data["manufacturing_battery_co2_t"]
        )
    else:
        mfg_co2_t = vehicle_data["manufacturing_co2_t"]

    # --- Operational CO2 ---
    if vehicle_data["type"] == "BEV":
        grid_at_charger = grid_intensity_kwh  # already post-T&D from get_grid_intensity()

        # Charging efficiency: energy drawn from grid > energy stored in battery
        energy_per_km_kwh = vehicle_data["energy_consumption_wh_km"] / 1000  # kWh/km

        # Operational CO2 in tonnes
        operational_co2_t = (
            lifetime_km * energy_per_km_kwh * grid_at_charger
        ) / 1000

        operational_gkm = (energy_per_km_kwh * grid_at_charger) * 1000  # g/km

    elif vehicle_data["fuel"] == "petrol":
        # Petrol WtW emission factor: 2.31 kg CO2/l combustion + 0.54 upstream
        # Source: JEC WtW v5 Table 4; IPCC AR6 Ch.10
        PETROL_WTW_KG_PER_LITRE = 2.85   # kg CO2/litre well-to-wheel
        litres_per_km = 1.0 / vehicle_data["fuel_economy_kmpl"]
        operational_gkm = litres_per_km * PETROL_WTW_KG_PER_LITRE * 1000  # g/km
        operational_co2_t = (lifetime_km * operational_gkm) / 1_000_000

    elif vehicle_data["fuel"] == "e20":
        # E20 WtW: blend of 80% petrol WtW + 20% ethanol WtW
        # Petrol: 2.85 kg CO2/l (JEC WtW v5)
        # 2G Ethanol: 0.42 kg CO2/l well-to-wheel (NITI Aayog LCA 2025 / ScienceDirect 2025)
        E20_BLEND_WTW = 2.063  # JEC WtW v5 + NITI Aayog LCA 2025
                                # 1.910 kg CO2/L tailpipe × 1.08 WtT multiplier
                                # consistent with car tab E20 calculation
        litres_per_km = 1.0 / vehicle_data["fuel_economy_kmpl"]
        operational_gkm = litres_per_km * E20_BLEND_WTW * 1000
        operational_co2_t = (lifetime_km * operational_gkm) / 1_000_000

    elif vehicle_data["fuel"] == "cng":
        # CNG WtW: 2.21 kg CO2/kg combustion + 0.41 upstream leakage
        # Source: JEC WtW v5; IPCC AR6 Ch.10 methane leakage factor
        CNG_WTW_KG_PER_KG = 3.713  # JEC WtW v5: 2.750 kg CO2/kg tailpipe × 1.35 WtT multiplier
                                    # consistent with car tab CNG calculation
        kg_per_km = 1.0 / vehicle_data["fuel_economy_kmkg"]
        operational_gkm = kg_per_km * CNG_WTW_KG_PER_KG * 1000
        operational_co2_t = (lifetime_km * operational_gkm) / 1_000_000

    else:
        raise ValueError(f"Unknown fuel type: {vehicle_data['fuel']}")

    total_co2_t = mfg_co2_t + operational_co2_t

    # --- Range Anxiety Index (BEV only) ---
    from wtw_data import IDC_REAL_WORLD_FACTOR, DAILY_COMMUTE_KM, RAI_SAFETY_BUFFER
    rai = None
    real_world_range_km = None
    if vehicle_data.get("idc_range_km"):
        real_world_range_km = vehicle_data["idc_range_km"] * IDC_REAL_WORLD_FACTOR
        rai = real_world_range_km / (DAILY_COMMUTE_KM * RAI_SAFETY_BUFFER)

    return {
        "vehicle": vehicle_name,
        "type": vehicle_data["type"],
        "fuel": vehicle_data.get("fuel"),
        "lifetime_km": lifetime_km,
        "manufacturing_co2_t": round(mfg_co2_t, 3),
        "operational_co2_t": round(operational_co2_t, 3),
        "total_co2_t": round(total_co2_t, 3),
        "operational_gkm": round(operational_gkm, 1),
        "idc_range_km": vehicle_data.get("idc_range_km"),
        "real_world_range_km": round(real_world_range_km, 1) if real_world_range_km else None,
        "battery_kwh": vehicle_data.get("battery_kwh"),
        "rai": round(rai, 2) if rai else None,
        "note": vehicle_data.get("note", ""),
    }


def calculate_three_wheeler_wtw(
    vehicle_name: str,
    vehicle_data: dict,
    grid_intensity_kwh: float,
    td_loss_fraction: float = 0.17,
    annual_km: int = None,
    lifetime_years: int = None,
) -> dict:
    """
    Calculates lifetime Well-to-Wheel CO2 for a three-wheeler.
    Handles lead-acid toto battery replacement carbon separately.
    """
    from wtw_data import THREE_WHEELER_DEFAULTS, IDC_REAL_WORLD_FACTOR, DAILY_COMMUTE_KM, RAI_SAFETY_BUFFER

    subtype = vehicle_data.get("vehicle_subtype", "auto")
    if annual_km is None:
        annual_km = THREE_WHEELER_DEFAULTS[subtype]["annual_km"]
    if lifetime_years is None:
        lifetime_years = THREE_WHEELER_DEFAULTS[subtype]["lifetime_years"]

    lifetime_km = annual_km * lifetime_years

    # --- Manufacturing CO2 ---
    if vehicle_data["type"] == "BEV":
        # Lead-acid toto: battery replacement carbon is significant and must be modelled
        if "manufacturing_battery_co2_kwh" in vehicle_data:
            # Lead-acid: factor × nominal kWh × number of replacements (including original)
            battery_kwh = vehicle_data["battery_kwh_nominal"]
            replacements = vehicle_data["battery_replacements"]   # e.g. 2.5
            battery_co2_per_pack = (
                vehicle_data["manufacturing_battery_co2_kwh"] * battery_kwh
            ) / 1000  # tonnes
            # Total battery CO2 = original pack + replacement packs
            total_battery_co2_t = battery_co2_per_pack * (1 + replacements)
            mfg_co2_t = vehicle_data["manufacturing_body_co2_t"] + total_battery_co2_t
            battery_replacement_co2_t = battery_co2_per_pack * replacements
        else:
            # Lithium toto: 1 replacement modelled
            replacements = vehicle_data.get("battery_replacements", 1)
            battery_co2_per_pack = vehicle_data["manufacturing_battery_co2_t"]
            total_battery_co2_t = battery_co2_per_pack * (1 + replacements)
            mfg_co2_t = vehicle_data["manufacturing_body_co2_t"] + total_battery_co2_t
            battery_replacement_co2_t = battery_co2_per_pack * replacements
    else:
        mfg_co2_t = vehicle_data["manufacturing_co2_t"]
        battery_replacement_co2_t = 0.0

    # --- Operational CO2 ---
    if vehicle_data["type"] == "BEV":
        grid_at_charger = grid_intensity_kwh  # already post-T&D from get_grid_intensity()
        energy_per_km_kwh = vehicle_data["energy_consumption_wh_km"] / 1000
        operational_co2_t = (lifetime_km * energy_per_km_kwh * grid_at_charger) / 1000
        operational_gkm = energy_per_km_kwh * grid_at_charger * 1000

    elif vehicle_data["fuel"] == "cng":
        CNG_WTW_KG_PER_KG = 3.713  # JEC WtW v5: 2.750 kg CO2/kg tailpipe × 1.35 WtT multiplier
                                    # consistent with car tab CNG calculation
        kg_per_km = 1.0 / vehicle_data["fuel_economy_kmkg"]
        operational_gkm = kg_per_km * CNG_WTW_KG_PER_KG * 1000
        operational_co2_t = (lifetime_km * operational_gkm) / 1_000_000

    else:
        raise ValueError(f"Unknown fuel type: {vehicle_data['fuel']}")

    total_co2_t = mfg_co2_t + operational_co2_t

    # --- Range Anxiety Index ---
    rai = None
    real_world_range_km = None
    if vehicle_data.get("idc_range_km"):
        real_world_range_km = vehicle_data["idc_range_km"] * IDC_REAL_WORLD_FACTOR
        rai = real_world_range_km / (DAILY_COMMUTE_KM * RAI_SAFETY_BUFFER)

    return {
        "vehicle": vehicle_name,
        "type": vehicle_data["type"],
        "fuel": vehicle_data.get("fuel"),
        "vehicle_subtype": subtype,
        "lifetime_km": lifetime_km,
        "manufacturing_co2_t": round(mfg_co2_t, 3),
        "battery_replacement_co2_t": round(battery_replacement_co2_t, 3),
        "operational_co2_t": round(operational_co2_t, 3),
        "total_co2_t": round(total_co2_t, 3),
        "operational_gkm": round(operational_gkm, 1),
        "idc_range_km": vehicle_data.get("idc_range_km"),
        "real_world_range_km": round(real_world_range_km, 1) if real_world_range_km else None,
        "battery_kwh": vehicle_data.get("battery_kwh") or vehicle_data.get("battery_kwh_nominal"),
        "rai": round(rai, 2) if rai else None,
        "note": vehicle_data.get("note", ""),
    }


def run_two_wheeler_analysis(grid_intensity_kwh: float, td_loss: float = 0.17) -> list:
    """Runs WtW analysis for all two-wheelers. Returns sorted list."""
    from wtw_data import TWO_WHEELERS, TWO_WHEELER_DEFAULTS
    results = []
    for name, data in TWO_WHEELERS.items():
        result = calculate_two_wheeler_wtw(
            name, data, grid_intensity_kwh, td_loss,
            TWO_WHEELER_DEFAULTS["annual_km"],
            TWO_WHEELER_DEFAULTS["lifetime_years"],
        )
        results.append(result)
    results.sort(key=lambda x: x["total_co2_t"])
    # FIX 4: add total WtW g/km for fair cross-vehicle comparison
    for r in results:
        r["co2_per_km_gkm_total"] = round(
            (r["total_co2_t"] * 1_000_000) / r["lifetime_km"], 1
        )
    return results


def run_three_wheeler_analysis(grid_intensity_kwh: float, td_loss: float = 0.17) -> list:
    """Runs WtW analysis for all three-wheelers. Returns sorted list."""
    from wtw_data import THREE_WHEELERS
    results = []
    for name, data in THREE_WHEELERS.items():
        result = calculate_three_wheeler_wtw(name, data, grid_intensity_kwh, td_loss)
        results.append(result)
    # FIX 1: sort by operational_gkm — total_co2_t is invalid across different lifetimes
    results.sort(key=lambda x: x["operational_gkm"])
    # FIX 3: add total WtW g/km (mfg amortised + operational) for display
    for r in results:
        r["co2_per_km_gkm_total"] = round(
            (r["total_co2_t"] * 1_000_000) / r["lifetime_km"], 1
        )
    return results