"""
Componentes reutilizáveis da interface Streamlit (sem lógica estatística).
"""

from __future__ import annotations

import io
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PLOTLY_CONFIG = {
    "displayModeBar": True,
    "toImageButtonOptions": {
        "format": "svg",
        "filename": "structstat_figura",
        "height": 1200,
        "width": 1600,
        "scale": 3,
    },
    "modeBarButtonsToAdd": ["drawline", "drawopenpath", "eraseshape"],
}


def render_plot_config_sidebar() -> dict:
    """Coleta configurações gráficas na barra lateral."""
    st.header("⚙️ Configuração Gráfica")
    cfg: dict[str, Any] = {}
    cfg["bg_white"] = st.toggle("Fundo branco (modo artigo)", value=True)
    cfg["font"] = st.selectbox("Fonte", ["Arial", "Times New Roman", "Courier New", "Helvetica"])
    cfg["font_size"] = st.number_input("Tamanho da fonte", min_value=8, max_value=28, value=12)
    c1, c2 = st.columns(2)
    cfg["bold"] = c1.checkbox("Negrito")
    cfg["italic"] = c2.checkbox("Itálico")
    st.markdown("**Dimensões (mm)**")
    c3, c4 = st.columns(2)
    cfg["w_mm"] = c3.number_input("Largura", min_value=40, value=150)
    cfg["h_mm"] = c4.number_input("Altura", min_value=40, value=100)
    cfg["bins"] = st.slider("Bins (histograma)", 5, 80, 30)
    return cfg


def render_sidebar_footer(version: str = "1.0", month_year: str = "Mai/2026") -> None:
    st.divider()
    st.markdown(
        f"""
        <div style='text-align: center; color: gray; font-size: 0.85em;'>
            <b>StructStat: módulo de avaliação de modelos</b><br>
            Desenvolvido por: Pedro Jardim<br>
            <i>v{version} - {month_year}</i>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_plotly(fig: go.Figure, key: str | None = None) -> None:
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG, key=key)


def download_csv_button(df: pd.DataFrame, label: str, filename: str, key: str) -> None:
    if df is None or df.empty:
        return
    buf = io.StringIO()
    df.to_csv(buf, index=False, encoding="utf-8-sig")
    st.download_button(
        label=label,
        data=buf.getvalue(),
        file_name=filename,
        mime="text/csv",
        key=key,
    )


def download_plot_bundle(fig: go.Figure, data_df: pd.DataFrame, base_name: str, key_prefix: str) -> None:
    """Botões de exportação dos dados e instrução para imagem via barra Plotly."""
    c1, c2 = st.columns(2)
    with c1:
        download_csv_button(data_df, "⬇️ Dados do gráfico (CSV)", f"{base_name}.csv", f"{key_prefix}_csv")
    with c2:
        st.caption("Imagem: use o ícone 📷 na barra do gráfico (PNG/SVG, alta resolução).")
