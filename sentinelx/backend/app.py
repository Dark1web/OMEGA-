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
    def __modify_schema__(cls, field_schema):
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
        allow_population_by_field_name = True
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
        allow_population_by_field_name = True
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
        allow_population_by_field_name = True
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
        allow_population_by_field_name = True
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
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

# Database setup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.mongodb_client = AsyncIOMotorClient(MONGODB_URL)
    app.mongodb = app.mongodb_client[DATABASE_NAME]
    
    # Create indexes
    await create_indexes(app.mongodb)
    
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

# Background tasks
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

# API Routes

# Authentication endpoints
@app.post("/auth/register")
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await app.mongodb.users.find_one({
        "$or": [{"username": user_data.username}, {"email": user_data.email}]
    })
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Hash password
    hashed_password = bcrypt.hashpw(user_data.password.encode('utf-8'), bcrypt.gensalt())
    
    # Create user
    user_dict = user_data.dict()
    user_dict["password"] = hashed_password.decode('utf-8')
    user_dict["created_at"] = datetime.utcnow()
    user_dict["is_verified"] = False
    user_dict["contributions"] = 0
    user_dict["points"] = 0
    
    result = await app.mongodb.users.insert_one(user_dict)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_data.username})
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/login")
async def login(username: str, password: str):
    user = await app.mongodb.users.find_one({"username": username})
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user["password"].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": username})
    return {"access_token": access_token, "token_type": "bearer"}

# Emergency Resource endpoints
@app.get("/resources", response_model=List[EmergencyResource])
async def get_resources(resource_type: Optional[ResourceType] = None, status: Optional[ResourceStatus] = None):
    query = {}
    if resource_type:
        query["type"] = resource_type
    if status:
        query["status"] = status
    
    resources = await app.mongodb.emergency_resources.find(query).to_list(1000)
    return [EmergencyResource(**resource) for resource in resources]

@app.post("/resources", response_model=EmergencyResource)
async def create_resource(resource: EmergencyResource, current_user: User = Depends(get_current_user)):
    if current_user.role not in ["admin", "volunteer"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    resource_dict = resource.dict(exclude={"id"})
    resource_dict["updated_by"] = current_user.username
    result = await app.mongodb.emergency_resources.insert_one(resource_dict)
    
    # Broadcast update
    await manager.broadcast({
        "type": "resource_created",
        "data": resource_dict
    })
    
    return EmergencyResource(**resource_dict)

@app.put("/resources/{resource_id}")
async def update_resource(resource_id: str, update: ResourceUpdate, current_user: User = Depends(get_current_user)):
    if current_user.role not in ["admin", "volunteer"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    update_dict = {k: v for k, v in update.dict().items() if v is not None}
    update_dict["last_updated"] = datetime.utcnow()
    update_dict["updated_by"] = current_user.username
    
    result = await app.mongodb.emergency_resources.update_one(
        {"_id": ObjectId(resource_id)},
        {"$set": update_dict}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    # Broadcast update
    await manager.broadcast({
        "type": "resource_updated",
        "data": {"id": resource_id, "update": update_dict}
    })
    
    return {"message": "Resource updated successfully"}

# Seismic data endpoints
@app.get("/seismic/readings", response_model=List[SeismicReading])
async def get_seismic_readings(limit: int = 100, verified_only: bool = False):
    query = {}
    if verified_only:
        query["verified"] = True
    
    readings = await app.mongodb.seismic_readings.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [SeismicReading(**reading) for reading in readings]

@app.post("/seismic/readings", response_model=SeismicReading)
async def submit_seismic_reading(reading: SeismicReading, current_user: Optional[User] = Depends(get_current_user)):
    reading_dict = reading.dict(exclude={"id"})
    if current_user:
        reading_dict["user_id"] = current_user.username
        
        # Update user contributions
        await app.mongodb.users.update_one(
            {"username": current_user.username},
            {"$inc": {"contributions": 1, "points": 25}}
        )
    
    result = await app.mongodb.seismic_readings.insert_one(reading_dict)
    
    # Broadcast new reading
    await manager.broadcast({
        "type": "seismic_reading",
        "data": reading_dict
    })
    
    return SeismicReading(**reading_dict)

@app.get("/seismic/leaderboard")
async def get_seismic_leaderboard(limit: int = 10):
    users = await app.mongodb.users.find({
        "contributions": {"$gt": 0}
    }).sort("points", -1).limit(limit).to_list(limit)
    
    return [
        {
            "name": user["username"],
            "contributions": user["contributions"],
            "points": user["points"]
        }
        for user in users
    ]

# Aid distribution endpoints
@app.get("/aid/distributions", response_model=List[AidDistribution])
async def get_aid_distributions(limit: int = 100, aid_type: Optional[str] = None):
    query = {"archived": {"$ne": True}}
    if aid_type:
        query["type"] = aid_type
    
    distributions = await app.mongodb.aid_distributions.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [AidDistribution(**dist) for dist in distributions]

@app.post("/aid/distributions", response_model=AidDistribution)
async def create_aid_distribution(distribution: AidDistribution, current_user: User = Depends(get_current_user)):
    if current_user.role not in ["admin", "ngo"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    dist_dict = distribution.dict(exclude={"id"})
    result = await app.mongodb.aid_distributions.insert_one(dist_dict)
    
    # Broadcast update
    await manager.broadcast({
        "type": "aid_distributed",
        "data": dist_dict
    })
    
    return AidDistribution(**dist_dict)

@app.get("/aid/analytics")
async def get_aid_analytics():
    # Aggregate aid data
    pipeline = [
        {"$match": {"archived": {"$ne": True}}},
        {"$group": {
            "_id": "$type",
            "total_amount": {"$sum": "$amount"},
            "count": {"$sum": 1}
        }}
    ]
    
    aid_by_type = await app.mongodb.aid_distributions.aggregate(pipeline).to_list(100)
    
    # Get donor stats
    donor_pipeline = [
        {"$match": {"archived": {"$ne": True}}},
        {"$group": {
            "_id": "$donor",
            "total_contribution": {"$sum": "$amount"},
            "distribution_count": {"$sum": 1}
        }},
        {"$sort": {"total_contribution": -1}}
    ]
    
    donor_stats = await app.mongodb.aid_distributions.aggregate(donor_pipeline).to_list(100)
    
    # Get recent distributions count
    recent_count = await app.mongodb.aid_distributions.count_documents({
        "timestamp": {"$gte": datetime.utcnow() - timedelta(days=7)},
        "archived": {"$ne": True}
    })
    
    return {
        "aid_by_type": aid_by_type,
        "top_donors": donor_stats[:10],
        "recent_distributions": recent_count
    }

# Issue reporting endpoints
@app.post("/issues/report", response_model=IssueReport)
async def report_issue(issue: IssueReport, current_user: User = Depends(get_current_user)):
    issue_dict = issue.dict(exclude={"id"})
    issue_dict["reported_by"] = current_user.username
    
    result = await app.mongodb.issue_reports.insert_one(issue_dict)
    
    # Broadcast issue
    await manager.broadcast({
        "type": "issue_reported",
        "data": issue_dict
    })
    
    return IssueReport(**issue_dict)

@app.get("/issues", response_model=List[IssueReport])
async def get_issues(status: Optional[str] = None, limit: int = 100):
    query = {}
    if status:
        query["status"] = status
    
    issues = await app.mongodb.issue_reports.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [IssueReport(**issue) for issue in issues]

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo received data (can be enhanced for specific message handling)
            await manager.send_personal_message(f"Message received: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "database": "connected"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 