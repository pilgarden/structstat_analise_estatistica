"""
ETL e filtragem de subconjuntos — camada agnóstica à interface Streamlit.
"""

from __future__ import annotations

import pandas as pd


def load_data(file_bytes, file_name: str) -> pd.DataFrame:
    """
    Carrega CSV ou Excel a partir de bytes e nome de arquivo.

    Parameters
    ----------
    file_bytes : file-like
        Buffer do arquivo enviado pelo usuário.
    file_name : str
        Nome original (define o parser).

    Returns
    -------
    pd.DataFrame

    Raises
    ------
    ValueError
        Formato não suportado ou falha de leitura.
    """
    name = file_name.lower()
    if name.endswith(".csv"):
        try:
            df = pd.read_csv(file_bytes)
            if df.shape[1] == 1:
                file_bytes.seek(0)
                df = pd.read_csv(file_bytes, sep=";")
            return df
        except Exception as exc:
            raise ValueError(f"Erro ao ler CSV: {exc}") from exc
    if name.endswith((".xls", ".xlsx")):
        try:
            return pd.read_excel(file_bytes)
        except Exception as exc:
            raise ValueError(f"Erro ao ler Excel: {exc}") from exc
    raise ValueError("Formato não suportado. Use CSV ou Excel (.xls, .xlsx).")


def apply_filters(df: pd.DataFrame, filters: list[dict]) -> pd.DataFrame:
    """
    Aplica filtros sequenciais para análise de subconjuntos.

    Operações suportadas (chave ``op``):
    - ``Igual a`` / ``Diferente de``
    - ``Igual a (lista)`` — valores separados por vírgula (ex.: ``800, 100``)
    - ``Maior que`` / ``Menor que`` / ``Maior ou igual`` / ``Menor ou igual``
    - ``Começa com (String)`` / ``Contém (String)``
    - ``Primeiros N dígitos (String)`` — exige ``n_digits`` no filtro

    Parameters
    ----------
    df : pd.DataFrame
        Dados brutos.
    filters : list[dict]
        Cada item: ``{'col', 'op', 'val', 'n_digits'?}``.

    Returns
    -------
    pd.DataFrame
        Subconjunto filtrado.
    """
    out = df.copy()
    for f in filters:
        col = f.get("col")
        op = f.get("op")
        val = f.get("val", "")
        if col not in out.columns:
            continue

        series = out[col]

        try:
            if op == "Igual a":
                out = _eq_scalar(out, col, val, series)
            elif op == "Igual a (lista)":
                tokens = [t.strip() for t in str(val).split(",") if t.strip()]
                if not tokens:
                    continue
                mask = series.astype(str).isin(tokens) | series.isin(_try_numeric_list(tokens))
                out = out[mask]
            elif op == "Diferente de":
                out = out[series.astype(str) != str(val)]
            elif op == "Maior que":
                out = out[_to_numeric(series) > float(val)]
            elif op == "Menor que":
                out = out[_to_numeric(series) < float(val)]
            elif op == "Maior ou igual":
                out = out[_to_numeric(series) >= float(val)]
            elif op == "Menor ou igual":
                out = out[_to_numeric(series) <= float(val)]
            elif op == "Começa com (String)":
                out = out[series.astype(str).str.startswith(str(val), na=False)]
            elif op == "Contém (String)":
                out = out[series.astype(str).str.contains(str(val), na=False, regex=False)]
            elif op == "Primeiros N dígitos (String)":
                n = int(f.get("n_digits", 3))
                prefix = str(val)[:n]
                out = out[series.astype(str).str[:n] == prefix]
        except (ValueError, TypeError):
            continue
    return out


def _eq_scalar(df: pd.DataFrame, col: str, val: str, series: pd.Series) -> pd.DataFrame:
    numeric = _to_numeric(series)
    try:
        v = float(val)
        return df[(numeric == v) | (series.astype(str) == str(val))]
    except ValueError:
        return df[series.astype(str) == str(val)]


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _try_numeric_list(tokens: list[str]) -> list:
    out = []
    for t in tokens:
        try:
            out.append(float(t))
        except ValueError:
            pass
    return out


def get_numeric_columns(df: pd.DataFrame) -> list[str]:
    """Retorna nomes das colunas numéricas."""
    return df.select_dtypes(include="number").columns.tolist()
