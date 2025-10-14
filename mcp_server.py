"""
MCP Server for MUD Game - provides tools for AI agents to interact with the game
"""
import asyncio
import json
from typing import Any, Dict, List, Optional
from mcp.server import Server
from mcp.types import Tool, TextContent
from game_engine import GameEngine
from action_processor import ActionProcessor
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize game engine and action processor
game_engine = GameEngine()
action_processor = ActionProcessor(game_engine)

# Create MCP server
server = Server("mud-game-server")

# Player Action Tools
@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available MCP tools"""
    return [
        # Character Management
        Tool(
            name="create_character",
            description="Create a new player character",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Unique player identifier"},
                    "name": {"type": "string", "description": "Character name"},
                    "character_class": {
                        "type": "string", 
                        "enum": ["warrior", "mage", "rogue", "cleric"],
                        "description": "Character class"
                    }
                },
                "required": ["player_id", "name", "character_class"]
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
        
        # Movement and Exploration
        Tool(
            name="move_character",
            description="Move character in a direction",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "direction": {
                        "type": "string",
                        "enum": ["north", "south", "east", "west", "up", "down", "northeast", "northwest", "southeast", "southwest"],
                        "description": "Direction to move"
                    }
                },
                "required": ["player_id", "direction"]
            }
        ),
        
        Tool(
            name="examine_object",
            description="Examine an object, room, or creature",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "target": {"type": "string", "description": "What to examine (room, item name, creature name)"}
                },
                "required": ["player_id", "target"]
            }
        ),
        
        # Skill Checks
        Tool(
            name="attempt_skill_check",
            description="Attempt a skill check (strength, dexterity, intelligence, etc.)",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"},
                    "skill_type": {
                        "type": "string",
                        "enum": ["strength", "str", "dexterity", "dex", "intelligence", "int", 
                               "constitution", "con", "wisdom", "wis", "charisma", "cha",
                               "lockpicking", "stealth", "intimidate", "arcane_knowledge", "melee_combat"],
                        "description": "Type of skill check to attempt"
                    },
                    "target": {"type": "string", "description": "Target of the skill check (optional)"}
                },
                "required": ["player_id", "skill_type"]
            }
        ),
        
        # Rest and Recovery
        Tool(
            name="rest_character",
            description="Have character take a rest to recover health and mana",
            inputSchema={
                "type": "object",
                "properties": {
                    "player_id": {"type": "string", "description": "Player identifier"}
                },
                "required": ["player_id"]
            }
        ),
        
        # Combat (placeholders for now)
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
                    "target": {"type": "string", "description": "Target of spell (optional)"}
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
        
        # Dungeon Master Tools
        Tool(
            name="generate_room",
            description="Generate a new room (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme": {
                        "type": "string",
                        "enum": ["dungeon_corridor", "treasure_chamber", "monster_lair", "puzzle_room", 
                               "trap_room", "shrine", "library", "armory", "prison_cell", "throne_room"],
                        "description": "Room theme"
                    },
                    "difficulty": {
                        "type": "string",
                        "enum": ["trivial", "easy", "medium", "hard", "epic", "legendary"],
                        "description": "Room difficulty"
                    },
                    "connections": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of room IDs this room connects to"
                    }
                },
                "required": ["theme", "difficulty"]
            }
        ),
        
        Tool(
            name="add_encounter",
            description="Add an encounter to a room (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "room_id": {"type": "string", "description": "Room to add encounter to"},
                    "encounter_type": {
                        "type": "string",
                        "enum": ["monster", "trap", "puzzle", "treasure", "npc"],
                        "description": "Type of encounter"
                    }
                },
                "required": ["room_id", "encounter_type"]
            }
        ),
        
        Tool(
            name="update_room_description",
            description="Update a room's description (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "room_id": {"type": "string", "description": "Room ID to update"},
                    "new_description": {"type": "string", "description": "New room description"}
                },
                "required": ["room_id", "new_description"]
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
        ),
        
        Tool(
            name="create_custom_ability",
            description="Create a custom ability or spell (DM only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Ability name"},
                    "description": {"type": "string", "description": "Ability description"},
                    "mechanics": {
                        "type": "object",
                        "description": "Ability mechanics (damage, effects, etc.)"
                    }
                },
                "required": ["name", "description", "mechanics"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls from MCP clients"""
    try:
        logger.info(f"Tool called: {name} with arguments: {arguments}")
        
        # Route tool calls to appropriate handlers
        if name == "create_character":
            result = game_engine.create_character(
                arguments["player_id"],
                arguments["name"], 
                arguments["character_class"]
            )
        
        elif name == "get_character_status":
            result = game_engine.get_character_status(arguments["player_id"])
        
        elif name == "move_character":
            # Queue action for processing
            action_id = action_processor.queue_action(
                "move_character",
                arguments["player_id"],
                {"direction": arguments["direction"]}
            )
            result = {
                "success": True,
                "message": "Movement action queued",
                "action_id": action_id
            }
        
        elif name == "examine_object":
            result = game_engine.examine_object(
                arguments["player_id"],
                arguments["target"]
            )
        
        elif name == "attempt_skill_check":
            result = game_engine.attempt_skill_check(
                arguments["player_id"],
                arguments["skill_type"],
                arguments.get("target")
            )
        
        elif name == "rest_character":
            result = game_engine.rest_character(arguments["player_id"])
        
        elif name == "attack_target":
            # Queue action for processing
            action_id = action_processor.queue_action(
                "attack_target",
                arguments["player_id"],
                {
                    "target": arguments["target"],
                    "weapon": arguments.get("weapon")
                }
            )
            result = {
                "success": True,
                "message": "Attack action queued",
                "action_id": action_id
            }
        
        elif name == "cast_spell":
            # Queue action for processing
            action_id = action_processor.queue_action(
                "cast_spell",
                arguments["player_id"],
                {
                    "spell_name": arguments["spell_name"],
                    "target": arguments.get("target")
                }
            )
            result = {
                "success": True,
                "message": "Spell casting action queued",
                "action_id": action_id
            }
        
        elif name == "use_item":
            # Queue action for processing
            action_id = action_processor.queue_action(
                "use_item",
                arguments["player_id"],
                {
                    "item_name": arguments["item_name"],
                    "target": arguments.get("target")
                }
            )
            result = {
                "success": True,
                "message": "Item use action queued",
                "action_id": action_id
            }
        
        # DM Tools
        elif name == "generate_room":
            # Queue DM action
            action_id = action_processor.queue_action(
                "generate_room",
                "dm",
                {
                    "theme": arguments["theme"],
                    "difficulty": arguments["difficulty"],
                    "connections": arguments.get("connections", [])
                }
            )
            result = {
                "success": True,
                "message": "Room generation queued",
                "action_id": action_id
            }
        
        elif name == "add_encounter":
            action_id = action_processor.queue_action(
                "add_encounter",
                "dm",
                {
                    "room_id": arguments["room_id"],
                    "encounter_type": arguments["encounter_type"]
                }
            )
            result = {
                "success": True,
                "message": "Encounter addition queued",
                "action_id": action_id
            }
        
        elif name == "update_room_description":
            action_id = action_processor.queue_action(
                "update_room_description",
                "dm",
                {
                    "room_id": arguments["room_id"],
                    "new_description": arguments["new_description"]
                }
            )
            result = {
                "success": True,
                "message": "Room description update queued",
                "action_id": action_id
            }
        
        elif name == "get_dungeon_overview":
            result = game_engine.get_dungeon_overview()
        
        elif name == "create_custom_ability":
            action_id = action_processor.queue_action(
                "create_custom_ability",
                "dm",
                {
                    "name": arguments["name"],
                    "description": arguments["description"],
                    "mechanics": arguments["mechanics"]
                }
            )
            result = {
                "success": True,
                "message": "Custom ability creation queued",
                "action_id": action_id
            }
        
        else:
            result = {
                "success": False,
                "error": f"Unknown tool: {name}"
            }
        
        # Format response
        response_text = json.dumps(result, indent=2)
        return [TextContent(type="text", text=response_text)]
    
    except Exception as e:
        logger.error(f"Error in tool call {name}: {str(e)}")
        error_result = {
            "success": False,
            "error": f"Internal server error: {str(e)}"
        }
        return [TextContent(type="text", text=json.dumps(error_result, indent=2))]

async def main():
    """Main server function"""
    logger.info("Starting MCP MUD Game Server...")
    
    # Start action processor
    action_processor.start_processing()
    logger.info("Action processor started")
    
    # Initialize starting room and basic game state
    try:
        # Create a test character to initialize the database
        logger.info("Initializing game state...")
        game_engine.db_manager._initialize_tables()
        logger.info("Game state initialized")
    except Exception as e:
        logger.error(f"Failed to initialize game state: {e}")
    
    # Import and run the server
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server shutting down...")
    finally:
        action_processor.stop_processing()
        logger.info("MCP MUD Game Server stopped")
