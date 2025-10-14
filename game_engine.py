"""
Core game engine for MCP MUD Game
"""
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from database_manager import DatabaseManager
from character_system import Character
from dice_system import DiceSystem
from config import DIFFICULTY_CLASSES, ROOM_THEMES


class GameEngine:
    def __init__(self):
        """Initialize game engine"""
        self.db_manager = DatabaseManager()
        self.dice_system = DiceSystem()
        self.characters = {}  # Cache for active characters
        self.rooms = {}  # Cache for rooms
        # Import here to avoid circular imports
        from dungeon_manager import DungeonManager
        self.dungeon_manager = DungeonManager(self)
        self._initialize_starting_room()
    
    def _initialize_starting_room(self):
        """Create the starting room if it doesn't exist"""
        starting_room_data = {
            "room_id": "starting_room",
            "name": "The Adventurer's Hall",
            "description": "A warm, welcoming hall where adventurers gather before embarking on their journeys. Torches line the stone walls, and a large fireplace crackles in the center. The hall awaits the Dungeon Master to open passages into the unknown depths of the dungeon.",
            "theme": "starting_area",
            "exits": {},  # No exits initially - DM will generate them
            "items": ["torch", "rope"],
            "monsters": [],
            "puzzles": [],
            "difficulty": "trivial",
            "visited": True,
            "created_time": datetime.now(timezone.utc).isoformat(),
            "players_present": []
        }
        
        existing_room = self.db_manager.get_room("starting_room")
        if not existing_room:
            self.db_manager.create_room(starting_room_data)
        else:
            # Update existing room to remove broken connections if they exist
            if existing_room.get('exits'):
                # Check if any connected rooms actually exist
                valid_exits = {}
                for direction, target_room in existing_room.get('exits', {}).items():
                    if self.db_manager.get_room(target_room):
                        valid_exits[direction] = target_room
                
                # Update the room with only valid exits
                if valid_exits != existing_room.get('exits', {}):
                    existing_room['exits'] = valid_exits
                    self.db_manager.update_room(existing_room['room_id'], {'exits': valid_exits})
        
        self.rooms["starting_room"] = starting_room_data
    
    def _log_action(self, player_id: str, action_type: str, action_details: Dict[str, Any], 
                   result: str = "Success", room_id: Optional[str] = None) -> None:
        """Log player action for monitoring dashboard."""
        try:
            # Get player's current room if not provided
            if not room_id:
                character = self.get_character(player_id)
                room_id = character.get('current_room', 'unknown') if character else 'unknown'
            
            action_data = {
                'action_id': str(uuid.uuid4()),
                'player_id': player_id,
                'action_type': action_type,
                'action_details': action_details,
                'result': result,
                'room_id': room_id,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'ttl': int((datetime.now(timezone.utc).timestamp() + 86400))  # 24 hour TTL
            }
            
            # Store in action queue table
            self.db_manager.dynamodb.Table('mud_action_queue').put_item(Item=action_data)
            
        except Exception as e:
            print(f"Error logging action: {e}")  # Don't fail the action if logging fails
    
    def cleanup_broken_connections(self) -> Dict[str, Any]:
        """Clean up broken room connections in the database."""
        try:
            fixed_rooms = []
            total_fixes = 0
            
            # Get all rooms
            rooms = self.db_manager.get_all_rooms()
            
            for room_data in rooms:
                room_id = room_data.get('room_id')
                exits = room_data.get('exits', {})
                valid_exits = {}
                
                # Check each exit
                for direction, target_room in exits.items():
                    if self.db_manager.get_room(target_room):
                        valid_exits[direction] = target_room
                    else:
                        total_fixes += 1
                
                # Update room if exits changed
                if valid_exits != exits:
                    self.db_manager.update_room(room_id, {'exits': valid_exits})
                    fixed_rooms.append({
                        'room_id': room_id,
                        'room_name': room_data.get('name', 'Unknown'),
                        'removed_exits': len(exits) - len(valid_exits),
                        'remaining_exits': list(valid_exits.keys())
                    })
            
            self._log_action("system", "cleanup_broken_connections", {
                'fixed_rooms': len(fixed_rooms),
                'total_fixes': total_fixes
            }, "Success")
            
            return {
                'success': True,
                'message': f'Fixed {total_fixes} broken connections in {len(fixed_rooms)} rooms',
                'fixed_rooms': fixed_rooms,
                'total_fixes': total_fixes
            }
            
        except Exception as e:
            self._log_action("system", "cleanup_broken_connections", {}, f"Error - {str(e)}")
            return {
                'success': False,
                'error': f'Error cleaning up connections: {str(e)}'
            }
    
    def create_character(self, player_id: str, name: str, character_class: str) -> Dict[str, Any]:
        """Create a new character"""
        try:
            # Log the action attempt
            action_details = {
                'character_name': name,
                'character_class': character_class
            }
            
            # Check if player already has a character
            existing_player = self.db_manager.get_player(player_id)
            if existing_player:
                self._log_action(player_id, "create_character", action_details, "Failed - Character exists")
                return {
                    "success": False,
                    "error": "Player already has a character",
                    "character_id": existing_player.get("character_id")
                }
            
            # Create new character
            character = Character(player_id, name, character_class)
            character_data = character.to_dict()
            
            # Save to database
            success = self.db_manager.create_player(character_data)
            if success:
                self.characters[player_id] = character
                self._log_action(player_id, "create_character", action_details, "Success", "starting_room")
                return {
                    "success": True,
                    "character_id": character.character_id,
                    "message": f"Character '{name}' created successfully as a {character_class}",
                    "character_data": character_data
                }
            else:
                self._log_action(player_id, "create_character", action_details, "Failed - Database error")
                return {
                    "success": False,
                    "error": "Failed to save character to database"
                }
        
        except Exception as e:
            action_details = {'character_name': name, 'character_class': character_class}
            self._log_action(player_id, "create_character", action_details, f"Error - {str(e)}")
            return {
                "success": False,
                "error": f"Error creating character: {str(e)}"
            }
    
    def get_character(self, player_id: str) -> Optional[Character]:
        """Get character for player, loading from database if needed"""
        if player_id in self.characters:
            return self.characters[player_id]
        
        # Load from database
        player_data = self.db_manager.get_player(player_id)
        if player_data:
            character = Character.from_dict(player_data)
            self.characters[player_id] = character
            return character
        
        return None
    
    def move_character(self, player_id: str, direction: str) -> Dict[str, Any]:
        """Move character in specified direction"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        # Get current room
        current_room = self.get_room(character.current_room)
        if not current_room:
            return {"success": False, "error": "Current room not found"}
        
        # Check if direction is valid
        exits = current_room.get("exits", {})
        if direction not in exits:
            available_exits = ", ".join(exits.keys()) if exits else "none"
            return {
                "success": False,
                "error": f"Cannot go {direction}. Available exits: {available_exits}"
            }
        
        # Get destination room
        destination_id = exits[direction]
        destination_room = self.get_room(destination_id)
        
        # If room doesn't exist, generate it
        if not destination_room:
            generation_result = self.generate_room("dungeon_corridor", "medium", [character.current_room])
            if generation_result["success"]:
                destination_room = generation_result["room_data"]
                destination_id = destination_room["room_id"]
                # Update the exit to point to the new room
                current_room["exits"][direction] = destination_id
                self.db_manager.update_room(character.current_room, {"exits": current_room["exits"]})
            else:
                return {"success": False, "error": "Failed to generate destination room"}
        
        # Move character
        old_room = character.current_room
        character.current_room = destination_id
        
        # Update database
        self.db_manager.update_player(player_id, {"current_room": destination_id})
        
        # Mark room as visited
        if not destination_room.get("visited", False):
            destination_room["visited"] = True
            self.db_manager.update_room(destination_id, {"visited": True})
        
        return {
            "success": True,
            "message": f"You move {direction}.",
            "old_room": old_room,
            "new_room": destination_id,
            "room_description": self._get_room_description(destination_room),
            "room_data": destination_room
        }
    
    def examine_object(self, player_id: str, target: str) -> Dict[str, Any]:
        """Examine an object, room, or creature"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        current_room = self.get_room(character.current_room)
        if not current_room:
            return {"success": False, "error": "Current room not found"}
        
        target_lower = target.lower()
        
        # Examine room
        if target_lower in ["room", "area", "around", "here"]:
            return {
                "success": True,
                "description": self._get_room_description(current_room),
                "room_data": current_room
            }
        
        # Examine items in room
        room_items = current_room.get("items", [])
        for item in room_items:
            if target_lower in item.lower():
                return {
                    "success": True,
                    "description": self._get_item_description(item),
                    "item_data": {"name": item, "location": "room"}
                }
        
        # Examine inventory items
        for item in character.inventory:
            if target_lower in item.name.lower():
                return {
                    "success": True,
                    "description": item.description,
                    "item_data": {"name": item.name, "location": "inventory", "stats": item.stats_bonus}
                }
        
        # Examine monsters
        room_monsters = current_room.get("monsters", [])
        for monster in room_monsters:
            if target_lower in monster.get("name", "").lower():
                return {
                    "success": True,
                    "description": monster.get("description", f"A {monster['name']}"),
                    "monster_data": monster
                }
        
        return {
            "success": False,
            "error": f"You don't see '{target}' here."
        }
    
    def attempt_skill_check(self, player_id: str, skill_type: str, target: str = None) -> Dict[str, Any]:
        """Attempt a skill check"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        # Map skill types to stats
        skill_stat_map = {
            "strength": "strength",
            "str": "strength",
            "intelligence": "intelligence",
            "int": "intelligence",
            "dexterity": "dexterity",
            "dex": "dexterity",
            "constitution": "constitution",
            "con": "constitution",
            "wisdom": "wisdom",
            "wis": "wisdom",
            "charisma": "charisma",
            "cha": "charisma",
            "lockpicking": "dexterity",
            "stealth": "dexterity",
            "intimidate": "charisma",
            "arcane_knowledge": "intelligence",
            "melee_combat": "strength"
        }
        
        if skill_type not in skill_stat_map:
            return {"success": False, "error": f"Unknown skill type: {skill_type}"}
        
        stat_name = skill_stat_map[skill_type]
        stat_value = character.get_effective_stat(stat_name)
        
        # Determine skill bonus
        skill_bonus = 0
        if skill_type in character.skills:
            skill_bonus = 2 + (character.level - 1) // 2  # Proficiency bonus
        
        # Determine difficulty based on target or default to medium
        difficulty = "medium"
        if target:
            current_room = self.get_room(character.current_room)
            if current_room:
                # Adjust difficulty based on room or target
                room_difficulty = current_room.get("difficulty", "medium")
                difficulty = room_difficulty
        
        # Perform skill check
        result = self.dice_system.skill_check(stat_value, difficulty, skill_bonus)
        
        # Add context
        result.update({
            "skill_type": skill_type,
            "stat_used": stat_name,
            "stat_value": stat_value,
            "character_name": character.name,
            "target": target
        })
        
        return {
            "success": True,
            "skill_check_result": result,
            "message": self._format_skill_check_message(result)
        }
    
    def rest_character(self, player_id: str) -> Dict[str, Any]:
        """Allow character to rest and recover"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        # Check if character is in combat
        if character.in_combat:
            return {"success": False, "error": "Cannot rest while in combat"}
        
        # Perform rest
        rest_result = character.rest()
        
        # Update database
        self.db_manager.update_player(player_id, {
            "current_health": character.current_health,
            "current_mana": character.current_mana
        })
        
        return {
            "success": True,
            "message": "You take a long rest and feel refreshed.",
            "rest_result": rest_result
        }
    
    def get_character_status(self, player_id: str) -> Dict[str, Any]:
        """Get character's current status"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        current_room = self.get_room(character.current_room)
        room_name = current_room.get("name", "Unknown Location") if current_room else "Unknown Location"
        
        return {
            "success": True,
            "character_data": {
                "name": character.name,
                "class": character.character_class,
                "level": character.level,
                "experience": character.experience,
                "health": f"{character.current_health}/{character.max_health}",
                "mana": f"{character.current_mana}/{character.max_mana}",
                "armor_class": character.armor_class,
                "location": room_name,
                "room_id": character.current_room,
                "stats": {
                    "strength": character.get_effective_stat("strength"),
                    "intelligence": character.get_effective_stat("intelligence"),
                    "dexterity": character.get_effective_stat("dexterity"),
                    "constitution": character.get_effective_stat("constitution"),
                    "wisdom": character.get_effective_stat("wisdom"),
                    "charisma": character.get_effective_stat("charisma")
                },
                "equipment": {slot: item.name for slot, item in character.equipment.items()},
                "inventory": [item.name for item in character.inventory],
                "skills": character.skills,
                "in_combat": character.in_combat
            }
        }
    
    def get_room(self, room_id: str) -> Optional[Dict[str, Any]]:
        """Get room data, loading from database if needed"""
        if room_id in self.rooms:
            return self.rooms[room_id]
        
        # Load from database
        room_data = self.db_manager.get_room(room_id)
        if room_data:
            self.rooms[room_id] = room_data
            return room_data
        
        return None
    
    def _get_room_description(self, room_data: Dict[str, Any]) -> str:
        """Generate full room description"""
        description = room_data.get("description", "An unremarkable room.")
        
        # Add items
        items = room_data.get("items", [])
        if items:
            description += f"\n\nYou see: {', '.join(items)}"
        
        # Add monsters
        monsters = room_data.get("monsters", [])
        if monsters:
            monster_names = [monster.get("name", "creature") for monster in monsters]
            description += f"\n\nCreatures present: {', '.join(monster_names)}"
        
        # Add exits
        exits = room_data.get("exits", {})
        if exits:
            exit_list = ", ".join(exits.keys())
            description += f"\n\nExits: {exit_list}"
        
        return description
    
    def _get_item_description(self, item_name: str) -> str:
        """Get description for a room item"""
        # Simple item descriptions - could be expanded with a proper item database
        item_descriptions = {
            "torch": "A wooden torch that provides light in dark places.",
            "rope": "A sturdy rope, useful for climbing or binding.",
            "chest": "A wooden chest that might contain treasure.",
            "lever": "A metal lever built into the wall.",
            "door": "A heavy wooden door.",
            "key": "A small metal key.",
            "potion": "A small bottle containing a mysterious liquid."
        }
        
        return item_descriptions.get(item_name.lower(), f"A {item_name}.")
    
    def _format_skill_check_message(self, result: Dict[str, Any]) -> str:
        """Format skill check result into a readable message"""
        skill_type = result["skill_type"]
        success = result["success"]
        total = result["total"]
        roll = result["roll"]
        success_level = result["success_level"]
        
        if success_level == "critical_success":
            return f"Critical success! You rolled a natural 20 for your {skill_type} check (total: {total}). Exceptional result!"
        elif success_level == "critical_failure":
            return f"Critical failure! You rolled a natural 1 for your {skill_type} check (total: {total}). Something went very wrong!"
        elif success:
            if success_level == "great_success":
                return f"Great success! Your {skill_type} check succeeded brilliantly (rolled {roll}, total: {total})."
            elif success_level == "good_success":
                return f"Good success! Your {skill_type} check succeeded well (rolled {roll}, total: {total})."
            else:
                return f"Success! Your {skill_type} check succeeded (rolled {roll}, total: {total})."
        else:
            return f"Failure. Your {skill_type} check failed (rolled {roll}, total: {total})."
    
    # Combat and action systems
    def attack_target(self, player_id: str, target: str, weapon: str = None) -> Dict[str, Any]:
        """Attack a target"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        current_room = self.get_room(character.current_room)
        if not current_room:
            return {"success": False, "error": "Current room not found"}
        
        # Find target monster
        target_monster = None
        for monster in current_room.get("monsters", []):
            if target.lower() in monster.get("name", "").lower():
                target_monster = monster
                break
        
        if not target_monster:
            return {"success": False, "error": f"No target named '{target}' found in this room"}
        
        # Perform attack roll
        attack_bonus = character.get_attack_bonus()
        armor_class = target_monster.get("armor_class", 12)
        
        attack_result = self.dice_system.attack_roll(attack_bonus, armor_class)
        
        result = {
            "success": True,
            "attacker": character.name,
            "target": target_monster["name"],
            "attack_result": attack_result
        }
        
        if attack_result["hit"]:
            # Calculate damage
            weapon_equipped = character.equipment.get("weapon")
            if weapon_equipped and weapon_equipped.damage_dice:
                damage_dice = weapon_equipped.damage_dice
            else:
                damage_dice = "1d4"  # Unarmed attack
            
            # Add strength modifier to damage
            str_modifier = self.dice_system.calculate_stat_modifier(
                character.get_effective_stat("strength")
            )
            
            damage_result = self.dice_system.damage_roll(damage_dice, str_modifier)
            
            # Apply critical hit
            if attack_result["hit_type"] == "critical_hit":
                damage_result["total_damage"] *= 2
                result["critical_hit"] = True
            
            # Apply damage to monster
            target_monster["health"] = target_monster.get("health", 20) - damage_result["total_damage"]
            
            result.update({
                "damage_dealt": damage_result["total_damage"],
                "damage_result": damage_result,
                "target_health_remaining": max(0, target_monster["health"])
            })
            
            # Check if monster is defeated
            if target_monster["health"] <= 0:
                result["target_defeated"] = True
                # Remove monster from room
                current_room["monsters"] = [m for m in current_room["monsters"] if m != target_monster]
                # Award experience
                exp_gained = target_monster.get("experience_reward", 50)
                exp_result = character.gain_experience(exp_gained)
                result["experience_gained"] = exp_result
                
                # Update room in database
                self.db_manager.update_room(character.current_room, {"monsters": current_room["monsters"]})
            else:
                result["target_defeated"] = False
                # Update room with monster's new health
                self.db_manager.update_room(character.current_room, {"monsters": current_room["monsters"]})
            
            result["message"] = self._format_attack_message(result)
        else:
            result["message"] = f"Your attack against {target_monster['name']} misses!"
        
        # Update character in database
        self.db_manager.update_player(player_id, character.to_dict())
        
        return result
    
    def cast_spell(self, player_id: str, spell_name: str, target: str = None) -> Dict[str, Any]:
        """Cast a spell"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        # Check if character knows the spell
        spell_data = None
        for spell in character.spells_known:
            if spell.name.lower() == spell_name.lower():
                spell_data = spell
                break
        
        # If not found in known spells, check class default spells
        if not spell_data:
            default_spells = self._get_default_spells(character.character_class)
            for spell in default_spells:
                if spell["name"].lower() == spell_name.lower():
                    spell_data = spell
                    break
        
        if not spell_data:
            return {"success": False, "error": f"You don't know the spell '{spell_name}'"}
        
        # Check mana cost
        mana_cost = spell_data.get("mana_cost", 5) if isinstance(spell_data, dict) else spell_data.mana_cost
        if not character.spend_mana(mana_cost):
            return {"success": False, "error": f"Not enough mana to cast {spell_name} (requires {mana_cost})"}
        
        # Cast the spell
        result = self._execute_spell(character, spell_data, target)
        
        # Update character in database
        self.db_manager.update_player(player_id, character.to_dict())
        
        return result
    
    def use_item(self, player_id: str, item_name: str, target: str = None) -> Dict[str, Any]:
        """Use an item from inventory"""
        character = self.get_character(player_id)
        if not character:
            return {"success": False, "error": "Character not found"}
        
        # Find item in inventory
        item_to_use = None
        for item in character.inventory:
            if item.name.lower() == item_name.lower():
                item_to_use = item
                break
        
        if not item_to_use:
            return {"success": False, "error": f"You don't have '{item_name}' in your inventory"}
        
        # Use the item based on its type
        result = self._execute_item_use(character, item_to_use, target)
        
        # Remove consumable items from inventory
        if item_to_use.item_type == "consumable" and result.get("success", False):
            character.inventory.remove(item_to_use)
        
        # Update character in database
        self.db_manager.update_player(player_id, character.to_dict())
        
        return result
    
    def _get_default_spells(self, character_class: str) -> List[Dict[str, Any]]:
        """Get default spells for character class"""
        default_spells = {
            "mage": [
                {"name": "Magic Missile", "mana_cost": 3, "damage_dice": "1d4+1", "effect_type": "damage"},
                {"name": "Fireball", "mana_cost": 8, "damage_dice": "3d6", "effect_type": "damage"},
                {"name": "Shield", "mana_cost": 2, "effect_type": "buff", "duration": 5}
            ],
            "cleric": [
                {"name": "Heal", "mana_cost": 4, "healing_dice": "2d4+2", "effect_type": "heal"},
                {"name": "Turn Undead", "mana_cost": 6, "effect_type": "utility"},
                {"name": "Divine Favor", "mana_cost": 3, "effect_type": "buff", "duration": 3}
            ],
            "warrior": [
                {"name": "Battle Cry", "mana_cost": 2, "effect_type": "buff", "duration": 3}
            ],
            "rogue": [
                {"name": "Stealth", "mana_cost": 3, "effect_type": "utility", "duration": 5}
            ]
        }
        
        return default_spells.get(character_class, [])
    
    def _execute_spell(self, character: Character, spell_data: Any, target: str = None) -> Dict[str, Any]:
        """Execute spell effects"""
        spell_name = spell_data.get("name") if isinstance(spell_data, dict) else spell_data.name
        effect_type = spell_data.get("effect_type") if isinstance(spell_data, dict) else spell_data.effect_type
        
        result = {
            "success": True,
            "spell_name": spell_name,
            "caster": character.name
        }
        
        if effect_type == "damage":
            # Damage spell
            current_room = self.get_room(character.current_room)
            if not current_room:
                return {"success": False, "error": "Current room not found"}
            
            # Find target
            target_monster = None
            if target:
                for monster in current_room.get("monsters", []):
                    if target.lower() in monster.get("name", "").lower():
                        target_monster = monster
                        break
            
            if not target_monster:
                return {"success": False, "error": f"No valid target found for {spell_name}"}
            
            # Calculate spell damage
            damage_dice = spell_data.get("damage_dice", "1d6")
            int_modifier = self.dice_system.calculate_stat_modifier(
                character.get_effective_stat("intelligence")
            )
            
            damage_result = self.dice_system.damage_roll(damage_dice, int_modifier)
            
            # Apply damage
            target_monster["health"] = target_monster.get("health", 20) - damage_result["total_damage"]
            
            result.update({
                "target": target_monster["name"],
                "damage_dealt": damage_result["total_damage"],
                "target_health_remaining": max(0, target_monster["health"])
            })
            
            if target_monster["health"] <= 0:
                result["target_defeated"] = True
                current_room["monsters"] = [m for m in current_room["monsters"] if m != target_monster]
                self.db_manager.update_room(character.current_room, {"monsters": current_room["monsters"]})
            
            result["message"] = f"{character.name} casts {spell_name} at {target_monster['name']} for {damage_result['total_damage']} damage!"
        
        elif effect_type == "heal":
            # Healing spell
            healing_dice = spell_data.get("healing_dice", "1d8")
            wis_modifier = self.dice_system.calculate_stat_modifier(
                character.get_effective_stat("wisdom")
            )
            
            # Parse healing dice (similar to damage dice)
            if '+' in healing_dice:
                dice_part, mod_part = healing_dice.split('+')
                base_healing = int(mod_part)
            else:
                dice_part = healing_dice
                base_healing = 0
            
            num_dice, die_size = dice_part.split('d')
            healing_total, rolls = self.dice_system.roll_dice(int(num_dice), int(die_size), base_healing + wis_modifier)
            
            heal_result = character.heal(healing_total)
            
            result.update({
                "healing_amount": heal_result["healing_received"],
                "current_health": heal_result["current_health"],
                "message": f"{character.name} casts {spell_name} and recovers {heal_result['healing_received']} health!"
            })
        
        elif effect_type == "buff":
            # Buff spell (simplified)
            duration = spell_data.get("duration", 3)
            result.update({
                "buff_applied": spell_name,
                "duration": duration,
                "message": f"{character.name} casts {spell_name} and feels empowered!"
            })
        
        else:
            # Utility spell
            result["message"] = f"{character.name} casts {spell_name}!"
        
        return result
    
    def _execute_item_use(self, character: Character, item: Any, target: str = None) -> Dict[str, Any]:
        """Execute item usage effects"""
        result = {
            "success": True,
            "item_used": item.name,
            "user": character.name
        }
        
        # Simple item effects based on name
        item_name_lower = item.name.lower()
        
        if "potion" in item_name_lower:
            if "healing" in item_name_lower or "health" in item_name_lower:
                # Healing potion
                healing_amount = 20  # Fixed healing for simplicity
                heal_result = character.heal(healing_amount)
                result.update({
                    "healing_amount": heal_result["healing_received"],
                    "current_health": heal_result["current_health"],
                    "message": f"{character.name} drinks a {item.name} and recovers {heal_result['healing_received']} health!"
                })
            elif "mana" in item_name_lower:
                # Mana potion
                mana_amount = 15
                restored = character.restore_mana(mana_amount)
                result.update({
                    "mana_restored": restored,
                    "current_mana": character.current_mana,
                    "message": f"{character.name} drinks a {item.name} and recovers {restored} mana!"
                })
        elif "torch" in item_name_lower:
            result["message"] = f"{character.name} lights a {item.name}. The area is now illuminated!"
        elif "rope" in item_name_lower:
            result["message"] = f"{character.name} uses {item.name}. It might be useful for climbing!"
        else:
            result["message"] = f"{character.name} uses {item.name}."
        
        return result
    
    def _format_attack_message(self, attack_result: Dict[str, Any]) -> str:
        """Format attack result into readable message"""
        attacker = attack_result["attacker"]
        target = attack_result["target"]
        hit = attack_result["attack_result"]["hit"]
        
        if not hit:
            return f"{attacker}'s attack against {target} misses!"
        
        damage = attack_result["damage_dealt"]
        critical = attack_result.get("critical_hit", False)
        defeated = attack_result.get("target_defeated", False)
        
        message = f"{attacker} attacks {target}"
        
        if critical:
            message += " with a critical hit"
        
        message += f" for {damage} damage!"
        
        if defeated:
            message += f" {target} is defeated!"
        
        return message
    
    # DM methods - delegate to dungeon manager
    def generate_room(self, theme: str, difficulty: str, connections: List[str]) -> Dict[str, Any]:
        """Generate a new room"""
        return self.dungeon_manager.generate_room(theme, difficulty, connections)
    
    def add_encounter(self, room_id: str, encounter_type: str) -> Dict[str, Any]:
        """Add encounter to room"""
        return self.dungeon_manager.add_encounter(room_id, encounter_type)
    
    def create_custom_ability(self, name: str, description: str, mechanics: Dict[str, Any]) -> Dict[str, Any]:
        """Create custom ability"""
        return self.dungeon_manager.create_custom_ability(name, description, mechanics)
    
    def update_room_description(self, room_id: str, new_description: str) -> Dict[str, Any]:
        """Update room description"""
        return self.dungeon_manager.update_room_description(room_id, new_description)
    
    def get_dungeon_overview(self) -> Dict[str, Any]:
        """Get dungeon overview"""
        return self.dungeon_manager.get_dungeon_overview()
