"""
Visualização Plotly — princípios data-ink (Tufte) e paletas perceptivas (Viridis).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import scipy.stats as stats
from plotly.subplots import make_subplots


def apply_theme(fig: go.Figure, config: dict) -> go.Figure:
    """
    Aplica tema editorial: dimensões em mm, fundo claro/escuro, tipografia.

    Parameters
    ----------
    config : dict
        Chaves: ``w_mm``, ``h_mm``, ``bg_white``, ``font``, ``font_size``,
        ``bold``, ``italic``, ``x_title``, ``y_title``, ``title``.
    """
    mm_to_px = 3.7795275591
    width_px = int(config.get("w_mm", 150) * mm_to_px)
    height_px = int(config.get("h_mm", 100) * mm_to_px)

    bg_white = config.get("bg_white", True)
    bg_color = "white" if bg_white else "rgba(18,18,18,1)"
    font_color = "black" if bg_white else "white"
    grid_color = "rgba(200,200,200,0.5)" if bg_white else "rgba(80,80,80,0.5)"

    font_style = "italic" if config.get("italic", False) else "normal"
    font_weight = "bold" if config.get("bold", False) else "normal"

    fig.update_layout(
        template="simple_white",
        width=width_px,
        height=height_px,
        title=dict(
            text=config.get("title", ""),
            font=dict(size=config.get("font_size", 12) + 2, color=font_color),
        ),
        plot_bgcolor=bg_color,
        paper_bgcolor=bg_color,
        font=dict(
            family=config.get("font", "Arial"),
            size=config.get("font_size", 12),
            color=font_color,
        ),
        margin=dict(l=55, r=25, t=50, b=55),
    )
    axis_kw = dict(
        showline=True,
        linewidth=1,
        linecolor=font_color,
        gridcolor=grid_color,
        title_font=dict(weight=font_weight, style=font_style, color=font_color),
        tickfont=dict(color=font_color),
    )
    fig.update_xaxes(**axis_kw)
    fig.update_yaxes(**axis_kw)
    return fig


def plot_histogram(series: pd.Series, config: dict, bins: int = 30) -> tuple[go.Figure, pd.DataFrame]:
    """Histograma com densidade e curva normal teórica."""
    s = series.dropna()
    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=s,
            histnorm="probability density",
            name="Dados",
            marker_color="#31688e",
            opacity=0.75,
            nbinsx=bins,
        )
    )
    x_grid = np.linspace(s.min(), s.max(), 200)
    pdf = stats.norm.pdf(x_grid, np.mean(s), np.std(s, ddof=1))
    fig.add_trace(
        go.Scatter(x=x_grid, y=pdf, mode="lines", name="Normal teórica", line=dict(color="#d62728", width=2))
    )
    fig.update_layout(
        barmode="overlay",
        xaxis_title=config.get("x_title", "Valores"),
        yaxis_title=config.get("y_title", "Densidade"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    export_df = pd.DataFrame({"x": x_grid, "normal_pdf": pdf})
    return apply_theme(fig, config), export_df


def plot_boxplot(df: pd.DataFrame, group_col: str, val_col: str, config: dict) -> tuple[go.Figure, pd.DataFrame]:
    """Boxplot comparativo com paleta Viridis."""
    fig = px.box(
        df,
        x=group_col,
        y=val_col,
        color=group_col,
        color_discrete_sequence=px.colors.sequential.Viridis,
        points="outliers",
    )
    fig.update_layout(
        xaxis_title=config.get("x_title", group_col),
        yaxis_title=config.get("y_title", val_col),
        showlegend=False,
    )
    export_df = df[[group_col, val_col]].dropna().copy()
    return apply_theme(fig, config), export_df


def plot_qq(osm, osr, slope: float, intercept: float, config: dict) -> tuple[go.Figure, pd.DataFrame]:
    """Gráfico quantil-quantil vs normal."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=osm, y=osr, mode="markers", name="Dados", marker=dict(color="#31688e", size=7)))
    line_x = np.array([np.min(osm), np.max(osm)])
    line_y = slope * line_x + intercept
    fig.add_trace(
        go.Scatter(x=line_x, y=line_y, mode="lines", name="Referência normal", line=dict(color="#d62728", width=2))
    )
    fig.update_layout(
        xaxis_title=config.get("x_title", "Quantis teóricos"),
        yaxis_title=config.get("y_title", "Valores ordenados"),
    )
    export_df = pd.DataFrame({"quantil_teorico": osm, "valor_ordenado": osr})
    return apply_theme(fig, config), export_df


def plot_scatter(df: pd.DataFrame, x_col: str, y_col: str, config: dict) -> tuple[go.Figure, pd.DataFrame]:
    """Dispersão com tendência OLS."""
    sub = df[[x_col, y_col]].dropna()
    fig = px.scatter(sub, x=x_col, y=y_col, trendline="ols", opacity=0.75)
    fig.update_traces(marker=dict(size=8))
    fig.update_layout(
        xaxis_title=config.get("x_title", x_col),
        yaxis_title=config.get("y_title", y_col),
    )
    return apply_theme(fig, config), sub


def plot_correlation_heatmap(corr: pd.DataFrame, config: dict, title_suffix: str = "") -> tuple[go.Figure, pd.DataFrame]:
    """Mapa de calor de correlação (Viridis, simétrico)."""
    fig = go.Figure(
        data=go.Heatmap(
            z=corr.values,
            x=corr.columns,
            y=corr.index,
            colorscale="Viridis",
            zmin=-1,
            zmax=1,
            colorbar=dict(title="r"),
            text=np.round(corr.values, 3),
            texttemplate="%{text}",
            textfont=dict(size=10),
        )
    )
    fig.update_layout(
        xaxis_title=config.get("x_title", ""),
        yaxis_title=config.get("y_title", ""),
        title=config.get("title", f"Matriz de correlação ({title_suffix})"),
    )
    export_df = corr.reset_index().rename(columns={"index": "variavel"})
    return apply_theme(fig, config), export_df


def plot_pairwise_scatter_matrix(
    df: pd.DataFrame, x_cols: list[str], y_cols: list[str], config: dict
) -> tuple[go.Figure, pd.DataFrame]:
    """Painel de dispersões para pares selecionados X × Y."""
    pairs = [(x, y) for x in x_cols for y in y_cols if x != y]
    if not pairs:
        fig = go.Figure()
        return apply_theme(fig, config), pd.DataFrame()

    n = len(pairs)
    cols = min(3, n)
    rows = int(np.ceil(n / cols))
    titles = [f"{y} vs {x}" for x, y in pairs]
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=titles)

    export_rows = []
    idx = 0
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if idx >= n:
                break
            x, y = pairs[idx]
            sub = df[[x, y]].dropna()
            fig.add_trace(
                go.Scatter(x=sub[x], y=sub[y], mode="markers", marker=dict(size=6, opacity=0.7), name=f"{y}~{x}"),
                row=r,
                col=c,
            )
            export_rows.append(sub.assign(par_x=x, par_y=y))
            idx += 1

    fig.update_layout(showlegend=False, height=int(config.get("h_mm", 120) * 3.78))
    export_df = pd.concat(export_rows, ignore_index=True) if export_rows else pd.DataFrame()
    return apply_theme(fig, config), export_df
