#!/usr/bin/env python3
"""
Test script for MCP MUD Game - demonstrates basic functionality
"""
import json
import time
import requests
from typing import Dict, Any

class MCPGameTester:
    def __init__(self, server_url: str = "http://localhost:8080"):
        self.server_url = server_url
        self.session = requests.Session()
    
    def call_mcp_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Call an MCP tool and return the result"""
        payload = {
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": parameters
            }
        }
        
        try:
            response = self.session.post(
                f"{self.server_url}/mcp",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if "result" in result and "content" in result["result"]:
                return json.loads(result["result"]["content"][0]["text"])
            else:
                return {"success": False, "error": "Invalid response format"}
        
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": f"Request failed: {str(e)}"}
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"JSON decode failed: {str(e)}"}
    
    def test_character_creation(self):
        """Test character creation for different classes"""
        print("=== Testing Character Creation ===")
        
        test_characters = [
            {"player_id": "test_player_1", "name": "Thorin", "character_class": "warrior"},
            {"player_id": "test_player_2", "name": "Lyra", "character_class": "mage"},
            {"player_id": "test_player_3", "name": "Shade", "character_class": "rogue"},
            {"player_id": "test_player_4", "name": "Aiden", "character_class": "cleric"}
        ]
        
        for char_data in test_characters:
            result = self.call_mcp_tool("create_character", char_data)
            if result.get("success"):
                print(f"✓ Created {char_data['name']} ({char_data['character_class']})")
            else:
                print(f"✗ Failed to create {char_data['name']}: {result.get('error')}")
        
        print()
    
    def test_character_status(self):
        """Test getting character status"""
        print("=== Testing Character Status ===")
        
        for i in range(1, 5):
            player_id = f"test_player_{i}"
            result = self.call_mcp_tool("get_character_status", {"player_id": player_id})
            
            if result.get("success") and "character_data" in result:
                char_data = result["character_data"]
                print(f"✓ {char_data['name']} - Level {char_data['level']} {char_data['class']}")
                print(f"  Health: {char_data['health']}, Mana: {char_data['mana']}")
                print(f"  Location: {char_data['location']}")
            else:
                print(f"✗ Failed to get status for {player_id}: {result.get('error')}")
        
        print()
    
    def test_movement(self):
        """Test character movement"""
        print("=== Testing Movement ===")
        
        player_id = "test_player_1"
        directions = ["north", "east", "south", "west"]
        
        for direction in directions:
            result = self.call_mcp_tool("move_character", {
                "player_id": player_id,
                "direction": direction
            })
            
            if result.get("success"):
                print(f"✓ Moved {direction}")
                if "room_description" in result:
                    print(f"  {result['room_description'][:100]}...")
            else:
                print(f"✗ Failed to move {direction}: {result.get('error')}")
            
            time.sleep(1)  # Brief pause between actions
        
        print()
    
    def test_examination(self):
        """Test object examination"""
        print("=== Testing Examination ===")
        
        player_id = "test_player_1"
        targets = ["room", "torch", "rope"]
        
        for target in targets:
            result = self.call_mcp_tool("examine_object", {
                "player_id": player_id,
                "target": target
            })
            
            if result.get("success"):
                print(f"✓ Examined {target}")
                if "description" in result:
                    print(f"  {result['description'][:100]}...")
            else:
                print(f"✗ Failed to examine {target}: {result.get('error')}")
        
        print()
    
    def test_skill_checks(self):
        """Test skill checks"""
        print("=== Testing Skill Checks ===")
        
        player_id = "test_player_1"
        skills = ["strength", "dexterity", "intelligence"]
        
        for skill in skills:
            result = self.call_mcp_tool("attempt_skill_check", {
                "player_id": player_id,
                "skill_type": skill
            })
            
            if result.get("success") and "skill_check_result" in result:
                check_result = result["skill_check_result"]
                print(f"✓ {skill.capitalize()} check: {check_result['success_level']}")
                print(f"  Rolled {check_result['roll']}, Total: {check_result['total']}")
            else:
                print(f"✗ Failed {skill} check: {result.get('error')}")
        
        print()
    
    def test_rest(self):
        """Test character rest"""
        print("=== Testing Rest ===")
        
        player_id = "test_player_1"
        result = self.call_mcp_tool("rest_character", {"player_id": player_id})
        
        if result.get("success"):
            print("✓ Character rested successfully")
            if "rest_result" in result:
                rest_data = result["rest_result"]
                print(f"  Health restored: {rest_data.get('health_restored', 0)}")
                print(f"  Mana restored: {rest_data.get('mana_restored', 0)}")
        else:
            print(f"✗ Failed to rest: {result.get('error')}")
        
        print()
    
    def test_dungeon_master_tools(self):
        """Test Dungeon Master tools"""
        print("=== Testing Dungeon Master Tools ===")
        
        # Test room generation
        result = self.call_mcp_tool("generate_room", {
            "theme": "treasure_chamber",
            "difficulty": "medium"
        })
        
        if result.get("success"):
            print("✓ Generated treasure chamber")
            if "room_data" in result:
                room = result["room_data"]
                print(f"  Room: {room.get('name', 'Unknown')}")
                print(f"  Theme: {room.get('theme', 'Unknown')}")
        else:
            print(f"✗ Failed to generate room: {result.get('error')}")
        
        # Test dungeon overview
        result = self.call_mcp_tool("get_dungeon_overview", {})
        
        if result.get("success") and "dungeon_overview" in result:
            overview = result["dungeon_overview"]
            print(f"✓ Dungeon overview retrieved")
            print(f"  Total rooms: {overview.get('total_rooms', 0)}")
            print(f"  Active players: {len(overview.get('active_players', []))}")
        else:
            print(f"✗ Failed to get dungeon overview: {result.get('error')}")
        
        print()
    
    def run_all_tests(self):
        """Run all tests"""
        print("MCP MUD Game - Test Suite")
        print("=" * 40)
        
        # Check if server is running
        try:
            response = self.session.get(f"{self.server_url}/health", timeout=5)
            if response.status_code != 200:
                print("⚠️  Server health check failed, but continuing with tests...")
        except:
            print("⚠️  Could not reach server, but continuing with tests...")
        
        self.test_character_creation()
        self.test_character_status()
        self.test_movement()
        self.test_examination()
        self.test_skill_checks()
        self.test_rest()
        self.test_dungeon_master_tools()
        
        print("=" * 40)
        print("Test suite completed!")

if __name__ == "__main__":
    tester = MCPGameTester()
    tester.run_all_tests()
