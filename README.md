# StructStat — Análise Estatística

Dashboard interativo em **Python / Streamlit** para análise exploratória de dados e testes estatísticos aplicados à engenharia de estruturas.

> Repositório **independente** do módulo StructStat de avaliação de modelos. Cada programa possui seu próprio repositório e deploy.

## Funcionalidades

- Upload de dados (CSV / Excel)
- Filtros avançados de subconjuntos (valores múltiplos, prefixos de string, etc.)
- Estatística descritiva, histogramas com curva normal e boxplots
- Normalidade (Shapiro-Wilk, Kolmogorov-Smirnov, Anderson-Darling, Q-Q)
- Correlação (Pearson / Spearman) com seleção de variáveis X e Y
- Homocedasticidade (Levene), comparação de médias (Welch, Mann-Whitney, Tukey)
- Detecção de outliers (Grubbs, Chauvenet)
- Exportação CSV dos gráficos e relatório PDF
- Gráficos Plotly configuráveis para publicações (fonte, mm, fundo claro/escuro)

## Estrutura do projeto

```
StructStat-Analise-Estatistica/
├── app.py                 # Entrada Streamlit (orquestrador)
├── requirements.txt
├── packages.txt           # Streamlit Cloud (opcional)
├── run.ps1 / run.sh       # Atalhos locais
├── .streamlit/config.toml
└── src/
    ├── config.py          # Metadados e unidades
    ├── data_processing.py # ETL e filtros
    ├── metrics.py         # Núcleo estatístico
    ├── visualization.py   # Plotly
    ├── ui_helpers.py      # Componentes de interface
    └── report_generator.py
```

## Execução local

### Pré-requisitos

- Python 3.10 ou superior
- `pip`

### Windows (PowerShell)

```powershell
cd StructStat-Analise-Estatistica
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Ou use o atalho:

```powershell
.\run.ps1
```

### Linux / macOS

```bash
cd StructStat-Analise-Estatistica
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Abra o endereço exibido no terminal (geralmente `http://localhost:8501`).

## Publicar no GitHub

```powershell
cd StructStat-Analise-Estatistica
git init
git add .
git commit -m "Initial commit: StructStat Análise Estatística"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/structstat-analise-estatistica.git
git push -u origin main
```

Substitua `SEU_USUARIO` e o nome do repositório conforme sua conta.

## Deploy no Streamlit Community Cloud

1. Envie este repositório para o GitHub (branch `main`).
2. Acesse [share.streamlit.io](https://share.streamlit.io) e conecte o repositório.
3. Configure:
   - **Main file path:** `app.py`
   - **Python version:** **3.11** (o arquivo `.python-version` já fixa isso)
4. O Cloud instalará automaticamente `requirements.txt`.

**Checklist obrigatório no deploy (evita 99% dos erros):**

1. **Remova `packages.txt` do repositório** — comentários viram pacotes `apt` fictícios (`Unable to locate package #`, `Dependências`, etc.):
   ```powershell
   git rm packages.txt
   git commit -m "fix: remove packages.txt invalido para Streamlit Cloud"
   git push
   ```
2. **Python 3.11 no painel do Streamlit Cloud:** *App settings → General → Python version → 3.11* (não use 3.14: o `pillow` compila do fonte e falha).
3. Confirme que existem `.python-version` (3.11.9) e `pyproject.toml` (`requires-python < 3.13`) no repositório.
4. Após o push: **Manage app → Reboot app**.

Se o deploy falhar, abra **Manage app → Logs** e verifique se ainda aparece `packages.txt` ou `Python 3.14`.

Não é necessário arquivo `secrets.toml` para o uso básico (dados enviados pelo usuário na interface).

## Autoria

Desenvolvido por **Pedro Jardim** — StructStat v1.0 (Mai/2026).
