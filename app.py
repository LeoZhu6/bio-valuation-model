import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- 1. 页面全局设置 ---
st.set_page_config(
    page_title="Bio-Fin Valuation Engine",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. CSS 美化 (保持不变) ---
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        color: #0E1117;
        text-align: center;
        font-family: 'Helvetica Neue', sans-serif;
        font-weight: 700;
        margin-bottom: 1rem;
    }
    div[data-testid="stMetric"] {
        background-color: #f0f2f6;
        border: 1px solid #e0e0e0;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
    section[data-testid="stSidebar"] {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# --- 3. 标题区 ---
st.markdown('<div class="main-title">🧬 BioStruct: 药物管线估值引擎</div>', unsafe_allow_html=True)
st.markdown("""
<div style="text-align: center; color: #666; margin-bottom: 30px;">
    基于蒙特卡洛模拟 (Monte Carlo) 的风险调整后净现值 (rNPV) 模型
</div>
""", unsafe_allow_html=True)

# --- 4. 侧边栏：参数输入 ---
with st.sidebar:
    st.header("⚙️ 模型参数设置")
    
    with st.expander("1. 临床成功率 (LOA)", expanded=True):
        p1 = st.slider("Phase I 成功率", 0.0, 1.0, 0.6, 0.05)
        p2 = st.slider("Phase II 成功率", 0.0, 1.0, 0.35, 0.05)
        p3 = st.slider("Phase III 成功率", 0.0, 1.0, 0.45, 0.05)
        p_app = st.slider("NDA/BLA 获批率", 0.0, 1.0, 0.9, 0.05)

    with st.expander("2. 财务假设 (Finance)", expanded=True):
        discount_rate = st.number_input("折现率 (WACC %)", value=12.0, step=0.5) / 100
        peak_sales = st.number_input("峰值销售额 ($M)", value=1200)
        patent_years = st.number_input("专利保护期 (年)", value=10)
    
    with st.expander("3. 研发成本与周期 (R&D)", expanded=False):
        c1 = st.number_input("Phase 1 成本 ($M)", value=20)
        c2 = st.number_input("Phase 2 成本 ($M)", value=50)
        c3 = st.number_input("Phase 3 成本 ($M)", value=200)
        c_launch = st.number_input("上市成本 ($M)", value=100)

    st.markdown("---")
    run_btn = st.button("🚀 运行模拟", type="primary", use_container_width=True)

# --- 5. 核心逻辑 ---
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

# --- 6. 结果展示区 ---
if run_btn:
    with st.spinner('正在计算...'):
        results, success_count, sample_path = run_monte_carlo()
        avg_npv = np.mean(results)
        success_rate = (success_count / 2000) * 100
        roi = (avg_npv / (c1+c2+c3)) * 100 if avg_npv > 0 else 0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💰 风险调整后估值 (rNPV)", f"${avg_npv:,.1f} M")
        col2.metric("📈 综合成功率 (LOA)", f"{success_rate:.1f}%")
        col3.metric("🚀 潜在最高回报", f"${np.max(results):,.1f} M")
        col4.metric("📊 投资回报率 (ROI)", f"{roi:.1f}%")

        st.markdown("---")

        chart_col1, chart_col2 = st.columns([2, 1])
        
        # --- 图表 1：估值分布 (增强版) ---
        with chart_col1:
            st.subheader("1. 估值分布 (Risk Profile)")
            fig_hist = px.histogram(
                x=results, 
                nbins=60,
                labels={'x': '净现值 NPV ($ Million)', 'y': '出现频次 (Frequency)'}, # 中文标签更易读
                color_discrete_sequence=['#2E86C1']
            )
            fig_hist.add_vline(x=avg_npv, line_dash="dash", line_color="#E74C3C", annotation_text="平均预期值")
            
            # !!! 视觉增强核心代码 !!!
            fig_hist.update_layout(
                plot_bgcolor="white",
                xaxis=dict(
                    showline=True, linewidth=2, linecolor='black', # X轴黑线
                    showgrid=True, gridcolor='#eee', # 浅色网格
                    zeroline=True, zerolinewidth=3, zerolinecolor='#333', # 零线加粗！
                    title_font=dict(size=16, family='Arial', color='black'), # 标题加大
                    tickfont=dict(size=12) # 刻度加大
                ),
                yaxis=dict(
                    showline=True, linewidth=2, linecolor='black', # Y轴黑线
                    showgrid=True, gridcolor='#eee',
                    title_font=dict(size=16, family='Arial', color='black'),
                )
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        # --- 图表 2：现金流 (增强版) ---
        with chart_col2:
            st.subheader("2. 现金流示例 (Timeline)")
            if sample_path is not None:
                sample_path['Color'] = np.where(sample_path['CashFlow']<0, '#E74C3C', '#2ECC71')
                fig_cf = go.Figure(go.Bar(
                    x=sample_path['Year'],
                    y=sample_path['CashFlow'],
                    marker_color=sample_path['Color']
                ))
                
                # !!! 视觉增强核心代码 !!!
                fig_cf.update_layout(
                    xaxis_title="项目年份 (Year)",
                    yaxis_title="现金流 Cash Flow ($M)",
                    plot_bgcolor="white",
                    xaxis=dict(
                        showline=True, linewidth=2, linecolor='black',
                        tickfont=dict(size=12),
                        title_font=dict(size=14, color='black')
                    ),
                    yaxis=dict(
                        showline=True, linewidth=2, linecolor='black',
                        zeroline=True, zerolinewidth=2, zerolinecolor='#333', # 零线加粗！
                        gridcolor='#eee',
                        tickfont=dict(size=12),
                        title_font=dict(size=14, color='black')
                    ),
                    showlegend=False
                )
                st.plotly_chart(fig_cf, use_container_width=True)
            else:
                st.warning("无成功案例")

else:
    st.info("👈 请在左侧调整参数，并点击 '运行模拟' 查看结果。")
