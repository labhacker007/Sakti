param(
  [switch]$Build
)

$cmd = "docker-compose up -d"
if ($Build) { $cmd = "docker-compose up --build -d" }

Write-Host "Starting Sakti stack..." -ForegroundColor Cyan
Invoke-Expression $cmd

Write-Host "Backend: http://localhost:8000" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Green
