"""
Configuration settings for MCP MUD Game
"""
import os
from typing import Dict, List
from dataclasses import dataclass

# Game Settings
GAME_NAME = "MCP MUD Adventure"
MAX_PLAYERS = 10
TURN_TIMEOUT_SECONDS = 30

# Database Configuration
DYNAMODB_REGION = os.getenv("AWS_REGION", "us-east-1")
DYNAMODB_ENDPOINT = os.getenv("DYNAMODB_ENDPOINT", "http://localhost:8000")  # Local DynamoDB

# RabbitMQ Configuration
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

# MCP Server Configuration
MCP_SERVER_HOST = os.getenv("MCP_SERVER_HOST", "localhost")
MCP_SERVER_PORT = int(os.getenv("MCP_SERVER_PORT", "8080"))

# Ollama Configuration
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Character Classes Configuration
@dataclass
class CharacterClass:
    name: str
    base_stats: Dict[str, int]
    skills: List[str]
    starting_equipment: List[str]

CHARACTER_CLASSES = {
    "warrior": CharacterClass(
        name="Warrior",
        base_stats={"strength": 16, "intelligence": 10, "dexterity": 12, "constitution": 15, "wisdom": 11, "charisma": 10},
        skills=["melee_combat", "shield_bash", "intimidate"],
        starting_equipment=["iron_sword", "leather_armor", "wooden_shield"]
    ),
    "mage": CharacterClass(
        name="Mage",
        base_stats={"strength": 8, "intelligence": 16, "dexterity": 12, "constitution": 10, "wisdom": 15, "charisma": 11},
        skills=["fireball", "magic_missile", "arcane_knowledge"],
        starting_equipment=["wooden_staff", "mage_robes", "spell_component_pouch"]
    ),
    "rogue": CharacterClass(
        name="Rogue",
        base_stats={"strength": 10, "intelligence": 12, "dexterity": 16, "constitution": 11, "wisdom": 13, "charisma": 14},
        skills=["lockpicking", "stealth", "backstab"],
        starting_equipment=["dagger", "lockpicks", "leather_armor"]
    ),
    "cleric": CharacterClass(
        name="Cleric",
        base_stats={"strength": 12, "intelligence": 13, "dexterity": 10, "constitution": 14, "wisdom": 16, "charisma": 11},
        skills=["heal", "turn_undead", "divine_favor"],
        starting_equipment=["mace", "chain_mail", "holy_symbol"]
    )
}

# Difficulty Classes
DIFFICULTY_CLASSES = {
    "trivial": 5,
    "easy": 10,
    "medium": 15,
    "hard": 20,
    "epic": 25,
    "legendary": 30
}

# Room Generation Themes
ROOM_THEMES = [
    "dungeon_corridor",
    "treasure_chamber",
    "monster_lair",
    "puzzle_room",
    "trap_room",
    "shrine",
    "library",
    "armory",
    "prison_cell",
    "throne_room"
]

# DynamoDB Table Names
TABLES = {
    "players": "mud_players",
    "rooms": "mud_rooms",
    "game_state": "mud_game_state",
    "action_queue": "mud_action_queue"
}

# RabbitMQ Queue Names
QUEUES = {
    "actions": "player_actions",
    "dm_requests": "dm_requests",
    "events": "game_events",
    "turn_resolution": "turn_resolution"
}
