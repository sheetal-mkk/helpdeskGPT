# run_all.ps1: reproduce every HelpDeskGPT result with one command.
#
# Run it from this folder, with Ollama open:
#     powershell -ExecutionPolicy Bypass -File .\run_all.ps1           # full run (about 1.5 hours)
#     powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -Quick    # 2 tries per question (about 15 minutes)
#
# What it does:
#   1. installs the libraries          2. rebuilds the knowledge base
#   3. runs the 23 automated tests     4. runs the full eval grid
# Results end up in results\summary.md and results\results.json.

param([switch]$Quick)

$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }      # no venv here: use the normal Python
$runs = if ($Quick) { 2 } else { 10 }

function Step($title, [scriptblock]$action) {
    Write-Host "`n=== $title ===" -ForegroundColor Cyan
    & $action
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Stopped: '$title' failed (exit code $LASTEXITCODE)." -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Step "1/4 Install libraries" { & $python -m pip install --quiet -r requirements.txt pytest }
Step "2/4 Build the knowledge base" { & $python ingest.py }
Step "3/4 Automated security tests" { & $python -m pytest -q }
Step "4/4 Eval grid ($runs tries per question)" {
    & $python eval.py --runs $runs --rules basic hardened --design open secure --guardrail off on
}

Write-Host "`nAll done. Open results\summary.md to see the tables." -ForegroundColor Green
