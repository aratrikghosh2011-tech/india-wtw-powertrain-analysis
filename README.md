# Well-to-Wheel Carbon Analysis — India 2026

A comparative lifecycle carbon tool for passenger vehicles in the Indian market, covering eleven powertrain options from naturally aspirated petrol to second-generation ethanol and battery electric vehicles.

---

## What This Tool Does

This dashboard calculates and compares the full Well-to-Wheel (WtW) carbon footprint of passenger vehicles operating in India. It goes beyond tailpipe emissions by accounting for:

- **Manufacturing emissions** — the one-time carbon cost of building the vehicle and its battery
- **Well-to-Tank (WtT) upstream emissions** — extraction, refining, and distribution of fuel or electricity generation
- **Tank-to-Wheel (TtW) tailpipe emissions** — combustion CO₂ at the point of use
- **Biogenic carbon credits** — for ethanol blends where crop-absorbed CO₂ partially offsets combustion
- **State-level grid intensity** — BEV and PHEV emissions vary significantly across India's electricity grid
- **Future grid scenarios** — projecting how BEV carbon performance improves as India's grid decarbonises through 2050

---

## Vehicles Covered

| Vehicle Key | Display Name | Category |
|---|---|---|
| `Petrol_NA` | Petrol (Naturally Aspirated) | ICE |
| `Petrol_Turbo` | Petrol (Turbocharged) | ICE |
| `Diesel_BS6` | Diesel (BS6) | ICE |
| `CNG_Dedicated` | CNG (Dedicated) | ICE |
| `CNG_Bifuel` | CNG-Petrol (Bi-fuel) | ICE |
| `Strong_Hybrid` | Strong Hybrid (Petrol) | Hybrid |
| `E20_Strong_Hybrid` | E20 Strong Hybrid | Hybrid |
| `PHEV` | Plug-in Hybrid (PHEV) | Hybrid |
| `BEV` | Battery Electric Vehicle | Electric |
| `E20_ICE` | E20 Ethanol Blend (ICE) | Biofuel |
| `2G_Ethanol_ICE` | 2nd-Gen Ethanol (Waste-based) | Biofuel |

---

## Key Findings

- **BEV performance is highly grid-dependent.** In Karnataka (0.55 kg CO₂/kWh generation) a BEV produces substantially less lifetime CO₂ than in West Bengal (0.85 kg CO₂/kWh). On the national average grid, a BEV breaks even with a petrol car between 40,000 and 70,000 km depending on assumptions.
- **Manufacturing emissions matter most for BEVs.** At 14.5 tonnes CO₂ for a ~40 kWh battery pack, a BEV starts with a roughly 8-tonne carbon debt relative to a petrol car that it must recover through lower operational emissions.
- **2nd-generation ethanol has the lowest operational carbon of any liquid-fuel vehicle.** With a 100% biogenic credit and near-zero fossil upstream input (waste agricultural feedstock), its WtW operational emissions approach zero — the remaining carbon footprint is almost entirely in manufacturing.
- **CNG is sensitive to methane leakage.** At the assumed 1.5% leakage rate CNG outperforms petrol, but at 3% leakage (a plausible upper bound for India's pipeline network) CNG lifetime emissions can match or exceed petrol on a GWP100 basis.
- **PHEVs occupy a middle ground** that shifts considerably with driving pattern. The 60% electric fraction assumed here reflects real-world Indian usage; a predominantly city-driven PHEV will perform closer to BEV, while a highway-dominant one converges toward petrol.
- **Grid decarbonisation dramatically improves the BEV case over time.** Under the WRI India Energy Policy Simulator trajectory, the national average grid falls from 0.757 kg CO₂/kWh in 2026 to approximately 0.07 kg CO₂/kWh by 2050, effectively eliminating BEV operational emissions within a vehicle's lifetime if purchased today.

---

## Methodology

### Well-to-Wheel Framework

The tool uses a standard WtW decomposition:

```
WtW Emissions = Manufacturing + (WtT × TtW) − Biogenic Credit
```

For BEVs, the operational component is:

```
WtW Operational = kWh/km × Grid Intensity (at charger, after T&D losses)
```

Grid intensity at the charger accounts for transmission and distribution losses using a 17% midpoint loss factor (CEA Annual Report 2024), meaning the effective emission factor is the state generation factor divided by 0.83.

### State Grid Intensity

State-level grid emission factors are estimated from CEA regional data and scaled proportionally to the CEA Ver 20.0 national average (0.757 kg CO₂/kWh). Future years apply the WRI India scenario trajectory to the national average, preserving each state's ratio to the national figure.

### CNG Leakage

The default methane leakage rate is 1.5%. The WtT multiplier is calculated dynamically as:

```
WtT Multiplier = 1.15 (base) + leakage_rate × GWP100 × (16/44)
```

where GWP100 = 25 (IPCC AR6) and 16/44 converts the CH₄ mass fraction to CO₂-equivalent. This parameter is exposed as a sensitivity control in the dashboard.

### Fuel Consumption

All consumption figures reflect real-world Indian driving conditions, which are 20–30% worse than ARAI type-approval ratings. Sources include Toyota HyCross real-world data for the strong hybrid and blended figures for PHEVs assuming 60% electric operation.

### Biogenic Carbon

Biogenic credits reduce effective tailpipe CO₂ for ethanol blends. E20 receives a 20% credit (proportional to ethanol volume fraction). 2nd-generation ethanol receives a 100% credit, as agricultural waste feedstock has no net land-use change penalty.

---

## Data Sources

| Data Element | Source |
|---|---|
| National grid emission factor (0.757 kg CO₂/kWh) | CEA CO₂ Baseline Database Ver 20.0, Ministry of Power (Dec 2024) |
| T&D loss factor (17% → 0.83) | CEA Annual Report 2024 |
| Vehicle manufacturing CO₂ (ICE) | IPCC AR6 Chapter 10, 2022 |
| Battery manufacturing CO₂ (BEV, PHEV) | IEA Global EV Outlook 2022 + 2024 update |
| WtT upstream multipliers (petrol, diesel) | JEC Well-to-Wheels Report v5, European Commission (2020) |
| Ethanol LCA (E20, 2G) | NITI Aayog LCA Study / MoPNG (Aug 2025); ScienceDirect India ethanol LCA (Sep 2025) |
| Future grid scenarios | WRI India Energy Policy Simulator Working Paper (Aug 2024) |
| CH₄ GWP100 = 25 | IPCC AR6 |

---

## Project Structure

```
wtw_data.py       # All constants, emission factors, and vehicle data
wtw_engine.py     # Calculation engine — no hardcoded numbers
```

### `wtw_data.py`

Contains all numerical constants organised into seven sections:

1. State grid emission factors and T&D loss
2. Vehicle manufacturing emissions (tonnes CO₂)
3. Fuel consumption and CO₂ per unit of fuel
4. Well-to-Tank upstream multipliers
5. Biogenic carbon credits
6. Future grid decarbonisation scenarios
7. Vehicle display names, categories, and chart colours

### `wtw_engine.py`

Imports everything from `wtw_data.py` — no numbers are hardcoded. Provides the following public functions:

| Function | Description |
|---|---|
| `get_grid_intensity(state, year)` | Effective kg CO₂/kWh at the charger for a state and scenario year |
| `get_operational_co2_per_km(vehicle_key, state, year, cng_leakage)` | WtW operational CO₂ in kg/km |
| `get_lifetime_co2(vehicle_key, ...)` | Manufacturing + operational CO₂ over a vehicle's lifetime |
| `compare_all_vehicles(...)` | All vehicles ranked by total lifetime CO₂ |
| `calculate_breakeven(vehicle_key, baseline_key, ...)` | km at which subject vehicle crosses baseline on cumulative CO₂ |
| `get_cumulative_co2_curve(vehicle_key, ...)` | Arrays for plotting CO₂ vs km |
| `get_state_bev_analysis(...)` | BEV performance across all states |
| `get_future_scenario_data(...)` | BEV lifetime CO₂ by year for selected states |
| `get_cng_leakage_sensitivity(...)` | CNG lifetime CO₂ across a range of leakage rates |

---

## Limitations

State-level grid emission factors are research approximations derived from CEA regional data — the CEA does not publish official certified state-level emission intensities, so these values carry meaningful uncertainty and should not be treated as authoritative figures. The model uses midpoint estimates drawn from ranges reported in the source literature; actual values for any individual vehicle, fuel batch, or grid connection point will differ. This tool is designed for comparative analysis and directional insight, not as a substitute for a certified lifecycle assessment conducted under ISO 14040/14044. Results should be interpreted as indicative of relative performance between powertrain options rather than as precise absolute carbon predictions.

---

## Author

**Aratrik Ghosh**

Live demo: https://india-wtw-powertrain-analysis-dtpjvgrv7s6jjdsyj3nwsi.streamlit.app

---

*Built with Python, Streamlit, and Plotly. Data from CEA, IPCC AR6, IEA, NITI Aayog, JEC, and WRI India.*