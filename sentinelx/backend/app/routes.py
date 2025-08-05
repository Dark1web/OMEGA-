"""
API Routes for SentinelX Disaster Monitoring Platform
"""

from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional
from datetime import datetime, timedelta
from bson import ObjectId
import json

from .main import (
    app, manager, create_access_token, get_current_user,
    User, UserCreate, EmergencyResource, ResourceUpdate,
    SeismicReading, AidDistribution, IssueReport,
    ResourceType, ResourceStatus
)

# Create routers
auth_router = APIRouter()
resources_router = APIRouter()
seismic_router = APIRouter()
aid_router = APIRouter()
issues_router = APIRouter()

# Authentication Routes
@auth_router.post("/register")
async def register(user_data: UserCreate):
    """Register a new user"""
    # Check if user exists
    existing_user = await app.mongodb.users.find_one({
        "$or": [{"username": user_data.username}, {"email": user_data.email}]
    })
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    # Hash password
    import bcrypt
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

@auth_router.post("/login")
async def login(username: str, password: str):
    """Login user"""
    import bcrypt
    
    user = await app.mongodb.users.find_one({"username": username})
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user["password"].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": username})
    return {"access_token": access_token, "token_type": "bearer"}

# Emergency Resource Routes
@resources_router.get("/", response_model=List[EmergencyResource])
async def get_resources(
    resource_type: Optional[ResourceType] = None, 
    status: Optional[ResourceStatus] = None
):
    """Get emergency resources with optional filtering"""
    query = {}
    if resource_type:
        query["type"] = resource_type
    if status:
        query["status"] = status
    
    resources = await app.mongodb.emergency_resources.find(query).to_list(1000)
    return [EmergencyResource(**resource) for resource in resources]

@resources_router.post("/", response_model=EmergencyResource)
async def create_resource(
    resource: EmergencyResource, 
    current_user: User = Depends(get_current_user)
):
    """Create a new emergency resource"""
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

@resources_router.put("/{resource_id}")
async def update_resource(
    resource_id: str, 
    update: ResourceUpdate, 
    current_user: User = Depends(get_current_user)
):
    """Update an emergency resource"""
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

# Seismic Data Routes
@seismic_router.get("/readings", response_model=List[SeismicReading])
async def get_seismic_readings(limit: int = 100, verified_only: bool = False):
    """Get seismic readings with optional filtering"""
    query = {}
    if verified_only:
        query["verified"] = True
    
    readings = await app.mongodb.seismic_readings.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [SeismicReading(**reading) for reading in readings]

@seismic_router.post("/readings", response_model=SeismicReading)
async def submit_seismic_reading(
    reading: SeismicReading, 
    current_user: Optional[User] = Depends(get_current_user)
):
    """Submit a new seismic reading"""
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

@seismic_router.get("/leaderboard")
async def get_seismic_leaderboard(limit: int = 10):
    """Get seismic detection leaderboard"""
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

# Aid Distribution Routes
@aid_router.get("/distributions", response_model=List[AidDistribution])
async def get_aid_distributions(limit: int = 100, aid_type: Optional[str] = None):
    """Get aid distributions with optional filtering"""
    query = {"archived": {"$ne": True}}
    if aid_type:
        query["type"] = aid_type
    
    distributions = await app.mongodb.aid_distributions.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [AidDistribution(**dist) for dist in distributions]

@aid_router.post("/distributions", response_model=AidDistribution)
async def create_aid_distribution(
    distribution: AidDistribution, 
    current_user: User = Depends(get_current_user)
):
    """Create a new aid distribution record"""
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

@aid_router.get("/analytics")
async def get_aid_analytics():
    """Get aid distribution analytics"""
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

# Issue Reporting Routes
@issues_router.post("/report", response_model=IssueReport)
async def report_issue(
    issue: IssueReport, 
    current_user: User = Depends(get_current_user)
):
    """Report an issue"""
    issue_dict = issue.dict(exclude={"id"})
    issue_dict["reported_by"] = current_user.username
    
    result = await app.mongodb.issue_reports.insert_one(issue_dict)
    
    # Broadcast issue
    await manager.broadcast({
        "type": "issue_reported",
        "data": issue_dict
    })
    
    return IssueReport(**issue_dict)

@issues_router.get("/", response_model=List[IssueReport])
async def get_issues(status: Optional[str] = None, limit: int = 100):
    """Get issue reports with optional filtering"""
    query = {}
    if status:
        query["status"] = status
    
    issues = await app.mongodb.issue_reports.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    return [IssueReport(**issue) for issue in issues]

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo received data (can be enhanced for specific message handling)
            await manager.send_personal_message(f"Message received: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Include routers in main app
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(resources_router, prefix="/resources", tags=["Emergency Resources"])
app.include_router(seismic_router, prefix="/seismic", tags=["Seismic Data"])
app.include_router(aid_router, prefix="/aid", tags=["Aid Distribution"])
app.include_router(issues_router, prefix="/issues", tags=["Issue Reporting"]) 