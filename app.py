"""
StructStat: Análise Estatística — controlador Streamlit (Clean Architecture).

Orquestra upload, filtros, abas analíticas e exportação PDF.
Lógica matemática: ``src.metrics`` | Gráficos: ``src.visualization`` | ETL: ``src.data_processing``.

Executar na raiz do repositório: ``streamlit run app.py``
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

# Garante imports ``src.*`` ao executar via Streamlit (raiz do repositório no PYTHONPATH)
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pandas as pd
import streamlit as st

from src import metrics
from src.config import APP_MONTH_YEAR, APP_VERSION, MODULE_TITLE
from src.data_processing import apply_filters, get_numeric_columns, load_data
from src.report_generator import generate_statistical_pdf
from src.ui_helpers import (
    download_plot_bundle,
    render_plot_config_sidebar,
    render_sidebar_footer,
    show_plotly,
)
from src.visualization import (
    plot_boxplot,
    plot_correlation_heatmap,
    plot_histogram,
    plot_qq,
    plot_scatter,
)

st.set_page_config(page_title=MODULE_TITLE, layout="wide", page_icon="📊")

# --- Estado ---
for key, default in (
    ("raw_data", None),
    ("filtered_data", None),
    ("filters", []),
    ("pdf_bytes", None),
):
    if key not in st.session_state:
        st.session_state[key] = default


def check_data() -> bool:
    if st.session_state.filtered_data is None or st.session_state.filtered_data.empty:
        st.warning("Carregue dados na aba **Dados e Filtros** e verifique se o filtro não esvaziou o conjunto.")
        return False
    return True


# --- Sidebar ---
with st.sidebar:
    plot_config = render_plot_config_sidebar()
    st.divider()
    st.header("📄 Relatório PDF")
    with st.expander("Conteúdo do relatório", expanded=False):
        st.caption("Inclui amostra dos dados, descritiva, normalidade, correlação e comparações configuradas nas abas.")
    if st.button("Gerar relatório PDF", use_container_width=True):
        if not check_data():
            st.session_state.pdf_bytes = None
        else:
            try:
                meta = {
                    "n_filtros": len(st.session_state.filters),
                    "var_norm": st.session_state.get("last_var_norm"),
                    "x_cols": st.session_state.get("last_x_cols", []),
                    "y_cols": st.session_state.get("last_y_cols", []),
                    "group_col": st.session_state.get("last_group_col"),
                    "val_col": st.session_state.get("last_val_col"),
                    "group1": st.session_state.get("last_group1"),
                    "group2": st.session_state.get("last_group2"),
                }
                st.session_state.pdf_bytes = generate_statistical_pdf(
                    st.session_state.filtered_data, meta
                )
                st.success("PDF gerado.")
            except Exception as exc:
                st.error(f"Falha ao gerar PDF: {exc}")
                st.session_state.pdf_bytes = None
    if st.session_state.pdf_bytes:
        st.download_button(
            "⬇️ Baixar relatório PDF",
            data=st.session_state.pdf_bytes,
            file_name="StructStat_Analise_Estatistica.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    render_sidebar_footer(APP_VERSION, APP_MONTH_YEAR)

st.title(f"📊 {MODULE_TITLE}")

tab_data, tab_desc, tab_norm, tab_corr, tab_comp = st.tabs(
    [
        "📥 Dados e Filtros",
        "📊 Descritiva",
        "🔔 Normalidade e Outliers",
        "🔗 Correlação",
        "⚖️ Médias e Variâncias",
    ]
)

# ================= TAB 1 =================
with tab_data:
    st.header("Upload e subconjuntos")
    uploaded = st.file_uploader("Excel ou CSV", type=["csv", "xls", "xlsx"])

    if uploaded is not None:
        try:
            file_id = f"{uploaded.name}:{getattr(uploaded, 'size', 0)}"
            if st.session_state.get("upload_file_id") != file_id:
                uploaded.seek(0)
                st.session_state.raw_data = load_data(uploaded, uploaded.name)
                st.session_state.filtered_data = st.session_state.raw_data.copy()
                st.session_state.filters = []
                st.session_state.upload_file_id = file_id
            st.success(f"Arquivo carregado: **{uploaded.name}** ({st.session_state.raw_data.shape[0]} linhas)")
        except Exception as exc:
            st.error(f"Erro no carregamento: {exc}")

    if st.session_state.raw_data is not None:
        df_raw = st.session_state.raw_data
        with st.expander("Motor de filtros avançados", expanded=True):
            ops = [
                "Igual a",
                "Igual a (lista)",
                "Diferente de",
                "Maior que",
                "Menor que",
                "Maior ou igual",
                "Menor ou igual",
                "Começa com (String)",
                "Contém (String)",
                "Primeiros N dígitos (String)",
            ]
            c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 2, 1])
            sel_col = c1.selectbox("Coluna", df_raw.columns, key="filt_col")
            sel_op = c2.selectbox("Operação", ops, key="filt_op")
            sel_val = c3.text_input("Valor", key="filt_val", help="Lista: 800, 100 | Prefixo: ABC")
            n_digits = 3
            if sel_op == "Primeiros N dígitos (String)":
                n_digits = c4.number_input("N dígitos", 1, 10, 3, key="filt_nd")
            if c5.button("➕", help="Adicionar filtro"):
                entry = {"col": sel_col, "op": sel_op, "val": sel_val}
                if sel_op == "Primeiros N dígitos (String)":
                    entry["n_digits"] = int(n_digits)
                st.session_state.filters.append(entry)
                st.session_state.filtered_data = apply_filters(df_raw, st.session_state.filters)
                st.rerun()

            if st.session_state.filters:
                st.markdown("**Filtros ativos**")
                for i, f in enumerate(st.session_state.filters):
                    cc1, cc2 = st.columns([9, 1])
                    extra = f" (N={f.get('n_digits')})" if f.get("n_digits") else ""
                    cc1.info(f"{f['col']} — {f['op']} — '{f['val']}'{extra}")
                    if cc2.button("❌", key=f"rm_f_{i}"):
                        st.session_state.filters.pop(i)
                        st.session_state.filtered_data = apply_filters(df_raw, st.session_state.filters)
                        st.rerun()
                if st.button("Limpar todos os filtros"):
                    st.session_state.filters = []
                    st.session_state.filtered_data = df_raw.copy()
                    st.rerun()

        st.subheader("Pré-visualização")
        st.dataframe(st.session_state.filtered_data, use_container_width=True, height=360)
        buf = io.StringIO()
        st.session_state.filtered_data.to_csv(buf, index=False, encoding="utf-8-sig")
        st.download_button(
            "⬇️ Exportar subconjunto (CSV)",
            buf.getvalue(),
            "dados_filtrados.csv",
            "text/csv",
            key="dl_filtered",
        )

# ================= TAB 2 =================
with tab_desc:
    if check_data():
        df = st.session_state.filtered_data
        num_cols = get_numeric_columns(df)
        if not num_cols:
            st.error("Nenhuma coluna numérica encontrada.")
        else:
            left, right = st.columns([1, 2])
            with left:
                var_sel = st.selectbox("Variável", num_cols, key="desc_var")
                with st.expander("Unidade no eixo (opcional)"):
                    unidade = st.text_input("Sufixo do eixo X", value="", key="desc_unit")
                stats_dict = metrics.get_descriptive_stats(df[var_sel])
                st.dataframe(
                    pd.DataFrame(list(stats_dict.items()), columns=["Métrica", "Valor"]),
                    use_container_width=True,
                    hide_index=True,
                )
            with right:
                cfg = plot_config.copy()
                e1, e2, e3 = st.columns(3)
                x_label = var_sel + (f" ({unidade})" if unidade else "")
                cfg["x_title"] = e1.text_input("Eixo X", x_label, key="hist_x")
                cfg["y_title"] = e2.text_input("Eixo Y", "Densidade", key="hist_y")
                cfg["title"] = e3.text_input("Título", "Histograma e curva normal", key="hist_t")
                hist_tab, box_tab = st.tabs(["Histograma", "Boxplot"])

                with hist_tab:
                    try:
                        fig_h, data_h = plot_histogram(df[var_sel], cfg, bins=int(cfg.get("bins", 30)))
                        show_plotly(fig_h, "hist_main")
                        download_plot_bundle(fig_h, data_h, "histograma", "hist")
                    except Exception as exc:
                        st.error(f"Erro no histograma: {exc}")

                with box_tab:
                    st.caption("Boxplot univariado (todos os valores da variável).")
                    cfg_b = cfg.copy()
                    cfg_b["x_title"] = st.text_input("Eixo X (box)", "Amostra", key="box_x")
                    cfg_b["y_title"] = st.text_input("Eixo Y (box)", x_label, key="box_y")
                    df_box = pd.DataFrame({"Amostra": ["Total"] * len(df), var_sel: df[var_sel]})
                    try:
                        fig_b, data_b = plot_boxplot(df_box, "Amostra", var_sel, cfg_b)
                        show_plotly(fig_b, "box_uni")
                        download_plot_bundle(fig_b, data_b, "boxplot", "box")
                    except Exception as exc:
                        st.error(f"Erro no boxplot: {exc}")

# ================= TAB 3 =================
with tab_norm:
    if check_data():
        df = st.session_state.filtered_data
        num_cols = get_numeric_columns(df)
        if not num_cols:
            st.error("Sem colunas numéricas.")
        else:
            var_norm = st.selectbox("Variável", num_cols, key="norm_var")
            st.session_state.last_var_norm = var_norm
            col_o, col_n = st.columns(2)

            with col_o:
                st.subheader("Outliers")
                with st.expander("📚 Quando usar Grubbs e Chauvenet"):
                    st.markdown(
                        """
                        - **Grubbs:** pressupõe normalidade e detecta **um** outlier por vez; sensível em amostras pequenas.
                        - **Chauvenet:** critério empírico da engenharia (:math:`P\\cdot N < 0{,}5`); não substitui diagnóstico físico do ensaio.
                        - **Limitação:** múltiplos outliers exigem procedimentos iterativos ou métodos robustos (MAD, IQR).
                        """
                    )
                try:
                    st.json(metrics.grubbs_test(df[var_norm]))
                    st.json(metrics.chauvenet_criterion(df[var_norm]))
                except Exception as exc:
                    st.error(str(exc))

            with col_n:
                st.subheader("Normalidade")
                with st.expander("📚 Limitações dos testes"):
                    st.markdown(
                        """
                        | Teste | Uso recomendado | Limitação |
                        |-------|-----------------|-----------|
                        | **Shapiro-Wilk** | :math:`n < 50`, alta potência | Rejeita pequenos desvios em :math:`n` grande |
                        | **Kolmogorov-Smirnov** | amostras moderadas | Parâmetros estimados da própria amostra reduzem poder |
                        | **Anderson-Darling** | ênfase nas caudas (confiabilidade) | Não fornece p-valor único; compare :math:`A^2` com tabela |
                        | **Q-Q plot** | diagnóstico visual | Subjetivo; complementa testes |
                        """
                    )
                try:
                    res = metrics.calculate_normality(df[var_norm])
                    sw = res.get("Shapiro-Wilk", {})
                    ks = res.get("Kolmogorov-Smirnov", {})
                    ad = res.get("Anderson-Darling", {})
                    st.metric("Shapiro-Wilk p", f"{sw.get('p-valor', 0):.4e}")
                    st.metric("KS p", f"{ks.get('p-valor', 0):.4e}")
                    st.write(f"Anderson-Darling A² = **{ad.get('Estatística A²', 0):.4f}**")
                    if ad.get("Tabela Crítica"):
                        st.dataframe(pd.DataFrame(ad["Tabela Crítica"]), hide_index=True)

                    osm, osr, slope, intercept = metrics.get_qq_data(df[var_norm])
                    cfg_q = plot_config.copy()
                    cfg_q["title"] = "Q-Q Plot"
                    fig_q, data_q = plot_qq(osm, osr, slope, intercept, cfg_q)
                    show_plotly(fig_q, "qq_main")
                    download_plot_bundle(fig_q, data_q, "qqplot", "qq")
                except Exception as exc:
                    st.error(f"Erro: {exc}")

# ================= TAB 4 =================
with tab_corr:
    if check_data():
        df = st.session_state.filtered_data
        num_cols = get_numeric_columns(df)
        if len(num_cols) < 2:
            st.error("São necessárias pelo menos duas variáveis numéricas.")
        else:
            with st.expander("📚 Pearson vs Spearman"):
                st.markdown(
                    """
                    - **Pearson:** associação **linear**; sensível a outliers; assume variáveis contínuas.
                    - **Spearman:** associação **monotônica** (ranks); indicada para ordinais ou distribuições assimétricas.
                    - Correlação **não implica** causalidade nem adequação de modelo estrutural.
                    """
                )
            c_mode, = st.columns(1)
            mode = c_mode.radio("Visualização", ["Par único", "Matriz (heatmap)", "Painel X×Y"], horizontal=True)

            cx = st.multiselect("Variáveis em X", num_cols, default=num_cols[:1], key="corr_x_multi")
            cy = st.multiselect("Variáveis em Y", num_cols, default=num_cols[1:2] if len(num_cols) > 1 else num_cols[:1], key="corr_y_multi")
            st.session_state.last_x_cols = cx
            st.session_state.last_y_cols = cy

            if mode == "Par único" and cx and cy:
                x_var, y_var = st.selectbox("X", cx, key="pair_x"), st.selectbox("Y", cy, key="pair_y")
                try:
                    corr = metrics.calculate_correlation_pair(df[x_var], df[y_var])
                    m1, m2 = st.columns(2)
                    m1.metric("Pearson R", f"{corr['Pearson']['R']:.4f}", help=f"p = {corr['Pearson']['p-valor']:.2e}")
                    m2.metric("Spearman ρ", f"{corr['Spearman']['Rho']:.4f}", help=f"p = {corr['Spearman']['p-valor']:.2e}")
                    cfg_s = plot_config.copy()
                    cfg_s["x_title"] = st.text_input("Eixo X", x_var, key="sc_x")
                    cfg_s["y_title"] = st.text_input("Eixo Y", y_var, key="sc_y")
                    fig_s, data_s = plot_scatter(df, x_var, y_var, cfg_s)
                    show_plotly(fig_s, "scatter_main")
                    download_plot_bundle(fig_s, data_s, "correlacao_dispersao", "sc")
                except Exception as exc:
                    st.error(str(exc))

            elif mode == "Matriz (heatmap)":
                cols = list(dict.fromkeys(cx + cy))
                if len(cols) >= 2:
                    t1, t2 = st.tabs(["Pearson", "Spearman"])
                    for tab, method in ((t1, "pearson"), (t2, "spearman")):
                        with tab:
                            cm = metrics.correlation_matrix(df, cols, method)
                            cfg_h = plot_config.copy()
                            cfg_h["title"] = f"Correlação ({method})"
                            fig_h, data_h = plot_correlation_heatmap(cm, cfg_h, method)
                            show_plotly(fig_h, f"heat_{method}")
                            download_plot_bundle(fig_h, data_h, f"matriz_{method}", f"h_{method}")

            elif mode == "Painel X×Y" and cx and cy:
                from src.visualization import plot_pairwise_scatter_matrix

                cfg_p = plot_config.copy()
                fig_p, data_p = plot_pairwise_scatter_matrix(df, cx, cy, cfg_p)
                show_plotly(fig_p, "panel_xy")
                download_plot_bundle(fig_p, data_p, "painel_correlacao", "panel")

# ================= TAB 5 =================
with tab_comp:
    if check_data():
        df = st.session_state.filtered_data
        st.subheader("Homocedasticidade e comparação de médias")
        gcol = st.selectbox("Coluna de grupos", df.columns, key="cmp_grp")
        vcols = get_numeric_columns(df)
        if not vcols:
            st.error("Sem coluna numérica de resposta.")
        else:
            vcol = st.selectbox("Coluna de valores", vcols, key="cmp_val")
            groups = df[gcol].dropna().unique().tolist()
            st.session_state.last_group_col = gcol
            st.session_state.last_val_col = vcol

            with st.expander("📚 Guia de testes"):
                st.markdown(
                    """
                    | Procedimento | Hipótese | Quando usar | Limitação |
                    |--------------|----------|-------------|-----------|
                    | **Levene** | variâncias iguais | antes de ANOVA/t pareado clássico | pode falhar com assimetria extrema |
                    | **Welch t** | médias iguais (2 grupos) | dados aprox. normais | não controla múltiplas comparações |
                    | **Mann-Whitney** | distribuições iguais (ranks) | não normal / ordinais | perde potência se normalidade vale |
                    | **ANOVA + Tukey** | ≥3 grupos, pós-ANOVA | comparações múltiplas com FWER | exige normalidade e homocedasticidade aproximadas |
                    """
                )

            if len(groups) < 2:
                st.error("A coluna de grupos precisa de pelo menos duas categorias.")
            else:
                sub_tabs = st.tabs(["Duas amostras", "Múltiplos grupos (Tukey)"])
                with sub_tabs[0]:
                    c1, c2 = st.columns(2)
                    g1 = c1.selectbox("Grupo 1", groups, index=0, key="g1")
                    g2 = c2.selectbox("Grupo 2", groups, index=min(1, len(groups) - 1), key="g2")
                    st.session_state.last_group1 = g1
                    st.session_state.last_group2 = g2
                    if g1 != g2:
                        s1 = df.loc[df[gcol] == g1, vcol]
                        s2 = df.loc[df[gcol] == g2, vcol]
                        try:
                            homo = metrics.test_homoscedasticity(s1, s2)
                            means = metrics.compare_means_two_samples(s1, s2)
                            st.write("**Levene (homocedasticidade)**", homo)
                            st.write("**Welch t**", means["T-Student (Welch)"])
                            st.write("**Mann-Whitney**", means["Mann-Whitney U"])
                            cfg_box = plot_config.copy()
                            cfg_box["x_title"] = gcol
                            cfg_box["y_title"] = vcol
                            df_two = df[df[gcol].isin([g1, g2])]
                            fig_box, data_box = plot_boxplot(df_two, gcol, vcol, cfg_box)
                            show_plotly(fig_box, "box_cmp")
                            download_plot_bundle(fig_box, data_box, "boxplot_grupos", "box_cmp")
                        except Exception as exc:
                            st.error(str(exc))
                    else:
                        st.warning("Selecione grupos distintos.")

                with sub_tabs[1]:
                    if len(groups) < 3:
                        st.info("Tukey HSD requer três ou mais grupos distintos.")
                    else:
                        sel_groups = st.multiselect("Grupos incluídos", groups, default=groups, key="tukey_grp")
                        df_t = df[df[gcol].isin(sel_groups)]
                        try:
                            anova = metrics.one_way_anova(df_t[vcol], df_t[gcol])
                            st.write("**ANOVA one-way**", anova)
                            tukey = metrics.tukey_hsd_test(df_t[vcol], df_t[gcol])
                            if "Tabela" in tukey:
                                st.dataframe(tukey["Tabela"], use_container_width=True)
                                st.download_button(
                                    "⬇️ Tukey (CSV)",
                                    tukey["Tabela"].to_csv(index=False).encode("utf-8-sig"),
                                    "tukey_hsd.csv",
                                    "text/csv",
                                    key="dl_tukey",
                                )
                            else:
                                st.warning(tukey.get("Erro", "Sem resultado."))
                            fig_m, data_m = plot_boxplot(df_t, gcol, vcol, plot_config)
                            show_plotly(fig_m, "box_multi")
                            download_plot_bundle(fig_m, data_m, "boxplot_multi", "box_m")
                        except Exception as exc:
                            st.error(str(exc))
