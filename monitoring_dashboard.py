#!/usr/bin/env python3
"""
MUD Game Monitoring Dashboard
Real-time view of player actions and dungeon structure
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import boto3
from botocore.exceptions import ClientError
import threading
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mud-game-monitor-secret'
socketio = SocketIO(app, cors_allowed_origins="*")

class GameMonitor:
    def __init__(self):
        """Initialize the game monitor with DynamoDB connection."""
        self.dynamodb = boto3.resource(
            'dynamodb',
            endpoint_url='http://dynamodb-local:8000',
            region_name='us-east-1',
            aws_access_key_id='dummy',
            aws_secret_access_key='dummy'
        )
        
        # Get table references
        self.players_table = self.dynamodb.Table('mud_players')
        self.rooms_table = self.dynamodb.Table('mud_rooms')
        self.game_state_table = self.dynamodb.Table('mud_game_state')
        self.action_queue_table = self.dynamodb.Table('mud_action_queue')
        
        # Cache for tracking changes
        self.last_action_count = 0
        self.last_room_count = 0
        self.action_log = []
        self.dungeon_map = {}
        
    def get_player_actions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent player actions from the action queue."""
        try:
            response = self.action_queue_table.scan(
                Limit=limit,
                ScanIndexForward=False  # Most recent first
            )
            
            actions = []
            for item in response.get('Items', []):
                action = {
                    'timestamp': item.get('timestamp', ''),
                    'player_id': item.get('player_id', 'Unknown'),
                    'action_type': item.get('action_type', 'Unknown'),
                    'details': item.get('action_details', {}),
                    'result': item.get('result', 'Pending'),
                    'room_id': item.get('room_id', 'Unknown')
                }
                actions.append(action)
            
            # Sort by timestamp (newest first)
            actions.sort(key=lambda x: x['timestamp'], reverse=True)
            return actions
            
        except ClientError as e:
            logger.error(f"Error fetching player actions: {e}")
            return []
    
    def get_all_players(self) -> List[Dict[str, Any]]:
        """Get all active players and their status."""
        try:
            response = self.players_table.scan()
            
            players = []
            for item in response.get('Items', []):
                player = {
                    'player_id': item.get('player_id', 'Unknown'),
                    'character_name': item.get('character_name', 'Unknown'),
                    'character_class': item.get('character_class', 'Unknown'),
                    'level': item.get('level', 1),
                    'health': item.get('health', 0),
                    'max_health': item.get('max_health', 0),
                    'mana': item.get('mana', 0),
                    'max_mana': item.get('max_mana', 0),
                    'current_room': item.get('current_room', 'Unknown'),
                    'stats': item.get('stats', {}),
                    'inventory': item.get('inventory', []),
                    'last_action': item.get('last_action_time', 'Never')
                }
                players.append(player)
            
            return players
            
        except ClientError as e:
            logger.error(f"Error fetching players: {e}")
            return []
    
    def get_dungeon_structure(self) -> Dict[str, Any]:
        """Get the complete dungeon structure and map."""
        try:
            response = self.rooms_table.scan()
            
            rooms = {}
            connections = []
            
            for item in response.get('Items', []):
                room_id = item.get('room_id', 'unknown')
                room_data = {
                    'room_id': room_id,
                    'name': item.get('name', 'Unnamed Room'),
                    'description': item.get('description', 'No description'),
                    'theme': item.get('theme', 'generic'),
                    'difficulty': item.get('difficulty', 'easy'),
                    'exits': item.get('exits', {}),
                    'items': item.get('items', []),
                    'monsters': item.get('monsters', []),
                    'puzzles': item.get('puzzles', []),
                    'players_present': item.get('players_present', []),
                    'created_time': item.get('created_time', 'Unknown')
                }
                rooms[room_id] = room_data
                
                # Build connection graph
                for direction, connected_room in room_data['exits'].items():
                    connections.append({
                        'from': room_id,
                        'to': connected_room,
                        'direction': direction
                    })
            
            return {
                'rooms': rooms,
                'connections': connections,
                'total_rooms': len(rooms),
                'total_connections': len(connections)
            }
            
        except ClientError as e:
            logger.error(f"Error fetching dungeon structure: {e}")
            return {'rooms': {}, 'connections': [], 'total_rooms': 0, 'total_connections': 0}
    
    def get_game_statistics(self) -> Dict[str, Any]:
        """Get overall game statistics."""
        try:
            # Get game state
            response = self.game_state_table.scan()
            game_states = response.get('Items', [])
            
            # Count various metrics
            players = self.get_all_players()
            dungeon = self.get_dungeon_structure()
            actions = self.get_player_actions(100)
            
            # Calculate statistics
            active_players = len([p for p in players if p['last_action'] != 'Never'])
            total_monsters = sum(len(room.get('monsters', [])) for room in dungeon['rooms'].values())
            total_items = sum(len(room.get('items', [])) for room in dungeon['rooms'].values())
            
            # Recent activity (last hour)
            recent_actions = len([a for a in actions if self._is_recent(a['timestamp'])])
            
            return {
                'total_players': len(players),
                'active_players': active_players,
                'total_rooms': dungeon['total_rooms'],
                'total_connections': dungeon['total_connections'],
                'total_monsters': total_monsters,
                'total_items': total_items,
                'recent_actions': recent_actions,
                'game_states': len(game_states),
                'uptime': self._calculate_uptime()
            }
            
        except Exception as e:
            logger.error(f"Error calculating game statistics: {e}")
            return {}
    
    def _is_recent(self, timestamp_str: str, hours: int = 1) -> bool:
        """Check if a timestamp is within the last N hours."""
        try:
            if not timestamp_str or timestamp_str == 'Never':
                return False
            
            # Parse timestamp (assuming ISO format)
            action_time = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            
            return (now - action_time).total_seconds() < (hours * 3600)
        except:
            return False
    
    def _calculate_uptime(self) -> str:
        """Calculate system uptime (simplified)."""
        # This is a placeholder - in a real system you'd track actual start time
        return "Running"
    
    def validate_dungeon_integrity(self) -> Dict[str, Any]:
        """Validate dungeon structure for consistency issues."""
        dungeon = self.get_dungeon_structure()
        rooms = dungeon['rooms']
        issues = []
        
        # Check for orphaned rooms (no connections)
        for room_id, room_data in rooms.items():
            if not room_data['exits']:
                # Check if any other room connects to this one
                connected = any(
                    room_id in other_room['exits'].values() 
                    for other_room in rooms.values()
                )
                if not connected:
                    issues.append({
                        'type': 'orphaned_room',
                        'room_id': room_id,
                        'description': f"Room '{room_data['name']}' has no connections"
                    })
        
        # Check for broken connections
        for room_id, room_data in rooms.items():
            for direction, target_room in room_data['exits'].items():
                if target_room not in rooms:
                    # Check if this is a placeholder room (starts with "room_")
                    if target_room.startswith('room_') and len(target_room) > 10:
                        issues.append({
                            'type': 'placeholder_connection',
                            'room_id': room_id,
                            'description': f"Room '{room_data['name']}' connects {direction} to placeholder room '{target_room}' (awaiting DM generation)"
                        })
                    else:
                        issues.append({
                            'type': 'broken_connection',
                            'room_id': room_id,
                            'description': f"Room '{room_data['name']}' connects {direction} to non-existent room '{target_room}'"
                        })
        
        # Check for unidirectional connections
        for room_id, room_data in rooms.items():
            for direction, target_room in room_data['exits'].items():
                if target_room in rooms:
                    # Check if target room has return connection
                    reverse_direction = self._get_reverse_direction(direction)
                    target_exits = rooms[target_room]['exits']
                    
                    if reverse_direction not in target_exits or target_exits[reverse_direction] != room_id:
                        issues.append({
                            'type': 'unidirectional_connection',
                            'room_id': room_id,
                            'description': f"One-way connection from '{room_data['name']}' {direction} to '{rooms[target_room]['name']}'"
                        })
        
        return {
            'total_issues': len(issues),
            'issues': issues,
            'rooms_checked': len(rooms),
            'validation_time': datetime.now(timezone.utc).isoformat()
        }
    
    def _get_reverse_direction(self, direction: str) -> str:
        """Get the reverse of a direction."""
        reverse_map = {
            'north': 'south',
            'south': 'north',
            'east': 'west',
            'west': 'east',
            'up': 'down',
            'down': 'up',
            'northeast': 'southwest',
            'northwest': 'southeast',
            'southeast': 'northwest',
            'southwest': 'northeast'
        }
        return reverse_map.get(direction, direction)

# Initialize monitor
monitor = GameMonitor()

@app.route('/')
def dashboard():
    """Main dashboard page."""
    return render_template('dashboard.html')

@app.route('/api/players')
def api_players():
    """Get all players data."""
    players = monitor.get_all_players()
    return jsonify(players)

@app.route('/api/actions')
def api_actions():
    """Get recent player actions."""
    limit = int(request.args.get('limit', 50))
    actions = monitor.get_player_actions(limit)
    return jsonify(actions)

@app.route('/api/dungeon')
def api_dungeon():
    """Get dungeon structure."""
    dungeon = monitor.get_dungeon_structure()
    return jsonify(dungeon)

@app.route('/api/statistics')
def api_statistics():
    """Get game statistics."""
    stats = monitor.get_game_statistics()
    return jsonify(stats)

@app.route('/api/validation')
def api_validation():
    """Get dungeon validation results."""
    validation = monitor.validate_dungeon_integrity()
    return jsonify(validation)

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info('Client connected to monitoring dashboard')
    emit('status', {'message': 'Connected to MUD Game Monitor'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info('Client disconnected from monitoring dashboard')

def background_monitor():
    """Background thread to monitor changes and emit updates."""
    while True:
        try:
            # Check for new actions
            actions = monitor.get_player_actions(10)
            if actions and len(actions) > monitor.last_action_count:
                socketio.emit('new_actions', actions[:5])  # Send 5 most recent
                monitor.last_action_count = len(actions)
            
            # Check for dungeon changes
            dungeon = monitor.get_dungeon_structure()
            if dungeon['total_rooms'] != monitor.last_room_count:
                socketio.emit('dungeon_updated', {
                    'total_rooms': dungeon['total_rooms'],
                    'new_rooms': dungeon['total_rooms'] - monitor.last_room_count
                })
                monitor.last_room_count = dungeon['total_rooms']
            
            # Send periodic statistics update
            stats = monitor.get_game_statistics()
            socketio.emit('stats_update', stats)
            
        except Exception as e:
            logger.error(f"Error in background monitor: {e}")
        
        time.sleep(5)  # Check every 5 seconds

# Start background monitoring thread
monitor_thread = threading.Thread(target=background_monitor, daemon=True)
monitor_thread.start()

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)
