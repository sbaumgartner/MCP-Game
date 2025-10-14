# MCP MUD Game System Test Script
# This script validates all components of the MUD game system

Write-Host "🎮 MCP MUD Game System Test" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan

# Function to test HTTP endpoint
function Test-Endpoint {
    param(
        [string]$Name,
        [string]$Url,
        [int]$ExpectedStatus = 200
    )
    
    try {
        Write-Host "Testing $Name..." -NoNewline
        $response = Invoke-WebRequest -Uri $Url -Method GET -TimeoutSec 10 -ErrorAction Stop
        if ($response.StatusCode -eq $ExpectedStatus) {
            Write-Host " ✅ PASS" -ForegroundColor Green
            return $true
        } else {
            Write-Host " ❌ FAIL (Status: $($response.StatusCode))" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host " ❌ FAIL (Error: $($_.Exception.Message))" -ForegroundColor Red
        return $false
    }
}

# Function to test MCP tool
function Test-MCPTool {
    param(
        [string]$ToolName,
        [hashtable]$Arguments = @{}
    )
    
    try {
        Write-Host "Testing MCP Tool: $ToolName..." -NoNewline
        
        $body = @{
            tool = $ToolName
            arguments = $Arguments
        } | ConvertTo-Json -Depth 3
        
        $response = Invoke-RestMethod -Uri "http://localhost:8080/mcp/tools/call" -Method POST -Body $body -ContentType "application/json" -TimeoutSec 15
        
        if ($response) {
            Write-Host " ✅ PASS" -ForegroundColor Green
            return $true
        } else {
            Write-Host " ❌ FAIL (No response)" -ForegroundColor Red
            return $false
        }
    } catch {
        Write-Host " ❌ FAIL (Error: $($_.Exception.Message))" -ForegroundColor Red
        return $false
    }
}

Write-Host "`n📋 Phase 1: Infrastructure Services" -ForegroundColor Yellow
Write-Host "-----------------------------------"

# Test Docker services
Write-Host "Checking Docker containers..." -NoNewline
$containers = docker ps --format "table {{.Names}}\t{{.Status}}" | Select-String -Pattern "(dynamodb-local|rabbitmq|ollama|mcp-mud-server)"
if ($containers.Count -ge 4) {
    Write-Host " ✅ PASS ($($containers.Count) containers running)" -ForegroundColor Green
} else {
    Write-Host " ❌ FAIL (Only $($containers.Count) containers running)" -ForegroundColor Red
    Write-Host "Expected containers: dynamodb-local, rabbitmq, ollama, mcp-mud-server"
    docker ps --format "table {{.Names}}\t{{.Status}}"
}

# Test core services
$results = @{}
$results["DynamoDB"] = Test-Endpoint "DynamoDB Local" "http://localhost:8000"
$results["RabbitMQ Management"] = Test-Endpoint "RabbitMQ Management UI" "http://localhost:15672"
$results["Ollama API"] = Test-Endpoint "Ollama API" "http://localhost:11434/api/tags"
$results["MCP Server"] = Test-Endpoint "MCP Server Health" "http://localhost:8080/health"

Write-Host "`n🎯 Phase 2: MCP Tools Testing" -ForegroundColor Yellow
Write-Host "-----------------------------"

# Test MCP tools
$results["Create Character"] = Test-MCPTool "create_character" @{
    player_id = "test_player"
    character_name = "TestHero"
    character_class = "warrior"
}

$results["Get Character Status"] = Test-MCPTool "get_character_status" @{
    player_id = "test_player"
}

$results["Generate Room"] = Test-MCPTool "generate_room" @{
    theme = "dungeon_entrance"
    difficulty = "easy"
    connections = @("north")
}

$results["Get Dungeon Overview"] = Test-MCPTool "get_dungeon_overview" @{}

Write-Host "`n🤖 Phase 3: n8n Agent Services" -ForegroundColor Yellow
Write-Host "-------------------------------"

# Test n8n services
$results["n8n Base"] = Test-Endpoint "n8n Base Interface" "http://localhost:5678"
$results["n8n Player 1"] = Test-Endpoint "n8n Player 1" "http://localhost:5679"
$results["n8n Player 2"] = Test-Endpoint "n8n Player 2" "http://localhost:5680"
$results["n8n Dungeon Master"] = Test-Endpoint "n8n DM" "http://localhost:5681"

Write-Host "`n🔗 Phase 4: Integration Testing" -ForegroundColor Yellow
Write-Host "-------------------------------"

# Test Ollama model
try {
    Write-Host "Testing Ollama Model (llama3.2)..." -NoNewline
    $ollamaTest = @{
        model = "llama3.2"
        prompt = "Say 'Hello MUD Game!' in exactly those words."
        stream = $false
    } | ConvertTo-Json
    
    $ollamaResponse = Invoke-RestMethod -Uri "http://localhost:11434/api/generate" -Method POST -Body $ollamaTest -ContentType "application/json" -TimeoutSec 30
    
    if ($ollamaResponse.response -like "*Hello MUD Game*") {
        Write-Host " ✅ PASS" -ForegroundColor Green
        $results["Ollama Model"] = $true
    } else {
        Write-Host " ⚠️  PARTIAL (Model responds but unexpected output)" -ForegroundColor Yellow
        $results["Ollama Model"] = $false
    }
} catch {
    Write-Host " ❌ FAIL (Error: $($_.Exception.Message))" -ForegroundColor Red
    $results["Ollama Model"] = $false
}

# Test RabbitMQ queues
try {
    Write-Host "Testing RabbitMQ Queues..." -NoNewline
    $rabbitAuth = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("guest:guest"))
    $queueResponse = Invoke-RestMethod -Uri "http://localhost:15672/api/queues" -Headers @{Authorization="Basic $rabbitAuth"} -TimeoutSec 10
    
    if ($queueResponse.Count -ge 0) {
        Write-Host " ✅ PASS ($($queueResponse.Count) queues)" -ForegroundColor Green
        $results["RabbitMQ Queues"] = $true
    } else {
        Write-Host " ❌ FAIL" -ForegroundColor Red
        $results["RabbitMQ Queues"] = $false
    }
} catch {
    Write-Host " ❌ FAIL (Error: $($_.Exception.Message))" -ForegroundColor Red
    $results["RabbitMQ Queues"] = $false
}

Write-Host "`n📊 Test Results Summary" -ForegroundColor Cyan
Write-Host "========================"

$passCount = 0
$totalCount = 0

foreach ($test in $results.GetEnumerator()) {
    $totalCount++
    $status = if ($test.Value) { "✅ PASS"; $passCount++ } else { "❌ FAIL" }
    $color = if ($test.Value) { "Green" } else { "Red" }
    Write-Host "$($test.Key): $status" -ForegroundColor $color
}

Write-Host "`nOverall: $passCount/$totalCount tests passed" -ForegroundColor $(if ($passCount -eq $totalCount) { "Green" } else { "Yellow" })

if ($passCount -eq $totalCount) {
    Write-Host "`n🎉 All systems operational! Your MUD game is ready to play!" -ForegroundColor Green
    Write-Host "`n🚀 Quick Start Commands:" -ForegroundColor Cyan
    Write-Host "- Access n8n interfaces:"
    Write-Host "  • Base: http://localhost:5678 (admin/admin)"
    Write-Host "  • Player 1: http://localhost:5679 (player1/player1)"
    Write-Host "  • Player 2: http://localhost:5680 (player2/player2)"
    Write-Host "  • DM: http://localhost:5681 (dm/dm)"
    Write-Host "- RabbitMQ Management: http://localhost:15672 (guest/guest)"
    Write-Host "- Test MCP directly: Invoke-RestMethod -Uri 'http://localhost:8080/mcp/tools/list' -Method GET"
} else {
    Write-Host "`n⚠️  Some components need attention. Check the failed tests above." -ForegroundColor Yellow
    Write-Host "`n🔧 Troubleshooting:" -ForegroundColor Cyan
    Write-Host "- Check container logs: docker-compose logs [service-name]"
    Write-Host "- Restart services: docker-compose restart"
    Write-Host "- Full rebuild: docker-compose down && docker-compose up -d --build"
}

Write-Host "`n📝 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Import workflow templates into n8n instances"
Write-Host "2. Configure MCP connections in workflows"
Write-Host "3. Start your first game session!"
