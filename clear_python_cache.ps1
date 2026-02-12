# Clear Python Cache Script
# Removes all __pycache__ directories and .pyc files to prevent old bytecode from being used

Write-Host "Clearing Python bytecode cache..." -ForegroundColor Cyan

# Remove all __pycache__ directories
Get-ChildItem -Path . -Recurse -Directory -Filter "__pycache__" | ForEach-Object {
    Write-Host "Removing: $($_.FullName)" -ForegroundColor Yellow
    Remove-Item -Path $_.FullName -Recurse -Force
}

# Remove all .pyc files
Get-ChildItem -Path . -Recurse -File -Filter "*.pyc" | ForEach-Object {
    Write-Host "Removing: $($_.FullName)" -ForegroundColor Yellow
    Remove-Item -Path $_.FullName -Force
}

Write-Host "Python cache cleared successfully!" -ForegroundColor Green
