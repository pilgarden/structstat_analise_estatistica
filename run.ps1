# Executa o StructStat: Analise Estatistica localmente
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

if (-not (Test-Path (Join-Path $Root ".venv\Scripts\python.exe"))) {
    Write-Host "Criando ambiente virtual..." -ForegroundColor Yellow
    python -m venv .venv
    & (Join-Path $Root ".venv\Scripts\pip.exe") install -r requirements.txt
}

$streamlit = Join-Path $Root ".venv\Scripts\streamlit.exe"
if (-not (Test-Path $streamlit)) {
    & (Join-Path $Root ".venv\Scripts\pip.exe") install -r requirements.txt
}

Write-Host ""
Write-Host "Iniciando StructStat..." -ForegroundColor Cyan
Write-Host "Se o navegador nao abrir sozinho, acesse: http://localhost:8501" -ForegroundColor Yellow
Write-Host "Para encerrar: Ctrl+C neste terminal." -ForegroundColor DarkGray
Write-Host ""

& $streamlit run app.py --server.headless false --browser.gatherUsageStats false
