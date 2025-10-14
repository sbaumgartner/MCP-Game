"""
Character system for MCP MUD Game - handles character creation, stats, and progression
"""
import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from config import CHARACTER_CLASSES
from dice_system import DiceSystem


@dataclass
class Equipment:
    """Equipment item data structure"""
    name: str
    item_type: str  # weapon, armor, accessory, consumable
    stats_bonus: Dict[str, int]
    damage_dice: Optional[str] = None
    armor_class_bonus: int = 0
    description: str = ""
    magical: bool = False


@dataclass
class Spell:
    """Spell data structure"""
    name: str
    level: int
    mana_cost: int
    effect_type: str  # damage, heal, buff, debuff, utility
    target_type: str  # self, single, area, all_enemies, all_allies
    damage_dice: Optional[str] = None
    description: str = ""
    duration: int = 0  # rounds, 0 for instant


class Character:
    """Player character class"""
    
    def __init__(self, player_id: str, name: str, character_class: str):
        self.player_id = player_id
        self.character_id = str(uuid.uuid4())
        self.name = name
        self.character_class = character_class
        self.level = 1
        self.experience = 0
        
        # Initialize stats from class
        if character_class not in CHARACTER_CLASSES:
            raise ValueError(f"Unknown character class: {character_class}")
        
        class_data = CHARACTER_CLASSES[character_class]
        self.base_stats = class_data.base_stats.copy()
        self.skills = class_data.skills.copy()
        
        # Derived stats
        self.max_health = self._calculate_max_health()
        self.current_health = self.max_health
        self.max_mana = self._calculate_max_mana()
        self.current_mana = self.max_mana
        self.armor_class = self._calculate_armor_class()
        
        # Equipment and inventory
        self.equipment = {}  # slot -> Equipment
        self.inventory = []  # List of Equipment
        self.spells_known = []  # List of Spell
        
        # Location and status
        self.current_room = "starting_room"
        self.status_effects = []  # List of active effects
        
        # Initialize starting equipment
        self._initialize_starting_equipment(class_data.starting_equipment)
        
        # Combat stats
        self.initiative = 0
        self.in_combat = False
        
        self.dice_system = DiceSystem()
    
    def _calculate_max_health(self) -> int:
        """Calculate maximum health based on constitution and level"""
        con_modifier = self.dice_system.calculate_stat_modifier(self.base_stats["constitution"])
        base_health = 10 + con_modifier  # Base health at level 1
        level_health = (self.level - 1) * (6 + con_modifier)  # Health per level
        return max(1, base_health + level_health)
    
    def _calculate_max_mana(self) -> int:
        """Calculate maximum mana based on intelligence and level"""
        int_modifier = self.dice_system.calculate_stat_modifier(self.base_stats["intelligence"])
        if self.character_class in ["mage", "cleric"]:
            base_mana = 5 + int_modifier
            level_mana = (self.level - 1) * (3 + int_modifier)
        else:
            base_mana = 2 + max(0, int_modifier)
            level_mana = (self.level - 1) * max(1, int_modifier)
        return max(0, base_mana + level_mana)
    
    def _calculate_armor_class(self) -> int:
        """Calculate armor class based on dexterity and equipment"""
        dex_modifier = self.dice_system.calculate_stat_modifier(self.base_stats["dexterity"])
        base_ac = 10 + dex_modifier
        
        # Add equipment bonuses
        equipment_ac = sum(item.armor_class_bonus for item in self.equipment.values())
        
        return base_ac + equipment_ac
    
    def _initialize_starting_equipment(self, starting_items: List[str]):
        """Initialize character with starting equipment"""
        # Define starting equipment items
        equipment_database = {
            "iron_sword": Equipment("Iron Sword", "weapon", {"strength": 1}, "1d8", 0, "A sturdy iron sword"),
            "wooden_staff": Equipment("Wooden Staff", "weapon", {"intelligence": 1}, "1d6", 0, "A simple wooden staff"),
            "dagger": Equipment("Dagger", "weapon", {"dexterity": 1}, "1d4", 0, "A sharp dagger"),
            "mace": Equipment("Mace", "weapon", {"strength": 1}, "1d6", 0, "A heavy mace"),
            "leather_armor": Equipment("Leather Armor", "armor", {}, None, 2, "Basic leather armor"),
            "mage_robes": Equipment("Mage Robes", "armor", {"intelligence": 1}, None, 1, "Flowing mage robes"),
            "chain_mail": Equipment("Chain Mail", "armor", {}, None, 4, "Heavy chain mail armor"),
            "wooden_shield": Equipment("Wooden Shield", "shield", {}, None, 1, "A wooden shield"),
            "lockpicks": Equipment("Lockpicks", "tool", {"dexterity": 1}, None, 0, "Thieves' tools"),
            "spell_component_pouch": Equipment("Spell Components", "accessory", {"intelligence": 1}, None, 0, "Magical components"),
            "holy_symbol": Equipment("Holy Symbol", "accessory", {"wisdom": 1}, None, 0, "A blessed holy symbol")
        }
        
        for item_name in starting_items:
            if item_name in equipment_database:
                item = equipment_database[item_name]
                self.inventory.append(item)
                
                # Auto-equip appropriate items
                if item.item_type == "weapon" and "weapon" not in self.equipment:
                    self.equipment["weapon"] = item
                elif item.item_type == "armor" and "armor" not in self.equipment:
                    self.equipment["armor"] = item
                elif item.item_type == "shield" and "shield" not in self.equipment:
                    self.equipment["shield"] = item
    
    def get_effective_stat(self, stat_name: str) -> int:
        """Get effective stat value including equipment bonuses"""
        base_value = self.base_stats.get(stat_name, 10)
        equipment_bonus = sum(
            item.stats_bonus.get(stat_name, 0) 
            for item in self.equipment.values()
        )
        return base_value + equipment_bonus
    
    def get_attack_bonus(self) -> int:
        """Calculate total attack bonus"""
        if "weapon" in self.equipment:
            weapon = self.equipment["weapon"]
            if weapon.item_type == "weapon":
                # Use strength for melee, dexterity for finesse weapons
                if weapon.name in ["Dagger"]:  # Finesse weapons
                    stat_bonus = self.dice_system.calculate_stat_modifier(
                        self.get_effective_stat("dexterity")
                    )
                else:
                    stat_bonus = self.dice_system.calculate_stat_modifier(
                        self.get_effective_stat("strength")
                    )
        else:
            # Unarmed attack uses strength
            stat_bonus = self.dice_system.calculate_stat_modifier(
                self.get_effective_stat("strength")
            )
        
        proficiency_bonus = (self.level - 1) // 4 + 2  # Standard D&D proficiency progression
        return stat_bonus + proficiency_bonus
    
    def take_damage(self, damage: int) -> Dict[str, Any]:
        """Apply damage to character"""
        actual_damage = min(damage, self.current_health)
        self.current_health -= actual_damage
        
        result = {
            "damage_taken": actual_damage,
            "current_health": self.current_health,
            "max_health": self.max_health,
            "is_unconscious": self.current_health <= 0
        }
        
        return result
    
    def heal(self, amount: int) -> Dict[str, Any]:
        """Heal character"""
        actual_healing = min(amount, self.max_health - self.current_health)
        self.current_health += actual_healing
        
        return {
            "healing_received": actual_healing,
            "current_health": self.current_health,
            "max_health": self.max_health
        }
    
    def spend_mana(self, amount: int) -> bool:
        """Spend mana for spells"""
        if self.current_mana >= amount:
            self.current_mana -= amount
            return True
        return False
    
    def restore_mana(self, amount: int) -> int:
        """Restore mana"""
        actual_restoration = min(amount, self.max_mana - self.current_mana)
        self.current_mana += actual_restoration
        return actual_restoration
    
    def rest(self) -> Dict[str, Any]:
        """Full rest - restore health and mana"""
        health_restored = self.max_health - self.current_health
        mana_restored = self.max_mana - self.current_mana
        
        self.current_health = self.max_health
        self.current_mana = self.max_mana
        
        return {
            "health_restored": health_restored,
            "mana_restored": mana_restored,
            "current_health": self.current_health,
            "current_mana": self.current_mana
        }
    
    def gain_experience(self, exp: int) -> Dict[str, Any]:
        """Gain experience and potentially level up"""
        self.experience += exp
        exp_needed = self.level * 1000  # Simple progression
        
        result = {
            "experience_gained": exp,
            "total_experience": self.experience,
            "level_up": False
        }
        
        if self.experience >= exp_needed:
            self.level += 1
            self.experience -= exp_needed
            
            # Recalculate derived stats
            old_health = self.max_health
            old_mana = self.max_mana
            
            self.max_health = self._calculate_max_health()
            self.max_mana = self._calculate_max_mana()
            
            # Restore health and mana on level up
            self.current_health = self.max_health
            self.current_mana = self.max_mana
            
            result.update({
                "level_up": True,
                "new_level": self.level,
                "health_increase": self.max_health - old_health,
                "mana_increase": self.max_mana - old_mana
            })
        
        return result
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert character to dictionary for database storage"""
        return {
            "player_id": self.player_id,
            "character_id": self.character_id,
            "name": self.name,
            "character_class": self.character_class,
            "level": self.level,
            "experience": self.experience,
            "base_stats": self.base_stats,
            "skills": self.skills,
            "max_health": self.max_health,
            "current_health": self.current_health,
            "max_mana": self.max_mana,
            "current_mana": self.current_mana,
            "armor_class": self.armor_class,
            "equipment": {slot: asdict(item) for slot, item in self.equipment.items()},
            "inventory": [asdict(item) for item in self.inventory],
            "spells_known": [asdict(spell) for spell in self.spells_known],
            "current_room": self.current_room,
            "status_effects": self.status_effects,
            "initiative": self.initiative,
            "in_combat": self.in_combat
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Character':
        """Create character from dictionary data"""
        character = cls.__new__(cls)
        
        # Basic attributes
        character.player_id = data["player_id"]
        character.character_id = data["character_id"]
        character.name = data["name"]
        character.character_class = data["character_class"]
        character.level = data["level"]
        character.experience = data["experience"]
        
        # Stats
        character.base_stats = data["base_stats"]
        character.skills = data["skills"]
        character.max_health = data["max_health"]
        character.current_health = data["current_health"]
        character.max_mana = data["max_mana"]
        character.current_mana = data["current_mana"]
        character.armor_class = data["armor_class"]
        
        # Equipment
        character.equipment = {
            slot: Equipment(**item_data) 
            for slot, item_data in data.get("equipment", {}).items()
        }
        character.inventory = [
            Equipment(**item_data) 
            for item_data in data.get("inventory", [])
        ]
        character.spells_known = [
            Spell(**spell_data) 
            for spell_data in data.get("spells_known", [])
        ]
        
        # Status
        character.current_room = data.get("current_room", "starting_room")
        character.status_effects = data.get("status_effects", [])
        character.initiative = data.get("initiative", 0)
        character.in_combat = data.get("in_combat", False)
        
        character.dice_system = DiceSystem()
        
        return character
