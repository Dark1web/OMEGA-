"""
SentinelX Disaster Monitoring Platform Backend
FastAPI server with MongoDB, WebSocket support, and real-time data processing
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import asyncio
import json
import jwt
import bcrypt
import os
from contextlib import asynccontextmanager
import logging
from enum import Enum
import numpy as np
from sklearn.cluster import DBSCAN
import googlemaps
import requests

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = "sentinelx"
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic Models
class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")

class ResourceStatus(str, Enum):
    available = "available"
    limited = "limited"
    unavailable = "unavailable"
    busy = "busy"

class ResourceType(str, Enum):
    shelter = "shelter"
    ambulance = "ambulance"
    distribution = "distribution"
    food = "food"
    water = "water"
    medical = "medical"

# User Models
class UserBase(BaseModel):
    username: str
    email: str
    role: str = "user"  # user, volunteer, admin, ngo

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_verified: bool = False
    contributions: int = 0
    points: int = 0

    class Config:
        validate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

# Emergency Resource Models
class EmergencyResource(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    name: str
    type: ResourceType
    lat: float
    lng: float
    status: ResourceStatus
    capacity: Optional[int] = None
    occupancy: Optional[int] = None
    address: Optional[str] = None
    contact: Optional[str] = None
    supplies: Optional[List[str]] = []
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    updated_by: Optional[str] = None

    class Config:
        validate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class ResourceUpdate(BaseModel):
    status: Optional[ResourceStatus] = None
    occupancy: Optional[int] = None
    supplies: Optional[List[str]] = None

# Seismic Data Models
class SeismicReading(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: Optional[str] = None
    lat: float
    lng: float
    magnitude: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    device_info: Optional[Dict[str, Any]] = {}
    verified: bool = False
    clustered: bool = False
    cluster_id: Optional[str] = None

    class Config:
        validate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

# Aid Distribution Models
class AidDistribution(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    type: str  # food, water, medical, financial
    amount: float
    unit: str
    region: str
    recipients: Dict[str, Any]  # demographic breakdown
    donor: str
    distributor: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    verified: bool = False
    duplicate_checked: bool = False

    class Config:
        validate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class IssueReport(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    type: str  # missing_aid, duplicate, status_update
    description: str
    location: Optional[Dict[str, float]] = None
    reported_by: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    status: str = "pending"  # pending, investigating, resolved

    class Config:
        validate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

# Import routes and services
# from .routes import auth_router, resources_router, seismic_router, aid_router, issues_router
# from .services import background_tasks, seed_initial_data, get_system_stats

# Background tasks function
async def background_tasks(app):
    """Background tasks for data processing and cleanup"""
    while True:
        try:
            # Process seismic data clustering
            await process_seismic_clustering(app.mongodb)
            
            # Check for aid distribution duplicates
            await check_aid_duplicates(app.mongodb)
            
            # Update resource statuses based on time
            await update_resource_statuses(app.mongodb)
            
            # Clean old data
            await cleanup_old_data(app.mongodb)
            
            await asyncio.sleep(300)  # Run every 5 minutes
        except Exception as e:
            logger.error(f"Background task error: {e}")
            await asyncio.sleep(60)

async def process_seismic_clustering(db):
    """Process seismic readings using DBSCAN clustering"""
    try:
        # Get recent unprocessed readings
        recent_readings = await db.seismic_readings.find({
            "clustered": False,
            "timestamp": {"$gte": datetime.utcnow() - timedelta(hours=1)}
        }).to_list(1000)
        
        if len(recent_readings) < 3:
            return
        
        # Prepare data for clustering
        coordinates = np.array([[r["lat"], r["lng"]] for r in recent_readings])
        
        # DBSCAN clustering (eps in degrees, roughly 1km = 0.009 degrees)
        clustering = DBSCAN(eps=0.009, min_samples=3).fit(coordinates)
        
        # Update readings with cluster information
        for i, reading in enumerate(recent_readings):
            cluster_id = int(clustering.labels_[i]) if clustering.labels_[i] != -1 else None
            await db.seismic_readings.update_one(
                {"_id": reading["_id"]},
                {
                    "$set": {
                        "clustered": True,
                        "cluster_id": f"cluster_{cluster_id}" if cluster_id is not None else None,
                        "verified": cluster_id is not None  # Auto-verify clustered events
                    }
                }
            )
        
        # Broadcast significant clusters
        significant_clusters = {}
        for i, label in enumerate(clustering.labels_):
            if label != -1:
                if label not in significant_clusters:
                    significant_clusters[label] = []
                significant_clusters[label].append(recent_readings[i])
        
        for cluster_readings in significant_clusters.values():
            if len(cluster_readings) >= 3:
                avg_lat = sum(r["lat"] for r in cluster_readings) / len(cluster_readings)
                avg_lng = sum(r["lng"] for r in cluster_readings) / len(cluster_readings)
                avg_magnitude = sum(r["magnitude"] for r in cluster_readings) / len(cluster_readings)
                
                await manager.broadcast({
                    "type": "seismic_cluster",
                    "data": {
                        "lat": avg_lat,
                        "lng": avg_lng,
                        "magnitude": avg_magnitude,
                        "count": len(cluster_readings),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                })
        
    except Exception as e:
        logger.error(f"Seismic clustering error: {e}")

async def check_aid_duplicates(db):
    """Check for potential duplicate aid distributions using AI/heuristics"""
    try:
        # Get recent unchecked distributions
        recent_aids = await db.aid_distributions.find({
            "duplicate_checked": False,
            "timestamp": {"$gte": datetime.utcnow() - timedelta(days=1)}
        }).to_list(1000)
        
        duplicates_found = []
        
        for i, aid1 in enumerate(recent_aids):
            for aid2 in recent_aids[i+1:]:
                # Check for potential duplicates based on multiple criteria
                same_region = aid1["region"] == aid2["region"]
                same_type = aid1["type"] == aid2["type"]
                similar_amount = abs(aid1["amount"] - aid2["amount"]) / max(aid1["amount"], aid2["amount"]) < 0.1
                time_diff = abs((aid1["timestamp"] - aid2["timestamp"]).total_seconds()) < 3600
                
                if same_region and same_type and similar_amount and time_diff:
                    duplicates_found.append((aid1["_id"], aid2["_id"]))
        
        # Mark as checked and flag duplicates
        for aid in recent_aids:
            await db.aid_distributions.update_one(
                {"_id": aid["_id"]},
                {"$set": {"duplicate_checked": True}}
            )
        
        # Create issue reports for potential duplicates
        for aid1_id, aid2_id in duplicates_found:
            await db.issue_reports.insert_one({
                "type": "duplicate",
                "description": f"Potential duplicate aid distributions detected: {aid1_id}, {aid2_id}",
                "reported_by": "system",
                "timestamp": datetime.utcnow(),
                "status": "pending"
            })
        
    except Exception as e:
        logger.error(f"Duplicate checking error: {e}")

async def update_resource_statuses(db):
    """Update resource statuses based on time and occupancy"""
    try:
        # Update ambulance statuses (simulate ETAs completion)
        await db.emergency_resources.update_many(
            {
                "type": "ambulance",
                "status": "busy",
                "last_updated": {"$lt": datetime.utcnow() - timedelta(minutes=30)}
            },
            {"$set": {"status": "available", "last_updated": datetime.utcnow()}}
        )
        
        # Update shelter statuses based on occupancy
        shelters = await db.emergency_resources.find({"type": "shelter"}).to_list(1000)
        for shelter in shelters:
            if shelter.get("capacity") and shelter.get("occupancy"):
                occupancy_rate = shelter["occupancy"] / shelter["capacity"]
                new_status = "unavailable" if occupancy_rate >= 0.95 else "limited" if occupancy_rate >= 0.8 else "available"
                
                if shelter["status"] != new_status:
                    await db.emergency_resources.update_one(
                        {"_id": shelter["_id"]},
                        {"$set": {"status": new_status, "last_updated": datetime.utcnow()}}
                    )
        
    except Exception as e:
        logger.error(f"Resource status update error: {e}")

async def cleanup_old_data(db):
    """Clean up old data to maintain performance"""
    try:
        # Remove old seismic readings (keep 30 days)
        await db.seismic_readings.delete_many({
            "timestamp": {"$lt": datetime.utcnow() - timedelta(days=30)}
        })
        
        # Archive old aid distributions (keep 90 days active)
        await db.aid_distributions.update_many(
            {"timestamp": {"$lt": datetime.utcnow() - timedelta(days=90)}},
            {"$set": {"archived": True}}
        )
        
    except Exception as e:
        logger.error(f"Cleanup error: {e}")

async def seed_initial_data(db):
    """Seed initial data for development/testing"""
    try:
        # Check if data already exists
        existing_resources = await db.emergency_resources.count_documents({})
        if existing_resources > 0:
            return
        
        # Seed emergency resources
        initial_resources = [
            {
                "name": "Delhi Emergency Shelter",
                "type": "shelter",
                "lat": 28.6139,
                "lng": 77.2090,
                "status": "available",
                "capacity": 100,
                "occupancy": 45,
                "address": "Connaught Place, New Delhi",
                "contact": "+91-11-23456789",
                "supplies": ["blankets", "food", "water", "medical"],
                "last_updated": datetime.utcnow(),
                "updated_by": "system"
            },
            {
                "name": "Mumbai Ambulance Service",
                "type": "ambulance",
                "lat": 19.0760,
                "lng": 72.8777,
                "status": "available",
                "capacity": 10,
                "occupancy": 3,
                "address": "Andheri, Mumbai",
                "contact": "+91-22-98765432",
                "supplies": ["first_aid", "oxygen", "defibrillator"],
                "last_updated": datetime.utcnow(),
                "updated_by": "system"
            },
            {
                "name": "Bangalore Food Distribution",
                "type": "distribution",
                "lat": 12.9716,
                "lng": 77.5946,
                "status": "available",
                "capacity": 500,
                "occupancy": 200,
                "address": "Koramangala, Bangalore",
                "contact": "+91-80-12345678",
                "supplies": ["rice", "dal", "vegetables", "cooking_equipment"],
                "last_updated": datetime.utcnow(),
                "updated_by": "system"
            }
        ]
        
        await db.emergency_resources.insert_many(initial_resources)
        logger.info("Initial data seeded successfully")
        
    except Exception as e:
        logger.error(f"Data seeding error: {e}")

async def get_system_stats(db):
    """Get system statistics for dashboard"""
    try:
        stats = {
            "total_resources": await db.emergency_resources.count_documents({}),
            "available_resources": await db.emergency_resources.count_documents({"status": "available"}),
            "total_seismic_readings": await db.seismic_readings.count_documents({}),
            "verified_readings": await db.seismic_readings.count_documents({"verified": True}),
            "total_aid_distributions": await db.aid_distributions.count_documents({"archived": {"$ne": True}}),
            "active_issues": await db.issue_reports.count_documents({"status": "pending"}),
            "total_users": await db.users.count_documents({}),
            "active_users": await db.users.count_documents({"is_verified": True})
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Stats collection error: {e}")
        return {}

# Database setup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.mongodb_client = AsyncIOMotorClient(MONGODB_URL)
    app.mongodb = app.mongodb_client[DATABASE_NAME]
    
    # Create indexes
    await create_indexes(app.mongodb)
    
    # Seed initial data
    await seed_initial_data(app.mongodb)
    
    # Start background tasks
    app.background_tasks = asyncio.create_task(background_tasks(app))
    
    yield
    
    # Shutdown
    app.background_tasks.cancel()
    app.mongodb_client.close()

# FastAPI app
app = FastAPI(
    title="SentinelX Disaster Monitoring API",
    description="Backend API for disaster monitoring and emergency response",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except:
                pass

manager = ConnectionManager()

# Database indexes
async def create_indexes(db):
    """Create database indexes for performance"""
    await db.emergency_resources.create_index([("type", 1), ("status", 1)])
    await db.emergency_resources.create_index([("lat", "2dsphere"), ("lng", "2dsphere")])
    await db.seismic_readings.create_index([("timestamp", -1)])
    await db.seismic_readings.create_index([("lat", "2dsphere"), ("lng", "2dsphere")])
    await db.aid_distributions.create_index([("timestamp", -1)])
    await db.users.create_index([("username", 1)], unique=True)
    await db.users.create_index([("email", 1)], unique=True)

# Authentication utilities
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        user = await app.mongodb.users.find_one({"username": username})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return User(**user)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "database": "connected"
    }

# Additional endpoints
@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    return await get_system_stats(app.mongodb)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "SentinelX Disaster Monitoring API",
        "version": "1.0.0",
        "description": "Backend API for disaster monitoring and emergency response",
        "docs": "/docs",
        "health": "/health",
        "stats": "/stats"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)