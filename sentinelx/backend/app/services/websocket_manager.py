"""
SentinelX WebSocket Manager
Handles real-time connections, message broadcasting, and client management
"""

import json
import asyncio
from typing import Dict, List, Set, Any, Optional
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
import logging

# Core imports
from app.core.logging import WebSocketLogger
from app.core.database import get_supabase_client

logger = WebSocketLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections and message broadcasting"""
    
    def __init__(self):
        # Active connections: {client_id: WebSocket}
        self.active_connections: Dict[str, WebSocket] = {}
        
        # User connections: {user_id: Set[client_id]}
        self.user_connections: Dict[int, Set[str]] = {}
        
        # Location-based connections: {location_key: Set[client_id]}
        self.location_connections: Dict[str, Set[str]] = {}
        
        # Room subscriptions: {room_name: Set[client_id]}
        self.room_subscriptions: Dict[str, Set[str]] = {}
        
        # Client metadata: {client_id: {user_id, location, subscriptions}}
        self.client_metadata: Dict[str, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept a new WebSocket connection"""
        try:
            await websocket.accept()
            self.active_connections[client_id] = websocket
            self.client_metadata[client_id] = {
                'connected_at': datetime.utcnow(),
                'user_id': None,
                'location': None,
                'subscriptions': set(),
                'last_heartbeat': datetime.utcnow()
            }
            
            logger.info(f"🔗 Client {client_id} connected. Total connections: {len(self.active_connections)}")
            
            # Send welcome message
            await self.send_personal_message(client_id, {
                'type': 'connection_established',
                'client_id': client_id,
                'timestamp': datetime.utcnow().isoformat(),
                'message': 'Connected to SentinelX real-time service'
            })
            
        except Exception as e:
            logger.error(f"❌ Error connecting client {client_id}: {e}")
            raise

    def disconnect(self, client_id: str):
        """Disconnect a WebSocket client"""
        try:
            # Remove from active connections
            if client_id in self.active_connections:
                del self.active_connections[client_id]
            
            # Get client metadata
            metadata = self.client_metadata.get(client_id, {})
            user_id = metadata.get('user_id')
            location_key = self._get_location_key(metadata.get('location'))
            
            # Remove from user connections
            if user_id and user_id in self.user_connections:
                self.user_connections[user_id].discard(client_id)
                if not self.user_connections[user_id]:
                    del self.user_connections[user_id]
            
            # Remove from location connections
            if location_key and location_key in self.location_connections:
                self.location_connections[location_key].discard(client_id)
                if not self.location_connections[location_key]:
                    del self.location_connections[location_key]
            
            # Remove from room subscriptions
            for room_name in metadata.get('subscriptions', set()):
                if room_name in self.room_subscriptions:
                    self.room_subscriptions[room_name].discard(client_id)
                    if not self.room_subscriptions[room_name]:
                        del self.room_subscriptions[room_name]
            
            # Remove client metadata
            if client_id in self.client_metadata:
                del self.client_metadata[client_id]
            
            logger.info(f"🔌 Client {client_id} disconnected. Total connections: {len(self.active_connections)}")
            
        except Exception as e:
            logger.error(f"❌ Error disconnecting client {client_id}: {e}")

    async def send_personal_message(self, client_id: str, message: Dict[str, Any]):
        """Send message to a specific client"""
        try:
            if client_id in self.active_connections:
                websocket = self.active_connections[client_id]
                await websocket.send_text(json.dumps(message))
                logger.debug(f"📤 Sent message to client {client_id}: {message.get('type', 'unknown')}")
            else:
                logger.warning(f"⚠️ Attempted to send message to disconnected client {client_id}")
                
        except Exception as e:
            logger.error(f"❌ Error sending message to client {client_id}: {e}")
            # Remove the problematic connection
            self.disconnect(client_id)

    async def send_to_user(self, user_id: int, message: Dict[str, Any]):
        """Send message to all connections of a specific user"""
        try:
            if user_id in self.user_connections:
                client_ids = self.user_connections[user_id].copy()
                tasks = []
                
                for client_id in client_ids:
                    tasks.append(self.send_personal_message(client_id, message))
                
                await asyncio.gather(*tasks, return_exceptions=True)
                logger.debug(f"📤 Sent message to user {user_id} ({len(client_ids)} connections)")
            else:
                logger.debug(f"👤 No active connections for user {user_id}")
                
        except Exception as e:
            logger.error(f"❌ Error sending message to user {user_id}: {e}")

    async def broadcast_to_location(self, lat: float, lng: float, radius: int, message: Dict[str, Any]):
        """Broadcast message to all clients in a geographic area"""
        try:
            affected_clients = []
            
            for client_id, metadata in self.client_metadata.items():
                client_location = metadata.get('location')
                if client_location and self._is_within_radius(
                    client_location, {'lat': lat, 'lng': lng}, radius
                ):
                    affected_clients.append(client_id)
            
            if affected_clients:
                tasks = []
                for client_id in affected_clients:
                    tasks.append(self.send_personal_message(client_id, message))
                
                await asyncio.gather(*tasks, return_exceptions=True)
                logger.info(f"📡 Broadcasted location message to {len(affected_clients)} clients")
            else:
                logger.debug(f"🌍 No clients in location ({lat}, {lng}) with radius {radius}m")
                
        except Exception as e:
            logger.error(f"❌ Error broadcasting to location ({lat}, {lng}): {e}")

    async def broadcast_to_room(self, room_name: str, message: Dict[str, Any], exclude_client: Optional[str] = None):
        """Broadcast message to all clients in a room"""
        try:
            if room_name in self.room_subscriptions:
                client_ids = self.room_subscriptions[room_name].copy()
                
                if exclude_client:
                    client_ids.discard(exclude_client)
                
                if client_ids:
                    tasks = []
                    for client_id in client_ids:
                        tasks.append(self.send_personal_message(client_id, message))
                    
                    await asyncio.gather(*tasks, return_exceptions=True)
                    logger.debug(f"📡 Broadcasted to room '{room_name}': {len(client_ids)} clients")
                else:
                    logger.debug(f"🏠 No clients in room '{room_name}'")
            else:
                logger.debug(f"🏠 Room '{room_name}' does not exist")
                
        except Exception as e:
            logger.error(f"❌ Error broadcasting to room '{room_name}': {e}")

    async def broadcast_to_all(self, message: Dict[str, Any], exclude_client: Optional[str] = None):
        """Broadcast message to all connected clients"""
        try:
            client_ids = list(self.active_connections.keys())
            
            if exclude_client:
                client_ids = [cid for cid in client_ids if cid != exclude_client]
            
            if client_ids:
                tasks = []
                for client_id in client_ids:
                    tasks.append(self.send_personal_message(client_id, message))
                
                await asyncio.gather(*tasks, return_exceptions=True)
                logger.info(f"📡 Broadcasted to all clients: {len(client_ids)} recipients")
            else:
                logger.debug("📡 No clients to broadcast to")
                
        except Exception as e:
            logger.error(f"❌ Error broadcasting to all clients: {e}")

    async def handle_message(self, client_id: str, message: str):
        """Handle incoming message from client"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            logger.debug(f"📥 Received message from {client_id}: {message_type}")
            
            if message_type == 'authenticate':
                await self._handle_authentication(client_id, data)
            elif message_type == 'update_location':
                await self._handle_location_update(client_id, data)
            elif message_type == 'subscribe_room':
                await self._handle_room_subscription(client_id, data)
            elif message_type == 'unsubscribe_room':
                await self._handle_room_unsubscription(client_id, data)
            elif message_type == 'heartbeat':
                await self._handle_heartbeat(client_id, data)
            elif message_type == 'emergency_signal':
                await self._handle_emergency_signal(client_id, data)
            elif message_type == 'chat_message':
                await self._handle_chat_message(client_id, data)
            else:
                logger.warning(f"⚠️ Unknown message type from {client_id}: {message_type}")
                await self.send_personal_message(client_id, {
                    'type': 'error',
                    'message': f'Unknown message type: {message_type}'
                })
                
        except json.JSONDecodeError:
            logger.error(f"❌ Invalid JSON from client {client_id}: {message}")
            await self.send_personal_message(client_id, {
                'type': 'error',
                'message': 'Invalid JSON format'
            })
        except Exception as e:
            logger.error(f"❌ Error handling message from {client_id}: {e}")

    async def _handle_authentication(self, client_id: str, data: Dict[str, Any]):
        """Handle client authentication"""
        try:
            user_id = data.get('user_id')
            token = data.get('token')
            
            # TODO: Validate token
            # For now, accept any authentication
            
            if user_id:
                # Update client metadata
                self.client_metadata[client_id]['user_id'] = user_id
                
                # Add to user connections
                if user_id not in self.user_connections:
                    self.user_connections[user_id] = set()
                self.user_connections[user_id].add(client_id)
                
                await self.send_personal_message(client_id, {
                    'type': 'authentication_success',
                    'user_id': user_id,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                logger.info(f"👤 Client {client_id} authenticated as user {user_id}")
            else:
                await self.send_personal_message(client_id, {
                    'type': 'authentication_failed',
                    'message': 'Invalid user_id'
                })
                
        except Exception as e:
            logger.error(f"❌ Error handling authentication for {client_id}: {e}")

    async def _handle_location_update(self, client_id: str, data: Dict[str, Any]):
        """Handle client location update"""
        try:
            location = data.get('location')  # {lat: float, lng: float}
            
            if location and 'lat' in location and 'lng' in location:
                # Update client metadata
                old_location = self.client_metadata[client_id].get('location')
                self.client_metadata[client_id]['location'] = location
                
                # Update location connections
                if old_location:
                    old_key = self._get_location_key(old_location)
                    if old_key in self.location_connections:
                        self.location_connections[old_key].discard(client_id)
                        if not self.location_connections[old_key]:
                            del self.location_connections[old_key]
                
                new_key = self._get_location_key(location)
                if new_key not in self.location_connections:
                    self.location_connections[new_key] = set()
                self.location_connections[new_key].add(client_id)
                
                await self.send_personal_message(client_id, {
                    'type': 'location_updated',
                    'location': location,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                logger.debug(f"📍 Updated location for client {client_id}: ({location['lat']}, {location['lng']})")
            else:
                await self.send_personal_message(client_id, {
                    'type': 'error',
                    'message': 'Invalid location format'
                })
                
        except Exception as e:
            logger.error(f"❌ Error handling location update for {client_id}: {e}")

    async def _handle_room_subscription(self, client_id: str, data: Dict[str, Any]):
        """Handle room subscription"""
        try:
            room_name = data.get('room_name')
            
            if room_name:
                # Add to room subscriptions
                if room_name not in self.room_subscriptions:
                    self.room_subscriptions[room_name] = set()
                self.room_subscriptions[room_name].add(client_id)
                
                # Update client metadata
                self.client_metadata[client_id]['subscriptions'].add(room_name)
                
                await self.send_personal_message(client_id, {
                    'type': 'room_subscribed',
                    'room_name': room_name,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                logger.debug(f"🏠 Client {client_id} subscribed to room '{room_name}'")
            else:
                await self.send_personal_message(client_id, {
                    'type': 'error',
                    'message': 'Room name required'
                })
                
        except Exception as e:
            logger.error(f"❌ Error handling room subscription for {client_id}: {e}")

    async def _handle_room_unsubscription(self, client_id: str, data: Dict[str, Any]):
        """Handle room unsubscription"""
        try:
            room_name = data.get('room_name')
            
            if room_name and room_name in self.room_subscriptions:
                self.room_subscriptions[room_name].discard(client_id)
                if not self.room_subscriptions[room_name]:
                    del self.room_subscriptions[room_name]
                
                # Update client metadata
                self.client_metadata[client_id]['subscriptions'].discard(room_name)
                
                await self.send_personal_message(client_id, {
                    'type': 'room_unsubscribed',
                    'room_name': room_name,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                logger.debug(f"🏠 Client {client_id} unsubscribed from room '{room_name}'")
                
        except Exception as e:
            logger.error(f"❌ Error handling room unsubscription for {client_id}: {e}")

    async def _handle_heartbeat(self, client_id: str, data: Dict[str, Any]):
        """Handle client heartbeat"""
        try:
            self.client_metadata[client_id]['last_heartbeat'] = datetime.utcnow()
            
            await self.send_personal_message(client_id, {
                'type': 'heartbeat_ack',
                'timestamp': datetime.utcnow().isoformat()
            })
            
        except Exception as e:
            logger.error(f"❌ Error handling heartbeat for {client_id}: {e}")

    async def _handle_emergency_signal(self, client_id: str, data: Dict[str, Any]):
        """Handle emergency signal from client"""
        try:
            user_id = self.client_metadata[client_id].get('user_id')
            location = self.client_metadata[client_id].get('location')
            emergency_type = data.get('emergency_type', 'general')
            message = data.get('message', 'Emergency assistance needed')
            
            # Broadcast emergency to nearby users
            if location:
                emergency_broadcast = {
                    'type': 'emergency_alert',
                    'user_id': user_id,
                    'location': location,
                    'emergency_type': emergency_type,
                    'message': message,
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                # Broadcast to users within 5km radius
                await self.broadcast_to_location(
                    location['lat'], 
                    location['lng'], 
                    5000,  # 5km radius
                    emergency_broadcast
                )
                
                # TODO: Alert emergency services
                # TODO: Store emergency record in database
                
                logger.warning(f"🚨 EMERGENCY SIGNAL from client {client_id} (user {user_id})")
            
        except Exception as e:
            logger.error(f"❌ Error handling emergency signal from {client_id}: {e}")

    async def _handle_chat_message(self, client_id: str, data: Dict[str, Any]):
        """Handle chat message"""
        try:
            room_name = data.get('room_name')
            message_content = data.get('message')
            user_id = self.client_metadata[client_id].get('user_id')
            
            if room_name and message_content and user_id:
                chat_message = {
                    'type': 'chat_message',
                    'room_name': room_name,
                    'user_id': user_id,
                    'message': message_content,
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                await self.broadcast_to_room(room_name, chat_message, exclude_client=client_id)
                
                logger.debug(f"💬 Chat message from user {user_id} in room '{room_name}'")
            
        except Exception as e:
            logger.error(f"❌ Error handling chat message from {client_id}: {e}")

    def _get_location_key(self, location: Dict[str, float]) -> str:
        """Generate location key for grouping nearby clients"""
        if not location or 'lat' not in location or 'lng' not in location:
            return ""
        
        # Round to ~1km grid
        lat_rounded = round(location['lat'] * 100) / 100
        lng_rounded = round(location['lng'] * 100) / 100
        return f"{lat_rounded},{lng_rounded}"

    def _is_within_radius(self, loc1: Dict[str, float], loc2: Dict[str, float], radius: int) -> bool:
        """Check if two locations are within specified radius (meters)"""
        try:
            import math
            
            # Haversine formula for distance calculation
            lat1, lng1 = math.radians(loc1['lat']), math.radians(loc1['lng'])
            lat2, lng2 = math.radians(loc2['lat']), math.radians(loc2['lng'])
            
            dlat = lat2 - lat1
            dlng = lng2 - lng1
            
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
            c = 2 * math.asin(math.sqrt(a))
            
            # Earth's radius in meters
            distance = 6371000 * c
            
            return distance <= radius
            
        except Exception:
            return False

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        return {
            'total_connections': len(self.active_connections),
            'authenticated_users': len(self.user_connections),
            'location_groups': len(self.location_connections),
            'active_rooms': len(self.room_subscriptions),
            'connections_by_room': {
                room: len(clients) for room, clients in self.room_subscriptions.items()
            }
        }

# Global WebSocket manager instance
websocket_manager = ConnectionManager()

class WebSocketManager:
    """Wrapper class for the global connection manager"""
    
    def __init__(self):
        self.manager = websocket_manager
    
    async def connect(self, websocket: WebSocket, client_id: str):
        return await self.manager.connect(websocket, client_id)
    
    def disconnect(self, client_id: str):
        return self.manager.disconnect(client_id)
    
    async def handle_message(self, client_id: str, message: str):
        return await self.manager.handle_message(client_id, message)
    
    async def send_alert_to_location(self, lat: float, lng: float, radius: int, alert: Dict[str, Any]):
        """Send alert to users in a specific location"""
        message = {
            'type': 'disaster_alert',
            'alert': alert,
            'location': {'lat': lat, 'lng': lng, 'radius': radius},
            'timestamp': datetime.utcnow().isoformat()
        }
        await self.manager.broadcast_to_location(lat, lng, radius, message)
    
    async def send_news_update(self, news_item: Dict[str, Any]):
        """Broadcast news update to all clients"""
        message = {
            'type': 'news_update',
            'news': news_item,
            'timestamp': datetime.utcnow().isoformat()
        }
        await self.manager.broadcast_to_all(message)
    
    async def send_weather_update(self, location: Dict[str, float], weather_data: Dict[str, Any]):
        """Send weather update to clients in area"""
        message = {
            'type': 'weather_update',
            'location': location,
            'weather': weather_data,
            'timestamp': datetime.utcnow().isoformat()
        }
        await self.manager.broadcast_to_location(
            location['lat'], 
            location['lng'], 
            50000,  # 50km radius
            message
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get WebSocket manager statistics"""
        return self.manager.get_connection_stats()