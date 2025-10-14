"""
Dungeon Manager for dynamic room generation and content management
"""
import uuid
import random
from typing import Dict, List, Optional, Any
from config import ROOM_THEMES, DIFFICULTY_CLASSES


class DungeonManager:
    def __init__(self, game_engine):
        """Initialize dungeon manager"""
        self.game_engine = game_engine
        self.room_templates = self._initialize_room_templates()
        self.encounter_templates = self._initialize_encounter_templates()
        self.custom_abilities = {}
    
    def _initialize_room_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize room generation templates"""
        return {
            "dungeon_corridor": {
                "names": ["Dark Corridor", "Stone Passage", "Narrow Hallway", "Torch-lit Passage"],
                "descriptions": [
                    "A narrow stone corridor stretches before you. The walls are damp with moisture, and the air is thick with the scent of age and decay.",
                    "This passage is carved from solid stone, with rough-hewn walls that bear the marks of ancient tools. Shadows dance in the flickering torchlight.",
                    "A long hallway extends into darkness. The floor is worn smooth by countless footsteps, and strange symbols are etched into the walls."
                ],
                "common_items": ["torch", "rope", "old_bones", "rusty_key"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "treasure_chamber": {
                "names": ["Treasure Vault", "Golden Chamber", "Hoard Room", "Riches Repository"],
                "descriptions": [
                    "This chamber glitters with accumulated wealth. Gold coins are scattered across the floor, and precious gems catch the light from ornate braziers.",
                    "A magnificent room filled with treasures from ages past. Chests overflow with coins, and valuable artifacts line the walls on marble pedestals.",
                    "The air shimmers with golden light reflecting off countless treasures. This appears to be someone's carefully guarded hoard."
                ],
                "common_items": ["gold_coins", "precious_gems", "magic_sword", "enchanted_ring", "treasure_chest"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "monster_lair": {
                "names": ["Beast's Den", "Creature's Lair", "Dark Nest", "Predator's Domain"],
                "descriptions": [
                    "This chamber reeks of animal musk and decay. Bones are scattered across the floor, and claw marks score the walls.",
                    "A natural cavern that has been claimed by some dangerous creature. The walls are stained with old blood, and the air is thick with menace.",
                    "This room serves as a hunting ground for something terrible. Fresh kills hang from the ceiling, and the floor is littered with remains."
                ],
                "common_items": ["bones", "animal_hide", "claw_marks", "blood_stains"],
                "possible_exits": ["north", "south", "east", "west", "up"]
            },
            
            "puzzle_room": {
                "names": ["Chamber of Riddles", "Puzzle Hall", "Trial Room", "Test Chamber"],
                "descriptions": [
                    "This room is filled with ancient mechanisms and mysterious symbols. Gears and levers are built into the walls, waiting for the right combination.",
                    "A chamber designed to test the mind. Complex patterns cover every surface, and mechanical devices hum with magical energy.",
                    "This appears to be some kind of trial chamber. Intricate puzzles and riddles are carved into stone tablets around the room."
                ],
                "common_items": ["lever", "gear", "stone_tablet", "crystal_orb", "ancient_book"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "trap_room": {
                "names": ["Trapped Passage", "Danger Chamber", "Snare Room", "Perilous Hall"],
                "descriptions": [
                    "This room feels dangerous. Pressure plates are visible in the floor, and holes in the walls suggest hidden mechanisms.",
                    "Every step here could be your last. The room is filled with deadly traps designed to eliminate intruders.",
                    "Ancient defensive mechanisms still function in this chamber. Tripwires and hidden blades make movement treacherous."
                ],
                "common_items": ["pressure_plate", "tripwire", "poison_dart", "spike_trap"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "shrine": {
                "names": ["Sacred Shrine", "Holy Altar", "Divine Chamber", "Temple Room"],
                "descriptions": [
                    "A peaceful chamber dedicated to some ancient deity. Soft light emanates from a central altar, and the air feels blessed.",
                    "This sacred space radiates tranquility. Religious symbols cover the walls, and a sense of divine presence fills the air.",
                    "An old shrine still maintains its sanctity. Offerings left by previous visitors rest before a weathered statue."
                ],
                "common_items": ["holy_symbol", "blessed_water", "prayer_book", "offering_bowl", "divine_statue"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "library": {
                "names": ["Ancient Library", "Scroll Chamber", "Knowledge Vault", "Study Hall"],
                "descriptions": [
                    "Towering bookshelves line the walls of this vast library. Ancient tomes and scrolls contain knowledge from forgotten ages.",
                    "This repository of knowledge has survived the ages. Dust motes dance in shafts of light that illuminate countless volumes.",
                    "A scholar's paradise filled with books, scrolls, and tablets. The accumulated wisdom of centuries rests here."
                ],
                "common_items": ["ancient_book", "scroll", "quill", "ink_pot", "reading_glass", "spell_tome"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "armory": {
                "names": ["Weapon Vault", "Armory Chamber", "Arsenal Room", "War Supplies"],
                "descriptions": [
                    "Racks of weapons line the walls of this military storage room. Swords, spears, and armor are organized with military precision.",
                    "This chamber once supplied an army. Weapons and armor of various types are stored here, some still in excellent condition.",
                    "A well-stocked armory containing implements of war. The metalwork shows the skill of master craftsmen."
                ],
                "common_items": ["iron_sword", "steel_armor", "war_hammer", "crossbow", "shield", "arrows"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "prison_cell": {
                "names": ["Prison Block", "Dungeon Cell", "Holding Chamber", "Captive's Room"],
                "descriptions": [
                    "Iron bars and chains mark this as a place of imprisonment. The walls bear scratches from desperate prisoners.",
                    "A grim cell designed to hold captives. Shackles hang from the walls, and the floor is stained with despair.",
                    "This chamber has seen much suffering. Old bones and rusted chains tell the story of those who were held here."
                ],
                "common_items": ["chains", "shackles", "prison_key", "old_bones", "scratched_walls"],
                "possible_exits": ["north", "south", "east", "west"]
            },
            
            "throne_room": {
                "names": ["Royal Throne Room", "Sovereign's Hall", "Ruler's Chamber", "Majestic Court"],
                "descriptions": [
                    "A grand throne dominates this magnificent chamber. Tapestries and banners speak of past glory and royal power.",
                    "This opulent room once hosted royal audiences. The throne sits empty now, but the grandeur remains.",
                    "A chamber fit for a king. Rich decorations and a commanding throne suggest this was once the seat of power."
                ],
                "common_items": ["golden_throne", "royal_scepter", "crown", "tapestry", "royal_seal"],
                "possible_exits": ["north", "south", "east", "west", "up"]
            }
        }
    
    def _initialize_encounter_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize encounter templates"""
        return {
            "monster": {
                "goblin": {
                    "name": "Goblin",
                    "description": "A small, green-skinned creature with sharp teeth and malicious eyes.",
                    "health": 15,
                    "armor_class": 12,
                    "attack_bonus": 3,
                    "damage_dice": "1d6+1",
                    "difficulty": "easy"
                },
                "orc": {
                    "name": "Orc Warrior",
                    "description": "A brutish humanoid with tusks and a fierce demeanor.",
                    "health": 25,
                    "armor_class": 14,
                    "attack_bonus": 5,
                    "damage_dice": "1d8+3",
                    "difficulty": "medium"
                },
                "skeleton": {
                    "name": "Animated Skeleton",
                    "description": "The bones of some long-dead warrior, animated by dark magic.",
                    "health": 20,
                    "armor_class": 13,
                    "attack_bonus": 4,
                    "damage_dice": "1d6+2",
                    "difficulty": "medium"
                },
                "dragon": {
                    "name": "Young Dragon",
                    "description": "A fearsome dragon with scales that gleam like metal and eyes like burning coals.",
                    "health": 100,
                    "armor_class": 18,
                    "attack_bonus": 8,
                    "damage_dice": "2d8+5",
                    "difficulty": "epic"
                }
            },
            
            "trap": {
                "pit_trap": {
                    "name": "Hidden Pit Trap",
                    "description": "A concealed pit with sharp spikes at the bottom.",
                    "trigger": "stepping on pressure plate",
                    "damage_dice": "2d6",
                    "difficulty_to_detect": "medium",
                    "difficulty_to_disarm": "hard"
                },
                "poison_dart": {
                    "name": "Poison Dart Trap",
                    "description": "Hidden mechanisms that fire poisoned darts from the walls.",
                    "trigger": "opening door or chest",
                    "damage_dice": "1d4",
                    "poison_effect": "constitution save or poisoned",
                    "difficulty_to_detect": "hard",
                    "difficulty_to_disarm": "medium"
                },
                "falling_block": {
                    "name": "Crushing Block Trap",
                    "description": "A massive stone block that falls from the ceiling.",
                    "trigger": "walking through doorway",
                    "damage_dice": "3d6",
                    "difficulty_to_detect": "easy",
                    "difficulty_to_disarm": "hard"
                }
            },
            
            "puzzle": {
                "riddle_door": {
                    "name": "Riddle of the Ancient Door",
                    "description": "An ornate door with a riddle carved into its surface.",
                    "riddle": "I have keys but no locks. I have space but no room. You can enter but not go outside. What am I?",
                    "answer": "keyboard",
                    "difficulty": "medium",
                    "reward": "passage to next room"
                },
                "symbol_sequence": {
                    "name": "Mystical Symbol Puzzle",
                    "description": "A series of glowing symbols that must be activated in the correct order.",
                    "sequence": ["sun", "moon", "star", "comet"],
                    "difficulty": "hard",
                    "reward": "treasure chest unlocks"
                },
                "weight_balance": {
                    "name": "Balance Scale Puzzle",
                    "description": "Ancient scales that must be balanced with the correct weights.",
                    "solution": "place equal weights on both sides",
                    "difficulty": "medium",
                    "reward": "secret door opens"
                }
            }
        }
    
    def generate_room(self, theme: str, difficulty: str, connections: List[str] = None) -> Dict[str, Any]:
        """Generate a new room with the specified theme and difficulty"""
        if theme not in self.room_templates:
            return {"success": False, "error": f"Unknown room theme: {theme}"}
        
        if difficulty not in DIFFICULTY_CLASSES:
            return {"success": False, "error": f"Unknown difficulty: {difficulty}"}
        
        template = self.room_templates[theme]
        room_id = str(uuid.uuid4())
        
        # Generate room data
        room_data = {
            "room_id": room_id,
            "name": random.choice(template["names"]),
            "description": random.choice(template["descriptions"]),
            "theme": theme,
            "difficulty": difficulty,
            "exits": self._generate_exits(template["possible_exits"], connections),
            "items": self._generate_items(template["common_items"], difficulty),
            "monsters": [],
            "puzzles": [],
            "traps": [],
            "visited": False
        }
        
        # Add encounters based on difficulty
        self._add_random_encounters(room_data, difficulty)
        
        # Save to database
        success = self.game_engine.db_manager.create_room(room_data)
        if success:
            self.game_engine.rooms[room_id] = room_data
            return {
                "success": True,
                "room_id": room_id,
                "room_data": room_data,
                "message": f"Generated {theme} room: {room_data['name']}"
            }
        else:
            return {"success": False, "error": "Failed to save room to database"}
    
    def _generate_exits(self, possible_exits: List[str], connections: List[str] = None) -> Dict[str, str]:
        """Generate exits for the room"""
        exits = {}
        
        # Add connections to specified rooms
        if connections:
            available_directions = possible_exits.copy()
            for connection in connections[:len(available_directions)]:
                direction = random.choice(available_directions)
                exits[direction] = connection
                available_directions.remove(direction)
        
        # Add 1-3 additional random exits
        remaining_directions = [d for d in possible_exits if d not in exits]
        num_additional_exits = random.randint(1, min(3, len(remaining_directions)))
        
        for _ in range(num_additional_exits):
            if remaining_directions:
                direction = random.choice(remaining_directions)
                exits[direction] = f"room_{uuid.uuid4().hex[:8]}"  # Placeholder for future rooms
                remaining_directions.remove(direction)
        
        return exits
    
    def _generate_items(self, common_items: List[str], difficulty: str) -> List[str]:
        """Generate items for the room based on difficulty"""
        difficulty_multiplier = {
            "trivial": 0.5,
            "easy": 0.7,
            "medium": 1.0,
            "hard": 1.3,
            "epic": 1.6,
            "legendary": 2.0
        }
        
        multiplier = difficulty_multiplier.get(difficulty, 1.0)
        num_items = max(1, int(random.randint(1, 4) * multiplier))
        
        items = []
        for _ in range(num_items):
            if common_items and random.random() < 0.7:  # 70% chance for common items
                items.append(random.choice(common_items))
            else:
                # Add rare items based on difficulty
                rare_items = self._get_rare_items(difficulty)
                if rare_items:
                    items.append(random.choice(rare_items))
        
        return list(set(items))  # Remove duplicates
    
    def _get_rare_items(self, difficulty: str) -> List[str]:
        """Get rare items based on difficulty"""
        rare_items = {
            "trivial": ["healing_potion"],
            "easy": ["healing_potion", "magic_scroll"],
            "medium": ["magic_scroll", "enchanted_dagger", "mana_potion"],
            "hard": ["enchanted_sword", "magic_armor", "powerful_scroll"],
            "epic": ["legendary_weapon", "artifact", "powerful_artifact"],
            "legendary": ["divine_artifact", "world_shaping_item"]
        }
        
        return rare_items.get(difficulty, [])
    
    def _add_random_encounters(self, room_data: Dict[str, Any], difficulty: str):
        """Add random encounters based on room theme and difficulty"""
        theme = room_data["theme"]
        
        # Determine encounter probability based on theme
        encounter_chances = {
            "dungeon_corridor": {"monster": 0.3, "trap": 0.2, "puzzle": 0.1},
            "treasure_chamber": {"monster": 0.6, "trap": 0.4, "puzzle": 0.3},
            "monster_lair": {"monster": 0.9, "trap": 0.1, "puzzle": 0.0},
            "puzzle_room": {"monster": 0.2, "trap": 0.3, "puzzle": 0.8},
            "trap_room": {"monster": 0.3, "trap": 0.9, "puzzle": 0.2},
            "shrine": {"monster": 0.1, "trap": 0.1, "puzzle": 0.4},
            "library": {"monster": 0.2, "trap": 0.1, "puzzle": 0.5},
            "armory": {"monster": 0.4, "trap": 0.3, "puzzle": 0.2},
            "prison_cell": {"monster": 0.5, "trap": 0.2, "puzzle": 0.3},
            "throne_room": {"monster": 0.7, "trap": 0.4, "puzzle": 0.5}
        }
        
        chances = encounter_chances.get(theme, {"monster": 0.3, "trap": 0.2, "puzzle": 0.2})
        
        # Add monsters
        if random.random() < chances["monster"]:
            monster = self._generate_monster(difficulty)
            if monster:
                room_data["monsters"].append(monster)
        
        # Add traps
        if random.random() < chances["trap"]:
            trap = self._generate_trap(difficulty)
            if trap:
                room_data["traps"].append(trap)
        
        # Add puzzles
        if random.random() < chances["puzzle"]:
            puzzle = self._generate_puzzle(difficulty)
            if puzzle:
                room_data["puzzles"].append(puzzle)
    
    def _generate_monster(self, difficulty: str) -> Optional[Dict[str, Any]]:
        """Generate a monster appropriate for the difficulty"""
        monsters = self.encounter_templates["monster"]
        
        # Filter monsters by difficulty
        appropriate_monsters = [
            monster for monster in monsters.values()
            if monster["difficulty"] == difficulty or 
            (difficulty == "hard" and monster["difficulty"] in ["medium", "hard"]) or
            (difficulty == "epic" and monster["difficulty"] in ["hard", "epic"])
        ]
        
        if not appropriate_monsters:
            # Fallback to any monster
            appropriate_monsters = list(monsters.values())
        
        if appropriate_monsters:
            monster_template = random.choice(appropriate_monsters)
            return monster_template.copy()
        
        return None
    
    def _generate_trap(self, difficulty: str) -> Optional[Dict[str, Any]]:
        """Generate a trap appropriate for the difficulty"""
        traps = self.encounter_templates["trap"]
        trap_template = random.choice(list(traps.values()))
        
        # Adjust trap difficulty
        trap = trap_template.copy()
        trap["difficulty_to_detect"] = difficulty
        trap["difficulty_to_disarm"] = difficulty
        
        return trap
    
    def _generate_puzzle(self, difficulty: str) -> Optional[Dict[str, Any]]:
        """Generate a puzzle appropriate for the difficulty"""
        puzzles = self.encounter_templates["puzzle"]
        puzzle_template = random.choice(list(puzzles.values()))
        
        # Adjust puzzle difficulty
        puzzle = puzzle_template.copy()
        puzzle["difficulty"] = difficulty
        
        return puzzle
    
    def add_encounter(self, room_id: str, encounter_type: str) -> Dict[str, Any]:
        """Add a specific encounter to a room"""
        room_data = self.game_engine.get_room(room_id)
        if not room_data:
            return {"success": False, "error": "Room not found"}
        
        difficulty = room_data.get("difficulty", "medium")
        
        if encounter_type == "monster":
            encounter = self._generate_monster(difficulty)
            if encounter:
                room_data["monsters"].append(encounter)
        elif encounter_type == "trap":
            encounter = self._generate_trap(difficulty)
            if encounter:
                room_data["traps"].append(encounter)
        elif encounter_type == "puzzle":
            encounter = self._generate_puzzle(difficulty)
            if encounter:
                room_data["puzzles"].append(encounter)
        else:
            return {"success": False, "error": f"Unknown encounter type: {encounter_type}"}
        
        # Update database
        success = self.game_engine.db_manager.update_room(room_id, room_data)
        if success:
            return {
                "success": True,
                "message": f"Added {encounter_type} to room {room_id}",
                "encounter": encounter
            }
        else:
            return {"success": False, "error": "Failed to update room"}
    
    def update_room_description(self, room_id: str, new_description: str) -> Dict[str, Any]:
        """Update a room's description"""
        room_data = self.game_engine.get_room(room_id)
        if not room_data:
            return {"success": False, "error": "Room not found"}
        
        old_description = room_data.get("description", "")
        room_data["description"] = new_description
        
        # Update database
        success = self.game_engine.db_manager.update_room(room_id, {"description": new_description})
        if success:
            return {
                "success": True,
                "message": f"Updated description for room {room_id}",
                "old_description": old_description,
                "new_description": new_description
            }
        else:
            return {"success": False, "error": "Failed to update room"}
    
    def create_custom_ability(self, name: str, description: str, mechanics: Dict[str, Any]) -> Dict[str, Any]:
        """Create a custom ability"""
        ability_id = str(uuid.uuid4())
        
        ability_data = {
            "ability_id": ability_id,
            "name": name,
            "description": description,
            "mechanics": mechanics,
            "created_at": "now"  # Would use datetime in real implementation
        }
        
        self.custom_abilities[ability_id] = ability_data
        
        return {
            "success": True,
            "ability_id": ability_id,
            "message": f"Created custom ability: {name}",
            "ability_data": ability_data
        }
    
    def get_dungeon_overview(self) -> Dict[str, Any]:
        """Get overview of the current dungeon state"""
        # Get all rooms from database (simplified for now)
        rooms_summary = []
        
        for room_id, room_data in self.game_engine.rooms.items():
            rooms_summary.append({
                "room_id": room_id,
                "name": room_data.get("name", "Unknown Room"),
                "theme": room_data.get("theme", "unknown"),
                "difficulty": room_data.get("difficulty", "medium"),
                "visited": room_data.get("visited", False),
                "has_monsters": len(room_data.get("monsters", [])) > 0,
                "has_traps": len(room_data.get("traps", [])) > 0,
                "has_puzzles": len(room_data.get("puzzles", [])) > 0,
                "exits": list(room_data.get("exits", {}).keys())
            })
        
        # Get active players
        active_players = []
        for player_id, character in self.game_engine.characters.items():
            active_players.append({
                "player_id": player_id,
                "character_name": character.name,
                "character_class": character.character_class,
                "level": character.level,
                "current_room": character.current_room,
                "health": f"{character.current_health}/{character.max_health}",
                "in_combat": character.in_combat
            })
        
        return {
            "success": True,
            "dungeon_overview": {
                "total_rooms": len(rooms_summary),
                "rooms": rooms_summary,
                "active_players": active_players,
                "custom_abilities": len(self.custom_abilities)
            }
        }
