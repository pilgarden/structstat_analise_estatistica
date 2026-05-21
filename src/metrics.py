"""
Núcleo matemático e estatístico — agnóstico a Streamlit e a unidades físicas.

Todas as funções recebem ``pd.Series`` ou arrays sem rótulos dimensionais;
docstrings seguem PEP 257 com notação matemática resumida.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import scipy.stats as stats
from scipy.stats import f_oneway

try:
    from statsmodels.stats.multicomp import pairwise_tukeyhsd
except ImportError:
    pairwise_tukeyhsd = None


def get_descriptive_stats(series: pd.Series) -> dict[str, float | int]:
    """
    Estatísticas descritivas amostrais.

    Para amostra :math:`\\{x_i\\}_{i=1}^{n}`:

    - Média: :math:`\\bar{x} = \\frac{1}{n}\\sum x_i`
    - Desvio padrão amostral: :math:`s = \\sqrt{\\frac{1}{n-1}\\sum (x_i-\\bar{x})^2}`
    """
    s = series.dropna()
    if len(s) == 0:
        return {"Erro": "Série vazia."}
    return {
        "Contagem (N)": int(len(s)),
        "Média": float(np.mean(s)),
        "Mediana": float(np.median(s)),
        "Desvio Padrão": float(np.std(s, ddof=1)),
        "Variância": float(np.var(s, ddof=1)),
        "Mínimo": float(np.min(s)),
        "Máximo": float(np.max(s)),
        "Amplitude": float(np.max(s) - np.min(s)),
        "Coef. Variação (%)": float(100 * np.std(s, ddof=1) / np.mean(s)) if np.mean(s) != 0 else np.nan,
        "Assimetria (Skewness)": float(stats.skew(s)),
        "Curtose (Excesso)": float(stats.kurtosis(s)),
    }


def calculate_normality(series: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """
    Bateria de testes de normalidade univariada.

    - **Shapiro-Wilk**: estatística :math:`W`; poderoso para :math:`n < 50`.
    - **Kolmogorov-Smirnov**: :math:`D = \\sup |F_n(x) - \\Phi(x)|` vs normal amostral.
    - **Anderson-Darling**: :math:`A^2` com peso nas caudas; retorna valores críticos tabulados.
    """
    s = series.dropna()
    n = len(s)
    if n < 3:
        return {"Erro": "Amostra muito pequena (N < 3)."}

    stat_sw, p_sw = stats.shapiro(s)
    mu, sigma = np.mean(s), np.std(s, ddof=1)
    stat_ks, p_ks = stats.kstest(s, "norm", args=(mu, sigma))
    ad_result = stats.anderson(s, dist="norm")

    ad_table = []
    for sl, cv in zip(ad_result.significance_level, ad_result.critical_values):
        rejeita = ad_result.statistic > cv
        ad_table.append(
            {"Nível (%)": sl, "Crítico": cv, "Rejeita H0": bool(rejeita)}
        )

    return {
        "N": n,
        "Shapiro-Wilk": {
            "Estatística W": float(stat_sw),
            "p-valor": float(p_sw),
            "Normal (α)": bool(p_sw >= alpha),
        },
        "Kolmogorov-Smirnov": {
            "Estatística D": float(stat_ks),
            "p-valor": float(p_ks),
            "Normal (α)": bool(p_ks >= alpha),
        },
        "Anderson-Darling": {
            "Estatística A²": float(ad_result.statistic),
            "Tabela Crítica": ad_table,
        },
    }


def get_qq_data(series: pd.Series) -> tuple[np.ndarray, np.ndarray, float, float]:
    """
    Dados para Q-Q plot (distribuição normal).

    Returns
    -------
    osm, osr, slope, intercept
        Quantis teóricos, ordenados amostrais e parâmetros da reta de referência.
    """
    s = series.dropna()
    (osm, osr), (slope, intercept, _) = stats.probplot(s, dist="norm")
    return np.asarray(osm), np.asarray(osr), float(slope), float(intercept)


def calculate_correlation_pair(x: pd.Series, y: pd.Series) -> dict[str, Any]:
    """
    Correlação de Pearson (linear) e Spearman (monotônica, ranks).

    Pearson: :math:`r = \\frac{\\sum (x_i-\\bar{x})(y_i-\\bar{y})}{(n-1)s_x s_y}`

    Spearman: correlação dos postos; robusta a outliers e não exige linearidade.
    """
    df_temp = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(df_temp) < 3:
        return {"Erro": "Amostra insuficiente (N < 3)."}
    r_p, p_p = stats.pearsonr(df_temp["x"], df_temp["y"])
    r_s, p_s = stats.spearmanr(df_temp["x"], df_temp["y"])
    return {
        "N": len(df_temp),
        "Pearson": {"R": float(r_p), "p-valor": float(p_p)},
        "Spearman": {"Rho": float(r_s), "p-valor": float(p_s)},
    }


def correlation_matrix(df: pd.DataFrame, columns: list[str], method: str = "pearson") -> pd.DataFrame:
    """
    Matriz de correlação (:math:`p \\times p`) para variáveis selecionadas.

    Parameters
    ----------
    method : {'pearson', 'spearman'}
    """
    sub = df[columns].dropna()
    if sub.shape[0] < 2:
        return pd.DataFrame()
    return sub.corr(method=method)


def test_homoscedasticity(*groups: pd.Series, center: str = "median") -> dict[str, Any]:
    """
    Homocedasticidade via Levene (robusto a não-normalidade).

    :math:`H_0: \\sigma_1^2 = \\sigma_2^2 = \\cdots`
    """
    arrays = [g.dropna().values for g in groups if len(g.dropna()) > 0]
    if len(arrays) < 2:
        return {"Erro": "São necessários pelo menos dois grupos."}
    stat, p_val = stats.levene(*arrays, center=center)
    return {
        "Teste": "Levene",
        "Estatística": float(stat),
        "p-valor": float(p_val),
        "Homocedástico (α=0.05)": bool(p_val >= 0.05),
        "Grupos": len(arrays),
    }


def compare_means_two_samples(g1: pd.Series, g2: pd.Series) -> dict[str, Any]:
    """
    Comparação de duas amostras independentes.

    - **Welch t-test**: :math:`H_0: \\mu_1 = \\mu_2` sem igualdade de variâncias.
    - **Mann-Whitney U**: não paramétrico; compara distribuições por postos.
    """
    a, b = g1.dropna(), g2.dropna()
    if len(a) < 2 or len(b) < 2:
        return {"Erro": "Cada grupo precisa de N ≥ 2."}
    t_stat, p_t = stats.ttest_ind(a, b, equal_var=False)
    u_stat, p_u = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {
        "T-Student (Welch)": {
            "Estatística t": float(t_stat),
            "p-valor": float(p_t),
            "Média G1": float(np.mean(a)),
            "Média G2": float(np.mean(b)),
        },
        "Mann-Whitney U": {
            "Estatística U": float(u_stat),
            "p-valor": float(p_u),
        },
    }


def tukey_hsd_test(values: pd.Series, groups: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """
    Comparações múltiplas Tukey HSD (após ANOVA one-way).

    Controla a taxa de erro tipo I família de comparações par a par.
    Requer ``statsmodels`` e pelo menos três observações no total.
    """
    if pairwise_tukeyhsd is None:
        return {"Erro": "Instale statsmodels: pip install statsmodels"}

    df = pd.DataFrame({"valor": values, "grupo": groups}).dropna()
    if df["grupo"].nunique() < 2:
        return {"Erro": "São necessários ≥ 2 grupos."}

    result = pairwise_tukeyhsd(
        endog=df["valor"].values,
        groups=df["grupo"].astype(str).values,
        alpha=alpha,
    )
    summary = pd.DataFrame(
        data=result._results_table.data[1:],
        columns=result._results_table.data[0],
    )
    return {
        "Tabela": summary,
        "Rejeita H0 (par)": summary[summary["reject"] == True].to_dict("records") if "reject" in summary.columns else [],
    }


def one_way_anova(values: pd.Series, groups: pd.Series) -> dict[str, Any]:
    """ANOVA one-way — pré-requisito lógico para Tukey paramétrico."""
    arrays = [values[groups == g].dropna().values for g in groups.dropna().unique()]
    arrays = [a for a in arrays if len(a) > 0]
    if len(arrays) < 2:
        return {"Erro": "Grupos insuficientes."}
    f_stat, p_val = f_oneway(*arrays)
    return {"Estatística F": float(f_stat), "p-valor": float(p_val)}


def grubbs_test(series: pd.Series, alpha: float = 0.05) -> dict[str, Any]:
    """
    Teste de Grubbs para um único outlier sob normalidade.

    :math:`G = \\max_i |x_i - \\bar{x}| / s`
    """
    s = series.dropna().values
    n = len(s)
    if n < 3:
        return {"Erro": "N mínimo = 3."}

    mean = np.mean(s)
    std = np.std(s, ddof=1)
    if std == 0:
        return {"Erro": "Desvio padrão nulo."}

    abs_diff = np.abs(s - mean)
    max_idx = int(np.argmax(abs_diff))
    g_stat = abs_diff[max_idx] / std

    t_dist = stats.t.ppf(1 - alpha / (2 * n), n - 2)
    g_crit = ((n - 1) / np.sqrt(n)) * np.sqrt(t_dist**2 / (n - 2 + t_dist**2))

    return {
        "G-Calculado": float(g_stat),
        "G-Crítico": float(g_crit),
        "Outlier Detectado": bool(g_stat > g_crit),
        "Índice": max_idx,
        "Valor": float(s[max_idx]),
        "α": alpha,
    }


def chauvenet_criterion(series: pd.Series) -> dict[str, Any]:
    """
    Critério de Chauvenet: rejeita pontos com :math:`P(|Z|>|z_i|) \\cdot N < 0{,}5`.
    """
    s = series.dropna().values
    n = len(s)
    if n < 3:
        return {"Erro": "N mínimo = 3."}

    mean = np.mean(s)
    std = np.std(s, ddof=1)
    if std == 0:
        return {"Erro": "Desvio padrão nulo."}

    z_scores = np.abs(s - mean) / std
    probs = 2 * (1 - stats.norm.cdf(z_scores))
    criterion = probs * n
    outliers_idx = np.where(criterion < 0.5)[0]

    return {
        "Quantidade Outliers": int(len(outliers_idx)),
        "Índices": outliers_idx.tolist(),
        "Valores Outliers": s[outliers_idx].tolist(),
        "Critério (P·N)": criterion[outliers_idx].tolist() if len(outliers_idx) else [],
    }


def histogram_curve_data(series: pd.Series, bins: int = 30) -> pd.DataFrame:
    """Dados tabulares do histograma + curva normal sobreposta."""
    s = series.dropna()
    counts, edges = np.histogram(s, bins=bins, density=True)
    centers = 0.5 * (edges[:-1] + edges[1:])
    x_grid = np.linspace(s.min(), s.max(), 200)
    pdf = stats.norm.pdf(x_grid, np.mean(s), np.std(s, ddof=1))
    hist_df = pd.DataFrame({"bin_center": centers, "density": counts})
    curve_df = pd.DataFrame({"x": x_grid, "normal_pdf": pdf})
    return hist_df, curve_df


def qq_plot_dataframe(osm: np.ndarray, osr: np.ndarray, slope: float, intercept: float) -> pd.DataFrame:
    """Pontos e reta teórica do Q-Q plot para exportação."""
    line_x = np.linspace(osm.min(), osm.max(), 50)
    line_y = slope * line_x + intercept
    pts = pd.DataFrame({"quantil_teorico": osm, "valor_ordenado": osr})
    line = pd.DataFrame({"quantil_teorico": line_x, "reta_normal": line_y})
    return pts, line
