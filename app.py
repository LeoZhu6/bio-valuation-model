import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- 1. Page Configuration ---
st.set_page_config(
    page_title="BioStruct: Valuation Engine",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. Custom CSS ---
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        color: #0E1117;
        text-align: center;
        font-family: 'Helvetica Neue', sans-serif;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        text-align: center;
        color: #666;
        margin-bottom: 30px;
        font-size: 1.2rem;
    }
    div[data-testid="stMetric"] {
        background-color: #f0f2f6;
        border: 1px solid #e0e0e0;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# --- 3. Header ---
st.markdown('<div class="main-title">🧬 BioStruct</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Monte Carlo rNPV Valuation Engine for Biotech Pipelines</div>', unsafe_allow_html=True)

# --- 4. Sidebar: Parameters ---
with st.sidebar:
    st.header("⚙️ Model Parameters")
    
    with st.expander("1. Probability of Success (LOA)", expanded=True):
        p1 = st.slider("Phase I Success Rate", 0.0, 1.0, 0.6, 0.05)
        p2 = st.slider("Phase II Success Rate", 0.0, 1.0, 0.35, 0.05)
        p3 = st.slider("Phase III Success Rate", 0.0, 1.0, 0.45, 0.05)
        p_app = st.slider("NDA/BLA Approval Rate", 0.0, 1.0, 0.9, 0.05)

    with st.expander("2. Financial Assumptions", expanded=True):
        discount_rate = st.number_input("Discount Rate (WACC %)", value=12.0, step=0.5) / 100
        peak_sales = st.number_input("Peak Sales ($M)", value=1200)
        patent_years = st.number_input("Patent Life (Years)", value=10)
    
    with st.expander("3. R&D Costs & Timeline", expanded=False):
        c1 = st.number_input("Phase 1 Cost ($M)", value=20)
        c2 = st.number_input("Phase 2 Cost ($M)", value=50)
        c3 = st.number_input("Phase 3 Cost ($M)", value=200)
        c_launch = st.number_input("Launch Cost ($M)", value=100)

    st.markdown("---")
    run_btn = st.button("🚀 Run Simulation", type="primary", use_container_width=True)

# --- 5. Core Logic (Monte Carlo) ---
def run_monte_carlo(n=2000):
    npvs = []
    successes = 0
    sample_success_path = None
    
    for i in range(n):
        cfs = [] 
        years = []
        curr_y = 0
        
        # Phase 1
        cfs.append(-c1); years.append(curr_y)
        if np.random.rand() > p1:
            npvs.append(np.sum([c / ((1+discount_rate)**y) for c, y in zip(cfs, years)]))
            continue
        curr_y += 2
        
        # Phase 2
        cfs.append(-c2); years.append(curr_y)
        if np.random.rand() > p2:
            npvs.append(np.sum([c / ((1+discount_rate)**y) for c, y in zip(cfs, years)]))
            continue
        curr_y += 3
        
        # Phase 3
        cfs.append(-c3); years.append(curr_y)
        if np.random.rand() > p3:
            npvs.append(np.sum([c / ((1+discount_rate)**y) for c, y in zip(cfs, years)]))
            continue
        curr_y += 3
        
        # Approval
        cfs.append(-c_launch); years.append(curr_y)
        if np.random.rand() > p_app:
            npvs.append(np.sum([c / ((1+discount_rate)**y) for c, y in zip(cfs, years)]))
            continue
            
        # Success
        successes += 1
        # Peak sales volatility: +/- 15%
        actual_peak = np.random.normal(peak_sales, peak_sales*0.15)
        
        for y_add in range(1, int(patent_years)+1):
            ramp = min(1.0, y_add * 0.33) 
            rev = actual_peak * 0.5 * ramp 
            cfs.append(rev)
            years.append(curr_y + y_add)
            
        npv = np.sum([c / ((1+discount_rate)**y) for c, y in zip(cfs, years)])
        npvs.append(npv)
        
        if sample_success_path is None:
            sample_success_path = pd.DataFrame({'Year': years, 'CashFlow': cfs})

    return npvs, successes, sample_success_path

# --- 6. Results Display ---
if run_btn:
    with st.spinner('Simulating 2,000 scenarios...'):
        results, success_count, sample_path = run_monte_carlo()
        avg_npv = np.mean(results)
        success_rate = (success_count / 2000) * 100
        roi = (avg_npv / (c1+c2+c3)) * 100 if avg_npv > 0 else 0

        # Key Metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 Expected rNPV", f"${avg_npv:,.1f} M")
        col2.metric("📈 Probability of Success", f"{success_rate:.1f}%")
        col3.metric("🚀 Max Potential Upside", f"${np.max(results):,.1f} M")
        col4.metric("📊 Est. ROI", f"{roi:.1f}%")

        st.markdown("---")

        chart_col1, chart_col2 = st.columns([2, 1])
        
        # --- Chart 1: Valuation Distribution ---
        with chart_col1:
            st.subheader("1. Valuation Distribution (Risk Profile)")
            fig_hist = px.histogram(
                x=results, 
                nbins=60,
                labels={'x': 'Net Present Value ($M)', 'y': 'Frequency'},
                color_discrete_sequence=['#2E86C1']
            )
            fig_hist.add_vline(x=avg_npv, line_dash="dash", line_color="#E74C3C", annotation_text="Mean rNPV")
            
            fig_hist.update_layout(
                plot_bgcolor="white",
                xaxis=dict(
                    showline=True, linewidth=2, linecolor='black',
                    showgrid=True, gridcolor='#eee',
                    zeroline=True, zerolinewidth=3, zerolinecolor='#333',
                    title_font=dict(size=14, family='Arial', color='black')
                ),
                yaxis=dict(
                    showline=True, linewidth=2, linecolor='black',
                    showgrid=True, gridcolor='#eee',
                    title_font=dict(size=14, family='Arial', color='black'),
                )
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        # --- Chart 2: Cash Flow Timeline ---
        with chart_col2:
            st.subheader("2. Sample Cash Flow (Success Case)")
            if sample_path is not None:
                sample_path['Color'] = np.where(sample_path['CashFlow']<0, '#E74C3C', '#2ECC71')
                fig_cf = go.Figure(go.Bar(
                    x=sample_path['Year'],
                    y=sample_path['CashFlow'],
                    marker_color=sample_path['Color']
                ))
                
                fig_cf.update_layout(
                    xaxis_title="Project Year",
                    yaxis_title="Cash Flow ($M)",
                    plot_bgcolor="white",
                    xaxis=dict(
                        showline=True, linewidth=2, linecolor='black',
                        title_font=dict(size=14, color='black')
                    ),
                    yaxis=dict(
                        showline=True, linewidth=2, linecolor='black',
                        zeroline=True, zerolinewidth=2, zerolinecolor='#333',
                        gridcolor='#eee',
                        title_font=dict(size=14, color='black')
                    ),
                    showlegend=False
                )
                st.plotly_chart(fig_cf, use_container_width=True)
            else:
                st.warning("No success scenarios generated in this batch.")

else:
    st.info("👈 Adjust parameters in the sidebar and click 'Run Simulation' to start.")
