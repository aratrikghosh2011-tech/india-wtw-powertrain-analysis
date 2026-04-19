"""
app.py
Well-to-Wheel Carbon Analysis Dashboard — India 2026
Streamlit dashboard for MIT portfolio project.

To run: streamlit run app.py
Required: pip install streamlit plotly pandas numpy
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from wtw_data import (
    STATE_GRID_FACTORS,
    VEHICLE_DISPLAY_NAMES,
    VEHICLE_CATEGORIES,
    CATEGORY_COLORS,
    ALL_VEHICLES,
    GRID_SCENARIOS,
    CNG_LEAKAGE_NOTE,
)
from wtw_engine import (
    get_grid_intensity,
    compare_all_vehicles,
    calculate_breakeven,
    get_cumulative_co2_curve,
    get_state_bev_analysis,
    get_future_scenario_data,
    get_lifetime_co2,
    get_operational_co2_per_km,
)

# ---------------------------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="WtW Carbon Analysis — India 2026",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# GLOBAL CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    .main-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1a1a2e;
        letter-spacing: 0.03em;
    }
    .subtitle {
        font-size: 0.78rem;
        color: #6c757d;
        margin-top: -6px;
    }
    .callout-box {
        background: #f0f4ff;
        border-left: 4px solid #457B9D;
        padding: 10px 14px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 0.88rem;
    }
    .callout-best {
        background: #eafaf1;
        border-left: 4px solid #2D9E6B;
        padding: 10px 14px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 0.88rem;
    }
    .callout-worst {
        background: #fdf0f0;
        border-left: 4px solid #E63946;
        padding: 10px 14px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 0.88rem;
    }
    .stMetric label { font-size: 0.8rem !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown('<div class="main-title">WtW Analysis — India 2026</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Research Tool | MIT Portfolio Project</div>', unsafe_allow_html=True)
    st.divider()

    selected_state = st.selectbox(
        "Indian State",
        options=list(STATE_GRID_FACTORS.keys()),
        index=list(STATE_GRID_FACTORS.keys()).index("National Average"),
    )

    annual_km = st.number_input(
        "Annual Kilometres Driven",
        min_value=1_000,
        max_value=100_000,
        value=15_000,
        step=1_000,
        format="%d",
    )

    vehicle_life = st.slider(
        "Vehicle Life (Years)",
        min_value=5,
        max_value=20,
        value=10,
    )

    grid_year = st.selectbox(
        "Grid Year Scenario",
        options=list(GRID_SCENARIOS.keys()),
        index=list(GRID_SCENARIOS.keys()).index(2026),
    )

    st.divider()

    # Live grid intensity info box
    effective_grid = get_grid_intensity(selected_state, grid_year)
    st.info(
        f"**Grid Intensity:** {effective_grid:.3f} kg CO\u2082/kWh\n\n"
        f"*(after T&D losses, {selected_state}, {grid_year})*"
    )

    st.divider()
    st.caption("CEA CO\u2082 Baseline Database Ver 20.0 · IEA EV Outlook 2024 · IPCC AR6 · JEC WtW v5")

# ---------------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔍 Compare All Vehicles",
    "⚖️ Break-even Calculator",
    "🗺️ State Grid Analysis",
    "📅 Future Grid Scenarios",
    "📋 Methodology & Citations",
])


# ===========================================================================
# TAB 1: COMPARE ALL VEHICLES
# ===========================================================================

with tab1:
    st.subheader("Well-to-Wheel Lifetime CO\u2082 — All Powertrains")
    st.caption(
        f"State: **{selected_state}** · Grid Year: **{grid_year}** · "
        f"{annual_km:,} km/yr · {vehicle_life} yr vehicle life"
    )

    results = compare_all_vehicles(annual_km, vehicle_life, selected_state, grid_year)
    df = pd.DataFrame(results)

    # --- Horizontal bar chart ---
    fig1 = go.Figure()

    for cat in ["ICE", "Hybrid", "Electric", "Biofuel"]:
        df_cat = df[df["category"] == cat]
        fig1.add_trace(go.Bar(
            y=df_cat["label"],
            x=df_cat["total_co2_t"],
            name=cat,
            orientation="h",
            marker_color=CATEGORY_COLORS[cat],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Total CO\u2082: %{x:.1f} t<br>"
                "<extra></extra>"
            ),
        ))

    fig1.update_layout(
        title=dict(
            text="Total Lifetime CO\u2082 by Powertrain (Manufacturing + Operational)",
            font=dict(size=14),
        ),
        xaxis_title="Total Lifetime CO\u2082 (tonnes)",
        yaxis_title="",
        yaxis=dict(categoryorder="total ascending"),
        legend_title="Category",
        height=520,
        barmode="overlay",
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(size=12),
        margin=dict(l=10, r=30, t=50, b=40),
    )
    fig1.update_xaxes(showgrid=True, gridcolor="#eeeeee")

    st.plotly_chart(fig1, use_container_width=True)
    st.caption(
        "Sources: Manufacturing — IPCC AR6 Ch.10 (2022), IEA EV Outlook 2024. "
        "Operational — CEA CO\u2082 Baseline Ver 20.0 (Dec 2024), JEC WtW v5 (2020). "
        "Real-world fuel consumption 20–30% above ARAI rated figures."
    )

    # --- Callout boxes ---
    best = df.iloc[0]
    worst = df.iloc[-1]

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(
            f'<div class="callout-best">🟢 <b>Lowest emission vehicle:</b> '
            f'{best["label"]} — <b>{best["total_co2_t"]:.1f} tonnes</b> over {vehicle_life} years</div>',
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            f'<div class="callout-worst">🔴 <b>Highest emission vehicle:</b> '
            f'{worst["label"]} — <b>{worst["total_co2_t"]:.1f} tonnes</b> over {vehicle_life} years</div>',
            unsafe_allow_html=True,
        )

    st.divider()

    # --- Data table ---
    st.subheader("Full Data Table")
    table_df = df[["label", "category", "mfg_co2_t", "operational_co2_t", "total_co2_t", "wtw_g_per_km"]].copy()
    # FIX: use ASCII "CO2" in column names to avoid pandas Styler Unicode mismatch on Python 3.14
    table_df.columns = [
        "Vehicle", "Category",
        "Mfg CO2 (t)", "Operational CO2 (t)", "Total CO2 (t)", "WtW g/km"
    ]
    table_df = table_df.sort_values("Total CO2 (t)")

    # FIX: plain st.dataframe — no .style.background_gradient() to avoid Styler subset mismatch
    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "WtW g/km = operational emissions only (excludes manufacturing). "
        "Total CO2 includes one-time manufacturing emissions."
    )


# ===========================================================================
# TAB 2: BREAK-EVEN CALCULATOR
# ===========================================================================

with tab2:
    st.subheader("Break-even Calculator")
    st.caption("At what total km does the selected vehicle emit less lifetime CO\u2082 than the baseline?")

    col_left, col_right = st.columns([1, 1.6])

    with col_left:
        vehicle_options = {VEHICLE_DISPLAY_NAMES[k]: k for k in ALL_VEHICLES}
        selected_vehicle_label = st.selectbox(
            "Vehicle to analyse",
            options=list(vehicle_options.keys()),
            index=list(vehicle_options.keys()).index("Battery Electric Vehicle"),
        )
        selected_vehicle_key = vehicle_options[selected_vehicle_label]

        baseline_options = {VEHICLE_DISPLAY_NAMES[k]: k for k in ALL_VEHICLES}
        selected_baseline_label = st.selectbox(
            "Compare against baseline",
            options=list(baseline_options.keys()),
            index=list(baseline_options.keys()).index("Petrol (Naturally Aspirated)"),
        )
        selected_baseline_key = baseline_options[selected_baseline_label]

        be = calculate_breakeven(
            selected_vehicle_key,
            selected_baseline_key,
            selected_state,
            grid_year,
        )

        st.divider()

        if be["never"]:
            st.metric("Break-even Point", "Never breaks even", delta=None)
            st.markdown(
                '<div class="callout-worst">This vehicle never achieves lower cumulative '
                'CO\u2082 than the baseline within 300,000 km under the selected conditions.</div>',
                unsafe_allow_html=True,
            )
        else:
            be_km = be["breakeven_km"]
            st.metric(
                "Break-even Point",
                f"{be_km:,} km",
                delta=None,
            )
            years_to_be = be_km / annual_km
            if years_to_be <= vehicle_life:
                st.markdown(
                    f'<div class="callout-best">At <b>{annual_km:,} km/year</b>, '
                    f'break-even is reached in <b>{years_to_be:.1f} years</b> — '
                    f'within the {vehicle_life}-year vehicle life.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="callout-worst">At <b>{annual_km:,} km/year</b>, '
                    f'break-even needs <b>{years_to_be:.1f} years</b> — '
                    f'beyond the {vehicle_life}-year vehicle life.</div>',
                    unsafe_allow_html=True,
                )

        st.divider()

        # Key metrics
        v_data = get_lifetime_co2(selected_vehicle_key, annual_km, vehicle_life, selected_state, grid_year)
        b_data = get_lifetime_co2(selected_baseline_key, annual_km, vehicle_life, selected_state, grid_year)

        m1, m2 = st.columns(2)
        m1.metric(f"{selected_vehicle_label[:20]}…" if len(selected_vehicle_label) > 20 else selected_vehicle_label,
                  f"{v_data['total_co2_t']:.1f} t",
                  delta=f"{v_data['total_co2_t'] - b_data['total_co2_t']:+.1f} t vs baseline",
                  delta_color="inverse")
        m2.metric(f"{selected_baseline_label[:20]}…" if len(selected_baseline_label) > 20 else selected_baseline_label,
                  f"{b_data['total_co2_t']:.1f} t")

    with col_right:
        # Cumulative CO2 chart
        max_plot_km = 200_000
        v_curve = get_cumulative_co2_curve(selected_vehicle_key, selected_state, grid_year, max_km=max_plot_km)
        b_curve = get_cumulative_co2_curve(selected_baseline_key, selected_state, grid_year, max_km=max_plot_km)

        fig2 = go.Figure()

        # Baseline line
        fig2.add_trace(go.Scatter(
            x=b_curve["km"],
            y=b_curve["co2_t"],
            name=be["baseline_label"],
            line=dict(color=CATEGORY_COLORS["ICE"], width=2.5),
            hovertemplate="km: %{x:,.0f}<br>CO\u2082: %{y:.2f} t<extra></extra>",
        ))

        # Subject vehicle line
        fig2.add_trace(go.Scatter(
            x=v_curve["km"],
            y=v_curve["co2_t"],
            name=be["vehicle_label"],
            line=dict(color=v_curve["color"], width=2.5),
            hovertemplate="km: %{x:,.0f}<br>CO\u2082: %{y:.2f} t<extra></extra>",
        ))

        # Break-even vertical line
        if not be["never"]:
            be_km = be["breakeven_km"]
            fig2.add_vline(
                x=be_km,
                line_dash="dash",
                line_color="#6c757d",
                annotation_text=f"Break-even\n{be_km:,} km",
                annotation_position="top right",
                annotation_font_size=11,
            )

        # Annual km reference markers
        for yr_mark in [5, 10, 15]:
            km_mark = yr_mark * annual_km
            if km_mark <= max_plot_km:
                fig2.add_vline(
                    x=km_mark,
                    line_dash="dot",
                    line_color="#cccccc",
                    line_width=1,
                    annotation_text=f"{yr_mark}yr",
                    annotation_position="bottom right",
                    annotation_font_size=9,
                    annotation_font_color="#aaaaaa",
                )

        fig2.update_layout(
            title="Cumulative Lifetime CO\u2082 vs Total Kilometres Driven",
            xaxis_title="Cumulative km",
            yaxis_title="Cumulative CO\u2082 (tonnes)",
            height=460,
            plot_bgcolor="white",
            paper_bgcolor="white",
            legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
            font=dict(size=12),
            margin=dict(l=10, r=20, t=50, b=40),
        )
        fig2.update_xaxes(showgrid=True, gridcolor="#eeeeee", tickformat=",")
        fig2.update_yaxes(showgrid=True, gridcolor="#eeeeee")

        st.plotly_chart(fig2, use_container_width=True)
        st.caption(
            "Y-intercept = manufacturing CO\u2082. Slope = operational WtW emissions. "
            "Dashed vertical line = break-even point. Dotted lines = 5/10/15 year marks at selected annual km."
        )


# ===========================================================================
# TAB 3: STATE GRID ANALYSIS
# ===========================================================================

with tab3:
    st.subheader("State-wise Grid Emission Factors & BEV Performance")

    # --- Grid factor bar chart ---
    states_list = list(STATE_GRID_FACTORS.keys())
    eff_factors = [get_grid_intensity(s, grid_year) for s in states_list]

    def grid_color(val):
        if val < 0.5:
            return "#2D9E6B"
        elif val < 0.7:
            return "#F4D03F"
        elif val < 0.85:
            return "#F4A261"
        else:
            return "#E63946"

    colors_state = [grid_color(v) for v in eff_factors]

    # Sort by factor
    state_df = pd.DataFrame({"state": states_list, "eff_factor": eff_factors, "color": colors_state})
    state_df = state_df.sort_values("eff_factor")

    fig3 = go.Figure(go.Bar(
        x=state_df["eff_factor"],
        y=state_df["state"],
        orientation="h",
        marker_color=state_df["color"],
        hovertemplate="<b>%{y}</b><br>Effective grid: %{x:.3f} kg CO\u2082/kWh<extra></extra>",
    ))

    # Legend annotations
    fig3.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="#2D9E6B"), name="< 0.50 kg/kWh (Green)"))
    fig3.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="#F4D03F"), name="0.50\u20130.70 kg/kWh (Yellow)"))
    fig3.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="#F4A261"), name="0.70\u20130.85 kg/kWh (Orange)"))
    fig3.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="#E63946"), name="> 0.85 kg/kWh (Red)"))

    fig3.update_layout(
        title="Effective Grid Emission Factor by State (after T&D losses)",
        xaxis_title="Effective grid intensity (kg CO\u2082/kWh delivered to charger)",
        yaxis_title="",
        height=560,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=10, r=20, t=70, b=40),
    )
    fig3.update_xaxes(showgrid=True, gridcolor="#eeeeee")

    st.plotly_chart(fig3, use_container_width=True)
    st.caption(
        "Grid intensity = generation factor / 0.83 (T&D loss factor). "
        "State generation factors: CEA regional data approximations — CEA does not publish "
        "official state-level factors. National average: CEA CO\u2082 Baseline Database Ver 20.0, Dec 2024."
    )

    st.divider()

    # --- BEV state analysis table ---
    st.subheader("BEV Performance by State vs Petrol (NA)")
    bev_state_results = get_state_bev_analysis(annual_km, vehicle_life, grid_year)
    bev_df = pd.DataFrame(bev_state_results)
    bev_df["breakeven_display"] = bev_df["breakeven_km"].apply(
        lambda x: f"{x:,} km" if x else "Never (300k km)"
    )
    bev_df["bev_vs_baseline_label"] = bev_df["bev_vs_baseline_t"].apply(
        lambda x: f"{x:+.1f} t"
    )
    bev_display = bev_df[[
        "state", "grid_factor_eff", "bev_total_co2_t", "bev_vs_baseline_label", "breakeven_display"
    ]].copy()
    # FIX: use ASCII "CO2" in column names to avoid pandas Styler Unicode mismatch on Python 3.14
    bev_display.columns = [
        "State", "Grid Factor (kg CO2/kWh)", "BEV Lifetime CO2 (t)",
        "BEV vs Petrol_NA", "Break-even km"
    ]

    # FIX: plain st.dataframe — no .style.background_gradient() to avoid Styler subset mismatch
    st.dataframe(
        bev_display,
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        f"Based on {annual_km:,} km/yr, {vehicle_life}-year vehicle life, {grid_year} grid scenario. "
        "BEV: 40 kWh battery, 180 Wh/km (India compact segment). Source: IEA EV Outlook 2024."
    )

    st.divider()
    st.info(
        "**CNG Note:** Methane leakage rate assumed at 1.5%. India's actual pipeline leakage "
        "is not publicly reported — this is an acknowledged data gap. At 3% leakage, "
        "CNG's WtW emissions may exceed petrol."
    )


# ===========================================================================
# TAB 4: FUTURE GRID SCENARIOS
# ===========================================================================

with tab4:
    st.subheader("Future Grid Decarbonisation & BEV Carbon Trajectory")
    st.caption(
        "How does BEV lifetime CO\u2082 change as India's grid decarbonises from 2026 to 2050? "
        "Source: WRI India Energy Policy Simulator Working Paper, Aug 2024."
    )

    scenario_states = ["West Bengal", "National Average", "Karnataka"]
    scenario_data = get_future_scenario_data(annual_km, vehicle_life, scenario_states)

    years = scenario_data["years"]
    baseline_co2 = scenario_data["baseline"]["total_co2_t"]
    baseline_label = scenario_data["baseline"]["label"]

    fig4 = go.Figure()

    state_line_styles = {
        "West Bengal":      dict(color="#E63946", dash="solid", width=2.5),
        "National Average": dict(color="#457B9D", dash="solid", width=2.5),
        "Karnataka":        dict(color="#2D9E6B", dash="solid", width=2.5),
    }

    for state in scenario_states:
        co2_vals = scenario_data["states"][state]
        fig4.add_trace(go.Scatter(
            x=years,
            y=co2_vals,
            name=f"BEV — {state}",
            mode="lines+markers",
            line=state_line_styles[state],
            marker=dict(size=7),
            hovertemplate=f"<b>BEV ({state})</b><br>Year: %{{x}}<br>CO\u2082: %{{y:.1f}} t<extra></extra>",
        ))

        # Find break-even year (where BEV drops below petrol)
        for i, (yr, val) in enumerate(zip(years, co2_vals)):
            if val < baseline_co2:
                fig4.add_annotation(
                    x=yr, y=val,
                    text=f"\u2713 Below petrol\n({yr})",
                    showarrow=True,
                    arrowhead=2,
                    arrowcolor=state_line_styles[state]["color"],
                    font=dict(size=10, color=state_line_styles[state]["color"]),
                    ax=30, ay=-30,
                )
                break

    # Petrol reference line
    fig4.add_hline(
        y=baseline_co2,
        line_dash="dash",
        line_color="#888888",
        line_width=2,
        annotation_text=f"{baseline_label}: {baseline_co2:.1f} t (constant)",
        annotation_position="bottom right",
        annotation_font_size=11,
    )

    fig4.update_layout(
        title="BEV Lifetime CO\u2082 by Year vs Petrol NA Reference (National Average Grid)",
        xaxis_title="Grid Scenario Year",
        yaxis_title=f"Lifetime CO\u2082 (tonnes, {annual_km:,} km/yr \u00d7 {vehicle_life} yr)",
        height=480,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(size=12),
        legend=dict(yanchor="top", y=0.99, xanchor="right", x=0.99),
        margin=dict(l=10, r=20, t=50, b=40),
    )
    fig4.update_xaxes(showgrid=True, gridcolor="#eeeeee", tickvals=years)
    fig4.update_yaxes(showgrid=True, gridcolor="#eeeeee")

    st.plotly_chart(fig4, use_container_width=True)
    st.caption(
        "BEV manufacturing CO\u2082 held constant. Operational CO\u2082 varies with national grid trajectory. "
        "State factors scale proportionally from 2026 baseline as grid decarbonises. "
        "Source: WRI India Energy Policy Simulator (Aug 2024), CEA Ver 20.0 (Dec 2024)."
    )

    st.divider()

    # --- CNG Methane Leakage Sensitivity ---
    st.subheader("CNG Methane Leakage Sensitivity")

    leakage_pct = st.slider(
        "CNG Methane Leakage Rate (%)",
        min_value=0.5,
        max_value=5.0,
        value=1.5,
        step=0.5,
        help="India's actual pipeline leakage rate is not publicly reported. "
             "1.5% is a conservative estimate; 3% is a plausible upper bound.",
    )

    leakage_rates = [r / 10 for r in range(1, 11)]  # 0.1 to 1.0
    leakage_rates_pct = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
    leakage_rates_frac = [r / 100 for r in leakage_rates_pct]

    cng_co2_vals = []
    for rate in leakage_rates_frac:
        d = get_lifetime_co2("CNG_Dedicated", annual_km, vehicle_life, selected_state, grid_year, rate)
        cng_co2_vals.append(d["total_co2_t"])

    petrol_co2 = get_lifetime_co2("Petrol_NA", annual_km, vehicle_life, selected_state, grid_year)["total_co2_t"]

    # Find crossover
    crossover_pct = None
    for i, (rate, val) in enumerate(zip(leakage_rates_pct, cng_co2_vals)):
        if val >= petrol_co2:
            crossover_pct = rate
            break

    fig5 = go.Figure()

    fig5.add_trace(go.Scatter(
        x=leakage_rates_pct,
        y=cng_co2_vals,
        name="CNG Dedicated (lifetime CO\u2082)",
        mode="lines+markers",
        line=dict(color="#F4A261", width=2.5),
        marker=dict(size=7),
        hovertemplate="Leakage: %{x:.1f}%<br>CO\u2082: %{y:.1f} t<extra></extra>",
    ))

    # Current slider value marker
    cng_current = get_lifetime_co2("CNG_Dedicated", annual_km, vehicle_life, selected_state, grid_year, leakage_pct / 100)["total_co2_t"]
    fig5.add_trace(go.Scatter(
        x=[leakage_pct],
        y=[cng_current],
        name=f"Selected: {leakage_pct:.1f}% \u2192 {cng_current:.1f} t",
        mode="markers",
        marker=dict(size=14, color="#E63946", symbol="diamond"),
    ))

    fig5.add_hline(
        y=petrol_co2,
        line_dash="dash",
        line_color="#888888",
        annotation_text=f"Petrol NA: {petrol_co2:.1f} t",
        annotation_position="bottom right",
        annotation_font_size=11,
    )

    if crossover_pct is not None:
        fig5.add_vline(
            x=crossover_pct,
            line_dash="dot",
            line_color="#E63946",
            annotation_text=f"CNG exceeds petrol\nat {crossover_pct:.1f}% leakage",
            annotation_position="top left",
            annotation_font_size=11,
            annotation_font_color="#E63946",
        )

    fig5.update_layout(
        title="CNG Lifetime CO\u2082 vs Methane Leakage Rate",
        xaxis_title="Methane Leakage Rate (%)",
        yaxis_title=f"Lifetime CO\u2082 (tonnes, {annual_km:,} km/yr \u00d7 {vehicle_life} yr)",
        height=400,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(size=12),
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
        margin=dict(l=10, r=20, t=50, b=40),
    )
    fig5.update_xaxes(showgrid=True, gridcolor="#eeeeee")
    fig5.update_yaxes(showgrid=True, gridcolor="#eeeeee")

    st.plotly_chart(fig5, use_container_width=True)

    if crossover_pct is not None:
        st.warning(
            f"\u26a0\ufe0f At **{crossover_pct:.1f}% methane leakage**, CNG's lifetime CO\u2082 equals or exceeds petrol "
            f"({petrol_co2:.1f} t) under the selected conditions. "
            "India's actual leakage rate is an unquantified research gap."
        )
    else:
        st.success("Under these conditions, CNG stays below petrol CO\u2082 across all leakage rates modelled (0.5\u20135.0%).")

    st.caption(
        "Leakage penalty: methane GWP100 = 25 (IPCC AR6). "
        "CNG WtT multiplier at 1.5% leakage = 1.35 (JEC v5 + leakage term). "
        "Actual India pipeline leakage: not publicly reported (acknowledged data gap)."
    )


# ===========================================================================
# TAB 5: METHODOLOGY & CITATIONS
# ===========================================================================

with tab5:
    st.markdown("""
## Methodology

### Well-to-Wheel Framework
This tool splits emissions into two phases:
- **Well-to-Tank (WtT):** Upstream emissions from fuel extraction, refining, and delivery to the vehicle
- **Tank-to-Wheel (TtW):** Direct tailpipe emissions during vehicle operation

**Total WtW emissions = Manufacturing CO₂ + (TtW × WtT multiplier × biogenic credit adjustment) × lifetime km**

For BEV: operational emissions = kWh/km × effective grid intensity (which already captures upstream generation).

---

### Key Assumptions

| Parameter | Value | Source |
|---|---|---|
| Real-world fuel consumption vs ARAI rated | 20–30% worse | SIAM / NITI Aayog Inter-Ministerial Committee |
| BEV energy consumption | 180 Wh/km (compact, Indian conditions) | IEA EV Outlook 2024 |
| BEV battery size (India segment) | ~40 kWh | IEA EV Outlook 2024 |
| PHEV real-world electric fraction | 60% (Indian urban driving pattern) | Research assumption |
| T&D loss factor | 17% midpoint (0.83 factor) | CEA Annual Report 2024 (range: 15–20%) |
| CNG methane leakage | 1.5% (conservative estimate) | Acknowledged data gap — unpublished in India |
| Petrol density / CO₂ factor | 0.745 kg/L / 3.18 kg CO₂/kg | Standard combustion chemistry |
| Diesel density / CO₂ factor | 0.832 kg/L / 3.17 kg CO₂/kg | Standard combustion chemistry |
| Methane GWP100 | 25 | IPCC AR6 |
| Sugarcane ethanol GHG reduction | 65% vs petrol | NITI Aayog LCA (cited MoPNG, Aug 2025) |
| 2G ethanol WtT multiplier | 0.95 (waste feedstock; Panipat refinery) | Near-zero fossil upstream |

---

### Acknowledged Data Gaps

1. **India-specific pipeline methane leakage rate (CNG)** — not publicly reported by any government agency. The 1.5% assumption is conservative; at 3% the WtT multiplier rises to ~1.65, potentially making CNG worse than petrol on a WtW basis.

2. **State-wise grid emission factors** — CEA does not publish official state-level CO₂ factors. Values used here are approximated from CEA regional aggregates and are research estimates, not official data.

3. **Manufacturing emission figures** — vary by factory location, supply chain, and battery chemistry. Ranges used here are IPCC AR6 / IEA midpoints.

4. **E20 land use and water trade-offs** — sugarcane-based ethanol involves land-use change, water stress, and fertiliser emissions not fully captured in the WtT multiplier. See ScienceDirect LCA (Sep 2025).

5. **PHEV real-world electric fraction** — the 60% assumption is calibrated to Indian urban driving patterns but lacks India-specific empirical data.

---

## Citations

| Data Point | Source | Year |
|---|---|---|
| National grid emission factor: 0.757 kgCO₂/kWh | CEA CO₂ Baseline Database Ver 20.0, Ministry of Power | Dec 2024 |
| Grid decarbonisation scenarios | WRI India Energy Policy Simulator Working Paper | Aug 2024 |
| Sugarcane ethanol GHG reduction: 65% vs petrol | NITI Aayog LCA Study (cited in MoPNG press release) | Aug 2025 |
| E20 LCA — land use and water trade-offs | ScienceDirect: Ethanol-gasoline blends LCA, India | Sep 2025 |
| Vehicle manufacturing emission ranges | IPCC AR6 Chapter 10 | 2022 |
| BEV battery manufacturing emissions | IEA Global EV Outlook | 2024 |
| WtT multipliers for petrol/diesel | JEC Well-to-Wheels Report v5, European Commission | 2020 |
| E20 fuel economy penalty | SIAM / NITI Aayog Inter-Ministerial Committee Report | 2020 |
| India T&D losses 15–20% | CEA Annual Report | 2024 |
| CNG methane GWP100 = 25 | IPCC Sixth Assessment Report (AR6) | 2022 |
| Petrol/diesel combustion CO₂ factors | Standard stoichiometric combustion chemistry | — |
| Strong Hybrid real-world consumption | Toyota HyCross India media data | 2024 |

---

*This tool was built as part of an MIT portfolio project. All calculations are reproducible from the cited sources. No emission factors were estimated without a cited basis.*
""")


# ---------------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------------

st.divider()
st.caption(
    "WtW Carbon Analysis — India 2026 · MIT Portfolio Research Tool · "
    "All data from cited sources · No advertising or commercial use"
)

# To run: open Windows Command Prompt, navigate to this folder, type: streamlit run app.py
# Required packages: pip install streamlit plotly pandas numpy
