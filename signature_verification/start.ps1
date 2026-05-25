#!/usr/bin/env pwsh

# SigVerify - Start Backend and Frontend Servers
# This PowerShell script starts both the FastAPI backend and Next.js frontend

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "    SigVerify System Startup" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if running from correct directory
if (-not (Test-Path "backend")) {
    Write-Host "Error: Please run this script from the signature_verification directory" -ForegroundColor Red
    Write-Host "Expected: signature_verification\start.ps1" -ForegroundColor Red
    Exit 1
}

Write-Host "Starting SigVerify system..." -ForegroundColor Yellow
Write-Host ""

# Start Backend
Write-Host "[1/2] Starting FastAPI Backend on http://localhost:8000" -ForegroundColor Green
$backendPath = Join-Path -Path (Get-Location) -ChildPath "backend"
Start-Process -FilePath "cmd.exe" -ArgumentList "/k cd $backendPath && python main.py"
Start-Sleep -Seconds 3

# Start Frontend
Write-Host "[2/2] Starting Next.js Frontend on http://localhost:3000" -ForegroundColor Green
$frontendPath = Join-Path -Path (Get-Location) -ChildPath "frontend"
Start-Process -FilePath "cmd.exe" -ArgumentList "/k cd $frontendPath && npm run dev"

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "    Servers Starting..." -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Note: It may take a few moments for servers to fully start." -ForegroundColor Yellow
Write-Host "Press Ctrl+C in each terminal to stop the servers." -ForegroundColor Yellow
Write-Host ""

Start-Sleep -Seconds 5
