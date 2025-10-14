#!/usr/bin/env python3
"""
Simplified MCP MUD Game Server - Without RabbitMQ for testing
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional
from dataclasses import asdict

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
)

# Import our game systems
from game_engine import GameEngine
from character_system import Character
from dungeon_manager import DungeonManager
from dice_system import DiceSystem
from database_manager import DatabaseManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize game components
db_manager = DatabaseManager()
dice_system = DiceSystem()
dungeon_manager = DungeonManager(db_manager, dice_system)
game_engine = GameEngine(db_manager, dice_system, dungeon_manager)

# Create MCP server
server = Server("mcp-mud-game")

@server.list_tools()
async def handle_list_tools() -> ListToolsResult:
    """List available MCP tools for the MUD game."""
    tools = [
        # Player Action Tools
        Tool(
            name="create_character",
            description="Create a new player character",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Unique player identifier"},
                    "character_name": {"type": "string", "description": "Character name"},
                    "character_class": {"type": "string", "enum": ["warrior", "mage", "rogue", "cleric"], "description": "Character class"}
                },
                "required": ["player_id", "character_name", "character_class"]
            }
        ),
        Tool(
            name="get_character_status",
            description="Get current character status and stats",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"}
                },
                "required": ["player_id"]
            }
        ),
        Tool(
            name="move_character",
            description="Move character in a direction",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "direction": {"type": "string", "enum": ["north", "south", "east", "west", "up", "down"], "description": "Direction to move"}
                },
                "required": ["player_id", "direction"]
            }
        ),
        Tool(
            name="examine_object",
            description="Examine room, object, or creature",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "target": {"type": "string", "description": "What to examine (room, item name, etc.)"}
                },
                "required": ["player_id", "target"]
            }
        ),
        Tool(
            name="attack_target",
            description="Attack a target with equipped weapon",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "target": {"type": "string", "description": "Target to attack"},
                    "weapon": {"type": "string", "description": "Weapon to use (optional)"}
                },
                "required": ["player_id", "target"]
            }
        ),
        Tool(
            name="cast_spell",
            description="Cast a spell",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "spell_name": {"type": "string", "description": "Name of spell to cast"},
                    "target": {"type": "string", "description": "Spell target (optional)"}
                },
                "required": ["player_id", "spell_name"]
            }
        ),
        Tool(
            name="use_item",
            description="Use an item from inventory",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "item_name": {"type": "string", "description": "Name of item to use"},
                    "target": {"type": "string", "description": "Target for item use (optional)"}
                },
                "required": ["player_id", "item_name"]
            }
        ),
        Tool(
            name="attempt_skill_check",
            description="Attempt a skill check",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "skill_type": {"type": "string", "enum": ["strength", "intelligence", "dexterity", "constitution", "wisdom", "charisma"], "description": "Type of skill check"},
                    "target": {"type": "string", "description": "What the skill check is for"},
                    "difficulty": {"type": "string", "enum": ["easy", "medium", "hard", "epic"], "description": "Difficulty level"}
                },
                "required": ["player_id", "skill_type", "target"]
            }
        ),
        Tool(
            name="rest_character",
            description="Rest to recover health and mana",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"}
                },
                "required": ["player_id"]
            }
        ),
        # Dungeon Master Tools
        Tool(
            name="generate_room",
            description="Generate a new room (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme": {"type": "string", "description": "Room theme"},
                    "difficulty": {"type": "string", "enum": ["easy", "medium", "hard", "epic"], "description": "Room difficulty"},
                    "connections": {"type": "array", "items": {"type": "string"}, "description": "Available exits"}
                },
                "required": ["theme", "difficulty", "connections"]
            }
        ),
        Tool(
            name="add_encounter",
            description="Add encounter to room (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "room_id": {"type": "string", "description": "Room identifier"},
                    "encounter_type": {"type": "string", "enum": ["monster", "puzzle", "trap", "treasure"], "description": "Type of encounter"}
                },
                "required": ["room_id", "encounter_type"]
            }
        ),
        Tool(
            name="get_dungeon_overview",
            description="Get overview of current dungeon state (DM only)",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]
    
    return ListToolsResult(tools=tools)

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> CallToolResult:
    """Handle MCP tool calls."""
    try:
        logger.info(f"Calling tool: {name} with arguments: {arguments}")
        
        if name == "create_character":
            result = await game_engine.create_character(
                arguments["player_id"],
                arguments["character_name"],
                arguments["character_class"]
            )
            
        elif name == "get_character_status":
            result = await game_engine.get_character_status(arguments["player_id"])
            
        elif name == "move_character":
            result = await game_engine.move_character(
                arguments["player_id"],
                arguments["direction"]
            )
            
        elif name == "examine_object":
            result = await game_engine.examine_object(
                arguments["player_id"],
                arguments["target"]
            )
            
        elif name == "attack_target":
            result = await game_engine.attack_target(
                arguments["player_id"],
                arguments["target"],
                arguments.get("weapon")
            )
            
        elif name == "cast_spell":
            result = await game_engine.cast_spell(
                arguments["player_id"],
                arguments["spell_name"],
                arguments.get("target")
            )
            
        elif name == "use_item":
            result = await game_engine.use_item(
                arguments["player_id"],
                arguments["item_name"],
                arguments.get("target")
            )
            
        elif name == "attempt_skill_check":
            result = await game_engine.attempt_skill_check(
                arguments["player_id"],
                arguments["skill_type"],
                arguments["target"],
                arguments.get("difficulty", "medium")
            )
            
        elif name == "rest_character":
            result = await game_engine.rest_character(arguments["player_id"])
            
        elif name == "generate_room":
            result = await dungeon_manager.generate_room(
                arguments["theme"],
                arguments["difficulty"],
                arguments["connections"]
            )
            
        elif name == "add_encounter":
            result = await dungeon_manager.add_encounter(
                arguments["room_id"],
                arguments["encounter_type"]
            )
            
        elif name == "get_dungeon_overview":
            result = await dungeon_manager.get_dungeon_overview()
            
        else:
            result = {"error": f"Unknown tool: {name}"}
        
        # Convert result to JSON string
        result_text = json.dumps(result, indent=2, default=str)
        
        return CallToolResult(
            content=[TextContent(type="text", text=result_text)]
        )
        
    except Exception as e:
        logger.error(f"Error calling tool {name}: {e}")
        error_result = {"error": str(e), "tool": name, "arguments": arguments}
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(error_result, indent=2))]
        )

async def main():
    """Main server entry point."""
    logger.info("Starting MCP MUD Game Server (Simplified)")
    
    # Initialize database tables
    try:
        await db_manager.initialize_tables()
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return
    
    # Run the MCP server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="mcp-mud-game",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())
