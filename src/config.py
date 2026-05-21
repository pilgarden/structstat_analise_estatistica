"""
Configurações dimensionais e metadados do módulo StructStat: Análise Estatística.

As funções em ``metrics.py`` operam sobre grandezas adimensionais (valores brutos).
A conversão de unidades é responsabilidade da camada de apresentação (``app.py``).
"""

from __future__ import annotations

APP_VERSION = "1.0"
APP_MONTH_YEAR = "Mai/2026"
MODULE_TITLE = "StructStat: Análise Estatística"

# Grandezas usuais em engenharia de estruturas (rótulos para eixos na UI)
GRANDEZAS_UNIDADES: dict[str, list[str]] = {
    "Força": ["N", "kN", "MN"],
    "Deslocamento": ["mm", "cm", "m"],
    "Momento": ["N·mm", "kN·m", "MN·m"],
    "Tensão": ["Pa", "kPa", "MPa", "GPa"],
    "Deformação": ["‰", "mm/m", "adimensional"],
    "Outro": [""],
}

ALPHA_PADRAO = 0.05


def calcular_fator_conversao(unidade_origem: str, unidade_destino: str) -> float:
    """
    Retorna o fator multiplicativo para converter valores entre unidades compatíveis.

    Parameters
    ----------
    unidade_origem : str
        Unidade de entrada (ex.: ``kN``).
    unidade_destino : str
        Unidade de saída (ex.: ``N``).

    Returns
    -------
    float
        Fator ``valor_destino = valor_origem * fator``.
    """
    mapa_forca = {"N": 1.0, "kN": 1e3, "MN": 1e6}
    mapa_desloc = {"mm": 1.0, "cm": 10.0, "m": 1000.0}
    mapa_tensao = {"Pa": 1.0, "kPa": 1e3, "MPa": 1e6, "GPa": 1e9}

    for mapa in (mapa_forca, mapa_desloc, mapa_tensao):
        if unidade_origem in mapa and unidade_destino in mapa:
            return mapa[unidade_origem] / mapa[unidade_destino]
    return 1.0
