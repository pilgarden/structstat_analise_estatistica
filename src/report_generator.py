"""
Geração de relatório PDF consolidado (fpdf2) — Análise Estatística StructStat.
"""

from __future__ import annotations

import os
import tempfile
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from fpdf import FPDF

from src import metrics
from src.data_processing import get_numeric_columns


def _latin1(text: str) -> str:
    return str(text).encode("latin-1", "replace").decode("latin-1")


class StructStatPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 12)
        self.cell(0, 10, _latin1("StructStat - Relatorio de Analise Estatistica"), ln=True, align="C")
        self.ln(3)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, _latin1(f"Pagina {self.page_no()} | Pedro Jardim"), align="C")

    def section(self, title: str):
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, _latin1(title), ln=True)
        self.ln(2)

    def paragraph(self, text: str):
        self.set_font("Helvetica", size=9)
        self.multi_cell(0, 5, _latin1(text))
        self.ln(2)

    def table_from_df(self, df: pd.DataFrame, max_rows: int = 25):
        if df is None or df.empty:
            self.paragraph("Sem dados.")
            return
        show = df.head(max_rows)
        cols = [str(c) for c in show.columns]
        w = (self.w - self.l_margin - self.r_margin) / max(len(cols), 1)
        self.set_font("Helvetica", "B", 7)
        for c in cols:
            self.cell(w, 6, _latin1(c)[:24], border=1, align="C")
        self.ln()
        self.set_font("Helvetica", size=7)
        for _, row in show.iterrows():
            for v in row:
                txt = f"{v:.4g}" if isinstance(v, float) else str(v)
                self.cell(w, 6, _latin1(txt)[:24], border=1, align="C")
            self.ln()
        self.ln(4)


def _fig_hist(series: pd.Series, path: str) -> None:
    s = series.dropna()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(s, bins=25, density=True, alpha=0.7, color="#31688e", edgecolor="white")
    x = np.linspace(s.min(), s.max(), 100)
    from scipy import stats as sp

    ax.plot(x, sp.norm.pdf(x, s.mean(), s.std(ddof=1)), "r-", lw=2)
    ax.set_xlabel("Valores")
    ax.set_ylabel("Densidade")
    ax.set_title("Histograma")
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def _fig_qq(series: pd.Series, path: str) -> None:
    osm, osr, slope, intercept = metrics.get_qq_data(series)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(osm, osr, s=12, alpha=0.7)
    lx = np.array([osm.min(), osm.max()])
    ax.plot(lx, slope * lx + intercept, "r-")
    ax.set_title("Q-Q Plot")
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)


def generate_statistical_pdf(
    df: pd.DataFrame,
    report_meta: dict[str, Any] | None = None,
) -> bytes:
    """
    Monta PDF com descritiva, normalidade, correlação e comparações disponíveis.

    Parameters
    ----------
    df : pd.DataFrame
        Dados filtrados atuais.
    report_meta : dict, optional
        Metadados da UI: colunas selecionadas, grupos, etc.
    """
    meta = report_meta or {}
    tmp = tempfile.mkdtemp(prefix="structstat_pdf_")
    pdf = StructStatPDF()
    pdf.add_page()
    pdf.section("1. Visao geral")
    pdf.paragraph(
        f"Linhas: {len(df)} | Colunas: {len(df.columns)} | "
        f"Filtros ativos: {meta.get('n_filtros', 0)}"
    )
    pdf.table_from_df(df.head(15))

    num_cols = get_numeric_columns(df)
    if not num_cols:
        pdf.paragraph("Nenhuma coluna numerica para analises.")
        out_path = os.path.join(tmp, "relatorio.pdf")
        pdf.output(out_path)
        with open(out_path, "rb") as f:
            return f.read()

    var = meta.get("var_norm") or num_cols[0]
    if var in df.columns:
        pdf.add_page()
        pdf.section(f"2. Descritiva e normalidade - {var}")
        desc = metrics.get_descriptive_stats(df[var])
        pdf.table_from_df(pd.DataFrame(list(desc.items()), columns=["Metrica", "Valor"]))
        norm = metrics.calculate_normality(df[var])
        pdf.paragraph(str(norm))
        hp = os.path.join(tmp, "hist.png")
        qp = os.path.join(tmp, "qq.png")
        _fig_hist(df[var], hp)
        _fig_qq(df[var], qp)
        pdf.image(hp, w=170)
        pdf.ln(4)
        pdf.image(qp, w=120)

    x_cols = meta.get("x_cols") or []
    y_cols = meta.get("y_cols") or []
    if x_cols and y_cols:
        pdf.add_page()
        pdf.section("3. Correlacao")
        cols = list(dict.fromkeys(x_cols + y_cols))
        cm_p = metrics.correlation_matrix(df, cols, "pearson")
        cm_s = metrics.correlation_matrix(df, cols, "spearman")
        pdf.paragraph("Pearson:")
        pdf.table_from_df(cm_p)
        pdf.paragraph("Spearman:")
        pdf.table_from_df(cm_s)

    gcol, vcol = meta.get("group_col"), meta.get("val_col")
    g1, g2 = meta.get("group1"), meta.get("group2")
    if gcol and vcol and g1 and g2:
        pdf.add_page()
        pdf.section("4. Comparacao de grupos")
        s1 = df.loc[df[gcol] == g1, vcol]
        s2 = df.loc[df[gcol] == g2, vcol]
        pdf.paragraph(str(metrics.test_homoscedasticity(s1, s2)))
        pdf.paragraph(str(metrics.compare_means_two_samples(s1, s2)))

    out_path = os.path.join(tmp, "relatorio.pdf")
    pdf.output(out_path)
    with open(out_path, "rb") as f:
        return f.read()
