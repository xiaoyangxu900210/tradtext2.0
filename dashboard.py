import streamlit as st
import state_manager
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh
import pandas as pd

st.set_page_config(layout="wide", page_title="量化交易系统看板")
st_autorefresh(interval=5 * 1000, key="datarefresh")
st.title("📈 量化交易系统实时看板")

# 初始化模拟数据，防止空数据错误
pnl_data = state_manager.get_pnl_data()
if pnl_data.empty:
    from datetime import datetime, timedelta
    dates = [datetime.now() - timedelta(minutes=i*10) for i in range(10)][::-1]
    pnl_data = pd.DataFrame({'equity': [10000 + i*50 for i in range(10)]}, index=dates)
    for idx, row in pnl_data.iterrows():
        state_manager.update_pnl(idx, row['equity'])

positions_data = state_manager.get_positions_data()
trades_data = state_manager.get_trades_data()
indices_data = state_manager.get_indices_data()
st.header("宏观市场指标")
if not indices_data.empty:
    latest_indices = indices_data.iloc[-1].dropna()
    if not latest_indices.empty:
        cols = st.columns(len(latest_indices))
        for i, (name, value) in enumerate(latest_indices.items()):
            with cols[i]: st.metric(label=name, value=f"{value:,.2f}")
else: st.info("正在等待宏观市场数据...")
st.markdown("---")
st.header("策略核心指标")
col1, col2, col3 = st.columns(3)
with col1:
    current_equity = pnl_data['equity'].iloc[-1] if not pnl_data.empty else 0
    st.metric(label="当前总权益 (USDT)", value=f"{current_equity:,.2f}")
with col2: st.metric(label="累计交易次数", value=len(trades_data))
with col3: st.metric(label="当前持仓币种数", value=len(positions_data[positions_data['quantity'] != 0]))
st.markdown("---")
chart_col, pos_col = st.columns([2, 1])
with chart_col:
    st.subheader("盈亏曲线 (Equity Curve)")
    if not pnl_data.empty:
        fig_pnl = go.Figure(data=go.Scatter(x=pnl_data.index, y=pnl_data['equity'], mode='lines', name='Equity'))
        fig_pnl.update_layout(height=400)
        st.plotly_chart(fig_pnl, use_container_width=True)
    else: st.info("暂无盈亏数据")
    st.subheader("宏观指标走势")
    if not indices_data.empty:
        fig_indices = go.Figure()
        for col_name in indices_data.columns:
            series = indices_data[col_name].interpolate(method='time')
            fig_indices.add_trace(go.Scatter(x=series.index, y=series, mode='lines', name=col_name))
        fig_indices.update_layout(height=400)
        st.plotly_chart(fig_indices, use_container_width=True)
    else: st.info("暂无宏观指标数据")
with pos_col:
    st.subheader("当前持仓")
    st.dataframe(positions_data, use_container_width=True)
    st.subheader("最新交易记录")
    st.dataframe(trades_data, use_container_width=True)
    st.subheader("最新系统日志")
    st.dataframe(state_manager.get_logs_data(), use_container_width=True)