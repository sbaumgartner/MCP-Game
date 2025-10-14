# MCP MUD Game Startup Script
# This script starts all services in the correct order

Write-Host "Starting MCP MUD Game System" -ForegroundColor Cyan
Write-Host "===============================" -ForegroundColor Cyan

# Step 1: Stop any existing containers
Write-Host "`nStopping existing containers..." -ForegroundColor Yellow
docker-compose down

# Step 2: Start infrastructure services first
Write-Host "`nStarting infrastructure services..." -ForegroundColor Yellow
docker-compose up -d dynamodb-local rabbitmq ollama

# Step 3: Wait for services to be ready
Write-Host "`nWaiting for services to initialize..." -ForegroundColor Yellow
Write-Host "Waiting 15 seconds for RabbitMQ and Ollama to be ready..."
Start-Sleep -Seconds 15

# Step 4: Check if Ollama model is available
Write-Host "`nChecking Ollama model..." -ForegroundColor Yellow
try {
    $models = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -Method GET -TimeoutSec 10
    $hasLlama = $models.models | Where-Object { $_.name -like "*llama3.2*" }
    
    if (-not $hasLlama) {
        Write-Host "Pulling llama3.2 model (this may take a while)..." -ForegroundColor Yellow
        docker exec ollama ollama pull llama3.2
    } else {
        Write-Host "llama3.2 model already available" -ForegroundColor Green
    }
} catch {
    Write-Host "Could not check Ollama models, continuing anyway..." -ForegroundColor Yellow
}

# Step 5: Start MCP server
Write-Host "`nStarting MCP game server..." -ForegroundColor Yellow
docker-compose up -d --build mcp-mud-server

# Step 6: Wait for MCP server to be ready
Write-Host "`nWaiting for MCP server to initialize..." -ForegroundColor Yellow
$maxAttempts = 12
$attempt = 0
$mcpReady = $false

while ($attempt -lt $maxAttempts -and -not $mcpReady) {
    $attempt++
    Write-Host "Attempt $attempt/$maxAttempts..." -NoNewline
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8080/health" -Method GET -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host " MCP Server is ready!" -ForegroundColor Green
            $mcpReady = $true
        }
    } catch {
        Write-Host " Not ready yet..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
}

if (-not $mcpReady) {
    Write-Host "MCP Server failed to start properly. Check logs with: docker-compose logs mcp-mud-server" -ForegroundColor Red
    exit 1
}

# Step 7: Start n8n services
Write-Host "`nStarting n8n agent services..." -ForegroundColor Yellow
docker-compose up -d n8n-base n8n-player1 n8n-player2 n8n-dm

# Step 8: Wait for n8n services
Write-Host "`nWaiting for n8n services to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Step 9: Show status
Write-Host "`nSystem Status:" -ForegroundColor Cyan
docker-compose ps

Write-Host "`nMCP MUD Game System Started!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green

Write-Host "`nAccess Points:" -ForegroundColor Cyan
Write-Host "n8n Base Interface: http://localhost:5678 (admin/admin)"
Write-Host "n8n Player 1: http://localhost:5679 (player1/player1)"  
Write-Host "n8n Player 2: http://localhost:5680 (player2/player2)"
Write-Host "n8n Dungeon Master: http://localhost:5681 (dm/dm)"
Write-Host "RabbitMQ Management: http://localhost:15672 (guest/guest)"
Write-Host "MCP Server: http://localhost:8080"

Write-Host "`nNext Steps:" -ForegroundColor Yellow
Write-Host "1. Open the n8n interfaces above"
Write-Host "2. Import the workflow templates from ./workflows/templates/"
Write-Host "3. Configure the MCP connections in each workflow"
Write-Host "4. Activate the workflows and start playing!"

Write-Host "`nReady to adventure!" -ForegroundColor Green