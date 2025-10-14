# MCP Tools Direct Testing Script
# Test MCP tools directly without n8n

Write-Host "🔧 MCP Tools Direct Test" -ForegroundColor Cyan
Write-Host "========================" -ForegroundColor Cyan

$baseUrl = "http://localhost:8080"

# Function to call MCP tool
function Invoke-MCPTool {
    param(
        [string]$ToolName,
        [hashtable]$Arguments = @{},
        [string]$PlayerId = "test_player"
    )
    
    $body = @{
        tool = $ToolName
        arguments = $Arguments
        player_id = $PlayerId
    } | ConvertTo-Json -Depth 5
    
    try {
        Write-Host "`n🎯 Calling: $ToolName" -ForegroundColor Yellow
        Write-Host "Arguments: $($Arguments | ConvertTo-Json -Compress)" -ForegroundColor Gray
        
        $response = Invoke-RestMethod -Uri "$baseUrl/mcp/tools/call" -Method POST -Body $body -ContentType "application/json" -TimeoutSec 30
        
        Write-Host "✅ Success!" -ForegroundColor Green
        Write-Host "Response: $($response | ConvertTo-Json -Depth 3)" -ForegroundColor White
        
        return $response
    } catch {
        Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
        if ($_.Exception.Response) {
            $errorBody = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($errorBody)
            $errorText = $reader.ReadToEnd()
            Write-Host "Error details: $errorText" -ForegroundColor Red
        }
        return $null
    }
}

Write-Host "`n📋 Testing Core Player Tools" -ForegroundColor Cyan

# Test 1: Create Character
$character = Invoke-MCPTool "create_character" @{
    character_name = "TestHero"
    character_class = "warrior"
}

# Test 2: Get Character Status  
$status = Invoke-MCPTool "get_character_status" @{}

# Test 3: Move Character (this might fail if no rooms exist yet)
$move = Invoke-MCPTool "move_character" @{
    direction = "north"
}

# Test 4: Examine Current Location
$examine = Invoke-MCPTool "examine_object" @{
    target = "room"
}

Write-Host "`n🏰 Testing Dungeon Master Tools" -ForegroundColor Cyan

# Test 5: Generate Room
$room = Invoke-MCPTool "generate_room" @{
    theme = "dungeon_entrance"
    difficulty = "easy"
    connections = @("north", "south")
}

# Test 6: Get Dungeon Overview
$overview = Invoke-MCPTool "get_dungeon_overview" @{}

# Test 7: Add Encounter
if ($room -and $room.room_id) {
    $encounter = Invoke-MCPTool "add_encounter" @{
        room_id = $room.room_id
        encounter_type = "monster"
    }
}

Write-Host "`n🎲 Testing Game Mechanics" -ForegroundColor Cyan

# Test 8: Skill Check
$skillCheck = Invoke-MCPTool "attempt_skill_check" @{
    skill_type = "strength"
    target = "door"
    difficulty = "medium"
}

# Test 9: Rest Character
$rest = Invoke-MCPTool "rest_character" @{}

Write-Host "`n📊 Test Summary" -ForegroundColor Green
Write-Host "===============" -ForegroundColor Green

$tests = @(
    @{Name="Create Character"; Result=$character},
    @{Name="Get Status"; Result=$status},
    @{Name="Move Character"; Result=$move},
    @{Name="Examine Room"; Result=$examine},
    @{Name="Generate Room"; Result=$room},
    @{Name="Dungeon Overview"; Result=$overview},
    @{Name="Skill Check"; Result=$skillCheck},
    @{Name="Rest Character"; Result=$rest}
)

$passed = 0
foreach ($test in $tests) {
    $status = if ($test.Result) { "✅ PASS"; $passed++ } else { "❌ FAIL" }
    $color = if ($test.Result) { "Green" } else { "Red" }
    Write-Host "$($test.Name): $status" -ForegroundColor $color
}

Write-Host "`nPassed: $passed/$($tests.Count)" -ForegroundColor $(if ($passed -eq $tests.Count) { "Green" } else { "Yellow" })

if ($passed -eq $tests.Count) {
    Write-Host "`n🎉 All MCP tools working perfectly!" -ForegroundColor Green
    Write-Host "Your MUD game backend is fully operational!" -ForegroundColor Green
} else {
    Write-Host "`n⚠️  Some tools need attention. Check the MCP server logs:" -ForegroundColor Yellow
    Write-Host "docker-compose logs mcp-mud-server" -ForegroundColor Gray
}
