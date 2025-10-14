"""
Dice rolling and skill check system for MCP MUD Game
"""
import random
from typing import Dict, Tuple, Optional, List
from config import DIFFICULTY_CLASSES


class DiceSystem:
    def __init__(self):
        """Initialize dice system with random seed"""
        random.seed()
    
    def roll_d20(self) -> int:
        """Roll a 20-sided die"""
        return random.randint(1, 20)
    
    def roll_dice(self, num_dice: int, die_size: int, modifier: int = 0) -> Tuple[int, List[int]]:
        """
        Roll multiple dice and return total and individual rolls
        
        Args:
            num_dice: Number of dice to roll
            die_size: Size of each die (e.g., 6 for d6, 20 for d20)
            modifier: Modifier to add to total
            
        Returns:
            Tuple of (total, individual_rolls)
        """
        rolls = [random.randint(1, die_size) for _ in range(num_dice)]
        total = sum(rolls) + modifier
        return total, rolls
    
    def calculate_stat_modifier(self, stat_value: int) -> int:
        """Calculate D&D style stat modifier"""
        return (stat_value - 10) // 2
    
    def skill_check(self, stat_value: int, difficulty: str, 
                   skill_bonus: int = 0, advantage: bool = False, 
                   disadvantage: bool = False) -> Dict[str, any]:
        """
        Perform a skill check
        
        Args:
            stat_value: Character's stat value (8-20 typically)
            difficulty: Difficulty class name from config
            skill_bonus: Additional skill bonus
            advantage: Roll twice, take higher
            disadvantage: Roll twice, take lower
            
        Returns:
            Dictionary with result details
        """
        if difficulty not in DIFFICULTY_CLASSES:
            raise ValueError(f"Unknown difficulty: {difficulty}")
        
        dc = DIFFICULTY_CLASSES[difficulty]
        stat_modifier = self.calculate_stat_modifier(stat_value)
        
        # Roll dice
        if advantage or disadvantage:
            roll1 = self.roll_d20()
            roll2 = self.roll_d20()
            if advantage:
                roll = max(roll1, roll2)
                roll_type = "advantage"
            else:
                roll = min(roll1, roll2)
                roll_type = "disadvantage"
            raw_rolls = [roll1, roll2]
        else:
            roll = self.roll_d20()
            roll_type = "normal"
            raw_rolls = [roll]
        
        # Calculate total
        total = roll + stat_modifier + skill_bonus
        success = total >= dc
        
        # Determine success level
        if roll == 20:
            success_level = "critical_success"
        elif roll == 1:
            success_level = "critical_failure"
        elif success:
            margin = total - dc
            if margin >= 10:
                success_level = "great_success"
            elif margin >= 5:
                success_level = "good_success"
            else:
                success_level = "success"
        else:
            success_level = "failure"
        
        return {
            "success": success,
            "total": total,
            "roll": roll,
            "raw_rolls": raw_rolls,
            "stat_modifier": stat_modifier,
            "skill_bonus": skill_bonus,
            "difficulty_class": dc,
            "difficulty_name": difficulty,
            "roll_type": roll_type,
            "success_level": success_level,
            "margin": total - dc
        }
    
    def damage_roll(self, damage_dice: str, modifier: int = 0) -> Dict[str, any]:
        """
        Roll damage dice
        
        Args:
            damage_dice: Dice notation like "1d6", "2d8", "3d4+2"
            modifier: Additional damage modifier
            
        Returns:
            Dictionary with damage details
        """
        # Parse dice notation
        if '+' in damage_dice:
            dice_part, mod_part = damage_dice.split('+')
            modifier += int(mod_part)
        elif '-' in damage_dice:
            dice_part, mod_part = damage_dice.split('-')
            modifier -= int(mod_part)
        else:
            dice_part = damage_dice
        
        # Parse number and size of dice
        num_dice, die_size = dice_part.split('d')
        num_dice = int(num_dice)
        die_size = int(die_size)
        
        # Roll dice
        total, rolls = self.roll_dice(num_dice, die_size, modifier)
        
        return {
            "total_damage": max(0, total),  # Minimum 0 damage
            "individual_rolls": rolls,
            "modifier": modifier,
            "dice_notation": damage_dice,
            "num_dice": num_dice,
            "die_size": die_size
        }
    
    def initiative_roll(self, dexterity: int) -> Dict[str, any]:
        """Roll initiative for combat order"""
        dex_modifier = self.calculate_stat_modifier(dexterity)
        roll = self.roll_d20()
        total = roll + dex_modifier
        
        return {
            "initiative": total,
            "roll": roll,
            "dexterity_modifier": dex_modifier
        }
    
    def saving_throw(self, stat_value: int, difficulty: str, 
                    proficiency_bonus: int = 0) -> Dict[str, any]:
        """Perform a saving throw"""
        return self.skill_check(
            stat_value=stat_value,
            difficulty=difficulty,
            skill_bonus=proficiency_bonus
        )
    
    def attack_roll(self, attack_bonus: int, armor_class: int, 
                   advantage: bool = False, disadvantage: bool = False) -> Dict[str, any]:
        """
        Perform an attack roll
        
        Args:
            attack_bonus: Total attack bonus (stat + proficiency + weapon)
            armor_class: Target's armor class
            advantage: Roll with advantage
            disadvantage: Roll with disadvantage
            
        Returns:
            Dictionary with attack result
        """
        # Roll dice
        if advantage or disadvantage:
            roll1 = self.roll_d20()
            roll2 = self.roll_d20()
            if advantage:
                roll = max(roll1, roll2)
                roll_type = "advantage"
            else:
                roll = min(roll1, roll2)
                roll_type = "disadvantage"
            raw_rolls = [roll1, roll2]
        else:
            roll = self.roll_d20()
            roll_type = "normal"
            raw_rolls = [roll]
        
        total = roll + attack_bonus
        hit = total >= armor_class
        
        # Determine hit type
        if roll == 20:
            hit_type = "critical_hit"
            hit = True  # Natural 20 always hits
        elif roll == 1:
            hit_type = "critical_miss"
            hit = False  # Natural 1 always misses
        elif hit:
            hit_type = "hit"
        else:
            hit_type = "miss"
        
        return {
            "hit": hit,
            "total": total,
            "roll": roll,
            "raw_rolls": raw_rolls,
            "attack_bonus": attack_bonus,
            "armor_class": armor_class,
            "roll_type": roll_type,
            "hit_type": hit_type,
            "margin": total - armor_class
        }
