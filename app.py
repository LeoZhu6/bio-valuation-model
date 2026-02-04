import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- 1. Page Configuration & Style ---
st.set_page_config(
    page_title="BioStruct Pro: Advanced Valuation",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional Color Palette (Investment Bank Style)
COLOR_PRIMARY = "#2C3E50"
COLOR_ACCENT = "#3498DB"
COLOR_SUCCESS = "#27AE60"
COLOR_DANGER = "#E74C3C"
COLOR_BG = "#ECF0F1"

st.markdown(f"""
<style>
    .main-header {{
        font-family: 'Helvetica Neue', sans-serif;
        font-weight: 700;
        color: {COLOR_PRIMARY};
        text-align: center;
        padding-bottom: 20px;
    }}
    .metric-card {{
        background-color: white;
        border-left: 5px solid {COLOR_ACCENT};
        padding: 15px;
        border-radius: 5px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 10px;
    }}
    .stTabs [data-baseweb="tab"] {{
        height: 50px;
        white-space: pre-wrap;
        background-color: white;
        border-radius: 5px;
        color: {COLOR_PRIMARY};
        font-weight: 600;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {COLOR_ACCENT};
        color: white;
    }}
</style>
""", unsafe_allow_html=True)

# --- 2. Helper Functions ---
def calculate_npv(rate, values):
    """
    Manual NPV calculation to avoid dependency on numpy_financial
    Formula: sum(values / (1 + rate)**t)
    """
    values = np.array(values)
    times = np.arange(len(values))
    return np.sum(values / ((1 + rate) ** times))

def get_industry_benchmarks(area):
    # Data Source: Wong et al. (2019) Biostatistics (approximate illustrative values)
    benchmarks = {
        "General (Avg)": (0.63, 0.31, 0.58, 0.85),
        "Oncology (肿瘤)": (0.60, 0.25, 0.40, 0.82),
        "Cardiovascular (心血管)": (0.59, 0.23, 0.56, 0.83),
        "Infectious Disease (传染病)": (0.68, 0.43, 0.73, 0.90),
        "Rare Disease (罕见病)": (0.75, 0.45, 0.65, 0.90)
    }
    return benchmarks.get(area, benchmarks["General (Avg)"])

# --- 3. Sidebar Inputs ---
with st.sidebar:
    st.markdown("## 🧬 Model Settings")
    
    # A. Therapeutic Area Selection
    st.markdown("### 1. Therapeutic Area")
    thera_area = st.selectbox(
        "Select Indication:", 
        ["General (Avg)", "Oncology (肿瘤)", "Cardiovascular (心血管)", "Infectious Disease (传染病)", "Rare Disease (罕见病)"]
    )
    def_p1, def_p2, def_p3, def_app = get_industry_benchmarks(thera_area)
    
    # B. Probability of Success (LOA)
    with st.expander("Probability of Success (LOA)", expanded=True):
        p1 = st.slider("Phase I", 0.0, 1.0, def_p1, 0.01)
        p2 = st.slider("Phase II", 0.0, 1.0, def_p2, 0.01)
        p3 = st.slider("Phase III", 0.0, 1.0, def_p3, 0.01)
        p_app = st.slider("NDA/BLA Approval", 0.0, 1.0, def_app, 0.01)
        
        cum_loa = p1 * p2 * p3 * p_app
        st.caption(f"**Cumulative LOA:** {cum_loa:.1%}")

    # C. Financial Assumptions
    with st.expander("Financial Assumptions", expanded=False):
        discount_rate = st.number_input("WACC (%)", value=11.5, step=0.5) / 100
        patent_years = st.number_input("Exclusivity Period (Years)", value=12)
        tax_rate = st.number_input("Tax Rate (%)", value=21.0) / 100

    # D. Costs & Timeline
    with st.expander("R&D Costs & Timeline", expanded=False):
        c1 = st.number_input("Phase 1 Cost ($M)", value=15)
        c2 = st.number_input("Phase 2 Cost ($M)", value=45)
        c3 = st.number_input("Phase 3 Cost ($M)", value=150)
        c_launch = st.number_input("Launch Cost ($M)", value=80)

# --- 4. Main Content ---
st.markdown('<h1 class="main-header">BioStruct Pro: rNPV Valuation Engine</h1>', unsafe_allow_html=True)

# Create Tabs
tab1, tab2, tab3 = st.tabs(["📊 Valuation Dashboard", "💊 Market Epidemiology", "🌪️ Sensitivity Analysis"])

# --- TAB 2: Market Epidemiology (Bottom-up) ---
with tab2:
    st.subheader("Bottom-up Peak Sales Estimation")
    col_m1, col_m2 = st.columns(2)
    
    with col_m1:
        target_pop = st.number_input("Target Patient Population (Thousands)", value=500) * 1000
        penetration = st.slider("Peak Market Penetration (%)", 1, 100, 15) / 100
        annual_price = st.number_input("Annual Treatment Price ($)", value=15000)
        compliance = st.slider("Compliance/Adherence Rate (%)", 50, 100, 80) / 100
    
    with col_m2:
        st.markdown("### Calculated Peak Sales")
        calc_peak_sales = (target_pop * penetration * annual_price * compliance) / 1_000_000
        st.metric("Estimated Peak Sales ($M)", f"${calc_peak_sales:,.1f} M")
        
        st.info("""
        **Formula:**
        $$
        Peak \ Sales = Pop \\times Penetration \\times Price \\times Compliance
        $$
        """)
        
        # ---------- Improved Revenue Ramp-up Curve ----------
        years = np.arange(1, int(patent_years) + 1)
        ramp_curve = np.minimum(1.0, years * 0.25) 
        revenue_curve = calc_peak_sales * ramp_curve

        fig_ramp = go.Figure()
        fig_ramp.add_trace(go.Scatter(
            x=years,
            y=revenue_curve,
            mode="lines+markers",
            line=dict(color=COLOR_ACCENT, width=3),
            name="Annual Revenue"
        ))

        # Peak sales reference line
        fig_ramp.add_hline(
            y=calc_peak_sales,
            line_dash="dash",
            line_color="gray",
            annotation_text=f"Peak Sales ≈ ${calc_peak_sales:,.1f}M",
            annotation_position="top right"
        )

        fig_ramp.update_layout(
            title=dict(
                text="Revenue Ramp-up After Launch",
                x=0.02,
                xanchor="left",
                font=dict(size=16, color=COLOR_PRIMARY)
            ),
            xaxis=dict(
                title="Years Post Launch",
                tickmode="linear",
                tick0=1,
                dtick=1,
                showline=True,
                linecolor="black"
            ),
            yaxis=dict(
                title="Annual Revenue ($M)",
                showline=True,
                linecolor="black"
            ),
            plot_bgcolor="white",
            height=350,
            margin=dict(l=40, r=20, t=60, b=40)
        )

        st.plotly_chart(fig_ramp, use_container_width=True)

# --- Global Variable for Peak Sales (linked to Tab 2) ---
peak_sales = calc_peak_sales

# --- Logic: Monte Carlo Engine ---
def run_monte_carlo(n_sims=2000):
    npvs = []
    success_flags = []
    
    for _ in range(n_sims):
        # Year 0: P1; Year 2: P2; Year 5: P3; Year 8: Launch
        cash_flows = np.zeros(25)  # 25-year horizon
        
        # Phase 1
        cash_flows[0] = -c1
        if np.random.rand() > p1:
            npv = calculate_npv(discount_rate, cash_flows)
            npvs.append(npv); success_flags.append(0)
            continue
            
        # Phase 2 (Year 2)
        cash_flows[2] = -c2
        if np.random.rand() > p2:
            npv = calculate_npv(discount_rate, cash_flows)
            npvs.append(npv); success_flags.append(0)
            continue
            
        # Phase 3 (Year 5)
        cash_flows[5] = -c3
        if np.random.rand() > p3:
            npv = calculate_npv(discount_rate, cash_flows)
            npvs.append(npv); success_flags.append(0)
            continue
            
        # Approval (Year 8)
        cash_flows[8] = -c_launch
        if np.random.rand() > p_app:
            npv = calculate_npv(discount_rate, cash_flows)
            npvs.append(npv); success_flags.append(0)
            continue
        
        # Commercial Success
        sim_peak = np.random.normal(peak_sales, peak_sales * 0.15)
        
        # Revenue Stream (Starting Year 9)
        for y_idx in range(9, 9 + int(patent_years)):
            year_on_market = y_idx - 8
            ramp = min(1.0, year_on_market * 0.25)  # 4-year ramp
            rev = sim_peak * ramp
            operating_income = rev * 0.5 
            net_income = operating_income * (1 - tax_rate)
            cash_flows[y_idx] = net_income
            
        npv = calculate_npv(discount_rate, cash_flows)
        npvs.append(npv)
        success_flags.append(1)
        
    return np.array(npvs), np.array(success_flags)

# --- TAB 1: Dashboard ---
with tab1:
    if st.button("🚀 Run Monte Carlo Simulation", type="primary", use_container_width=True):
        with st.spinner("Simulating clinical trials & commercialization..."):
            results, flags = run_monte_carlo()
            
            risk_adj_npv = np.mean(results)
            success_rate = np.mean(flags) * 100
            max_upside = np.percentile(results, 95)  # 95th percentile
            min_downside = np.percentile(results, 5)  # 5th percentile
            
            # Metrics
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Risk-Adjusted NPV (rNPV)", f"${risk_adj_npv:,.1f} M", delta_color="normal")
            m2.metric("Prob. of Success (LOA)", f"{success_rate:.1f}%")
            m3.metric("95th Percentile Upside", f"${max_upside:,.1f} M")
            m4.metric("Investment Multiple (MOIC)", f"{(risk_adj_npv/(c1+c2+c3)):.2f}x")
            
            st.markdown("---")
            
            # Charts
            c1_col, c2_col = st.columns([2, 1])
            
            with c1_col:
                st.subheader("Valuation Distribution of Simulated Outcomes")
                fig_hist = px.histogram(
                    x=results,
                    nbins=50,
                    labels={'x': 'Project NPV ($M)', 'y': 'Number of Simulations'},
                    color_discrete_sequence=[COLOR_ACCENT]
                )
                fig_hist.add_vline(
                    x=risk_adj_npv,
                    line_dash="dash",
                    line_color=COLOR_DANGER,
                    annotation_text="Mean rNPV"
                )
                fig_hist.add_vline(
                    x=0,
                    line_color="black",
                    annotation_text="Break-even"
                )
                fig_hist.update_layout(
                    plot_bgcolor="white",
                    showlegend=False
                )
                st.plotly_chart(fig_hist, use_container_width=True)
                
            with c2_col:
                st.subheader("Probability of Success vs Failure")
                outcomes = pd.Series(flags).map({0: 'Failure', 1: 'Success'}).value_counts()
                fig_pie = px.pie(
                    values=outcomes.values,
                    names=outcomes.index, 
                    color=outcomes.index,
                    color_discrete_map={'Failure': '#95A5A6', 'Success': COLOR_SUCCESS},
                    hole=0.4
                )
                fig_pie.update_layout(showlegend=True)
                st.plotly_chart(fig_pie, use_container_width=True)

    else:
        st.info("👈 Adjust parameters in the sidebar/Market tab and click 'Run Simulation'")

# --- TAB 3: Sensitivity Analysis ---
with tab3:
    st.subheader("🌪️ Deterministic Sensitivity Analysis")
    st.markdown("Impact of key value drivers on rNPV, holding other assumptions constant.")
    
    # Helper for deterministic calculation (faster than MC for sensitivity)
    def calc_static_rnpv(d_rate, p_sales):
        # Simplified probability tree calculation
        cost_p1 = c1
        cost_p2 = c2 / ((1+d_rate)**2) * p1
        cost_p3 = c3 / ((1+d_rate)**5) * p1 * p2
        cost_launch = c_launch / ((1+d_rate)**8) * p1 * p2 * p3
        
        total_risk_adj_cost = cost_p1 + cost_p2 + cost_p3 + cost_launch
        
        # Revenue
        cum_loa = p1 * p2 * p3 * p_app
        total_rev_pv = 0
        for y in range(1, int(patent_years)+1):
            rev = p_sales * min(1.0, y*0.25) * 0.5 * (1-tax_rate)  # Margin & tax
            pv_rev = rev / ((1+d_rate)**(8+y))
            total_rev_pv += pv_rev
            
        risk_adj_rev = total_rev_pv * cum_loa
        return risk_adj_rev - total_risk_adj_cost

        # --- 1. Tornado Chart Data ---
    base_rnpv = calc_static_rnpv(discount_rate, peak_sales)
    
    sens_data = []
    # Peak Sales +/- 20%
    sens_data.append({
        'Factor': 'Peak Sales',
        'Range': '±20%',
        'Min': calc_static_rnpv(discount_rate, peak_sales*0.8),
        'Max': calc_static_rnpv(discount_rate, peak_sales*1.2)
    })
    # Discount Rate +/- 10% (relative)
    sens_data.append({
        'Factor': 'WACC',
        'Range': '±10%',
        'Min': calc_static_rnpv(discount_rate*1.1, peak_sales),
        'Max': calc_static_rnpv(discount_rate*0.9, peak_sales)
    })
    
    df_tornado = pd.DataFrame(sens_data)
    df_tornado['Label'] = df_tornado['Factor'] + " (" + df_tornado['Range'] + ")"
    df_tornado['Delta_Min'] = df_tornado['Min'] - base_rnpv
    df_tornado['Delta_Max'] = df_tornado['Max'] - base_rnpv
    
    fig_tornado = go.Figure()

    # Downside
    fig_tornado.add_trace(go.Bar(
        y=df_tornado['Label'],
        x=df_tornado['Delta_Min'],
        orientation='h',
        name='Downside (unfavourable change)',
        marker_color=COLOR_DANGER,
        text=[f"{v:,.1f}M" for v in df_tornado['Delta_Min']],
        textposition="inside",
        hovertemplate=(
            "%{y}<br>" +
            "Scenario: downside<br>" +
            "Change in rNPV: %{x:,.1f}M vs base<extra></extra>"
        )
    ))

    # Upside
    fig_tornado.add_trace(go.Bar(
        y=df_tornado['Label'],
        x=df_tornado['Delta_Max'],
        orientation='h',
        name='Upside (favourable change)',
        marker_color=COLOR_SUCCESS,
        text=[f"{'+' if v>=0 else ''}{v:,.1f}M" for v in df_tornado['Delta_Max']],
        textposition="inside",
        hovertemplate=(
            "%{y}<br>" +
            "Scenario: upside<br>" +
            "Change in rNPV: %{x:,.1f}M vs base<extra></extra>"
        )
    ))

    fig_tornado.update_layout(
        title=dict(
            text="Tornado Chart – Impact on rNPV (relative to Base Case)",
            x=0.02,
            xanchor="left",
            font=dict(size=16, color=COLOR_PRIMARY)
        ),
        xaxis=dict(
            title="Change in rNPV vs Base Case ($M)",
            zeroline=True,
            zerolinecolor="black",
            showline=True,
            linecolor="black"
        ),
        yaxis=dict(
            title="Key Value Drivers (change range)",
            showline=False
        ),
        barmode='relative',
        plot_bgcolor='white',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        margin=dict(l=120, r=30, t=70, b=60)
    )

    st.plotly_chart(fig_tornado, use_container_width=True)

    
        # --- 2. Heatmap (WACC vs Peak Sales) ---
    st.subheader("🔥 Valuation Heatmap – WACC vs. Peak Sales")
    
    wacc_range = np.linspace(discount_rate*0.8, discount_rate*1.2, 10)
    sales_range = np.linspace(peak_sales*0.8, peak_sales*1.2, 10)
    
    z = [[calc_static_rnpv(r, s) for s in sales_range] for r in wacc_range]
    
    fig_heat = go.Figure(data=go.Heatmap(
        z=z,
        x=np.round(sales_range, 1),
        y=np.round(wacc_range*100, 2),
        colorscale='Viridis',
        colorbar=dict(title='rNPV ($M)')
    ))

    # --------- Mark Base Case (clean label) ----------
    base_x = round(peak_sales, 1)
    base_y = round(discount_rate * 100, 2)

    fig_heat.add_trace(go.Scatter(
        x=[base_x],
        y=[base_y],
        mode="markers+text",
        marker=dict(color="red", size=10),
        text=[f"Base Case ({base_x}, {base_y}%)"],
        textfont=dict(color="red", size=11),
        textposition="bottom right",
        name="Base Case",
        hovertemplate=(
            "Base Case<br>" +
            "Peak Sales: %{x} M<br>" +
            "WACC: %{y}%<extra></extra>"
        )
    ))
    # -------------------------------------------------

    fig_heat.update_layout(
        title=dict(
            text="rNPV Sensitivity Matrix – WACC vs Peak Sales",
        x=0.02,
        xanchor="left",
        font=dict(size=16, color=COLOR_PRIMARY)
        ),
        xaxis=dict(
            title="Peak Sales ($M)",
            showgrid=True,
            gridcolor="lightgray",
            zeroline=False
        ),
        yaxis=dict(
            title="WACC (%)",
            showgrid=True,
            gridcolor="lightgray",
            zeroline=False
        ),
        plot_bgcolor="white"
    )

    st.plotly_chart(fig_heat, use_container_width=True)





