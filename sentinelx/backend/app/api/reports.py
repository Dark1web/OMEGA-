"""
SentinelX Community Reports API
Handles community disaster reports, verification, and management
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import json

# Core imports
from app.core.config import settings
from app.core.security import get_current_user
from app.core.database import get_mysql_session, get_supabase_client, get_firestore_db
from app.core.exceptions import ValidationError, RecordNotFoundError, PermissionDeniedError
from app.core.logging import APILogger

# Models
from app.models.user import User
from app.services.location_service import LocationService
from app.services.notification_service import NotificationService

router = APIRouter()
logger = APILogger(__name__)

# Pydantic models
class ReportLocation(BaseModel):
    lat: float
    lng: float
    address: Optional[str] = None
    accuracy: Optional[float] = None
    
    @validator('lat')
    def validate_latitude(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return v
    
    @validator('lng')
    def validate_longitude(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return v

class ReportSubmission(BaseModel):
    type: str
    location: ReportLocation
    description: str
    severity: str = "medium"
    emergency_flag: bool = False
    affected_radius: int = 500
    image_urls: Optional[List[str]] = []
    voice_recording_url: Optional[str] = None
    
    @validator('type')
    def validate_disaster_type(cls, v):
        allowed_types = ['flood', 'heatwave', 'earthquake', 'wildfire', 'cyclone', 'drought', 'landslide', 'other']
        if v not in allowed_types:
            raise ValueError(f'Type must be one of: {", ".join(allowed_types)}')
        return v
    
    @validator('severity')
    def validate_severity(cls, v):
        allowed_severities = ['low', 'medium', 'high', 'critical']
        if v not in allowed_severities:
            raise ValueError(f'Severity must be one of: {", ".join(allowed_severities)}')
        return v
    
    @validator('affected_radius')
    def validate_radius(cls, v):
        if not 50 <= v <= 10000:
            raise ValueError('Affected radius must be between 50 and 10000 meters')
        return v

class ReportResponse(BaseModel):
    id: str
    user_id: str
    type: str
    location: ReportLocation
    description: str
    severity: str
    emergency_flag: bool
    affected_radius: int
    image_urls: List[str]
    voice_recording_url: Optional[str]
    verified: bool
    confidence: float
    upvotes: int
    downvotes: int
    created_at: datetime
    verified_at: Optional[datetime]

class ReportVerification(BaseModel):
    status: str  # 'verified', 'disputed', 'fake'
    confidence: float
    notes: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['verified', 'disputed', 'fake']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {", ".join(allowed_statuses)}')
        return v
    
    @validator('confidence')
    def validate_confidence(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Confidence must be between 0 and 1')
        return v

class ReportVote(BaseModel):
    vote_type: str  # 'upvote' or 'downvote'
    
    @validator('vote_type')
    def validate_vote_type(cls, v):
        if v not in ['upvote', 'downvote']:
            raise ValueError('Vote type must be "upvote" or "downvote"')
        return v

# Endpoints
@router.post("/", response_model=ReportResponse)
async def submit_report(
    report: ReportSubmission,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client),
    firestore = Depends(get_firestore_db)
):
    """Submit a new community disaster report"""
    try:
        # Generate report ID
        report_id = str(uuid.uuid4())
        
        # Prepare report data for Supabase
        report_data = {
            "id": report_id,
            "user_id": current_user.id,
            "type": report.type,
            "location": f"POINT({report.location.lng} {report.location.lat})",
            "location_accuracy": report.location.accuracy,
            "description": report.description,
            "image_urls": report.image_urls,
            "voice_recording_url": report.voice_recording_url,
            "verified": False,
            "confidence": 0.5,  # Initial confidence
            "upvotes": 0,
            "downvotes": 0,
            "emergency_flag": report.emergency_flag,
            "affected_radius": report.affected_radius,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Insert into Supabase
        result = supabase.table('reports').insert(report_data).execute()
        
        if not result.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create report"
            )
        
        # Also store in Firestore for real-time sync
        firestore_data = {
            "id": report_id,
            "userId": str(current_user.id),
            "type": report.type,
            "location": {
                "lat": report.location.lat,
                "lng": report.location.lng,
                "address": report.location.address,
                "accuracy": report.location.accuracy
            },
            "description": report.description,
            "severity": report.severity,
            "emergencyFlag": report.emergency_flag,
            "affectedRadius": report.affected_radius,
            "media": {
                "images": [{"url": url} for url in report.image_urls],
                "audioRecording": {"url": report.voice_recording_url} if report.voice_recording_url else None
            },
            "verification": {
                "status": "pending",
                "confidence": 0.5,
                "mlScore": 0.0,
                "communityVotes": {
                    "upvotes": 0,
                    "downvotes": 0,
                    "voters": []
                }
            },
            "timestamp": datetime.utcnow(),
            "lastUpdated": datetime.utcnow()
        }
        
        firestore.collection('reports').document(report_id).set(firestore_data)
        
        # Background tasks
        background_tasks.add_task(process_new_report, report_id, current_user.id, report.emergency_flag)
        
        logger.info(f"Report {report_id} submitted by user {current_user.id}")
        
        return ReportResponse(
            id=report_id,
            user_id=str(current_user.id),
            type=report.type,
            location=report.location,
            description=report.description,
            severity=report.severity,
            emergency_flag=report.emergency_flag,
            affected_radius=report.affected_radius,
            image_urls=report.image_urls,
            voice_recording_url=report.voice_recording_url,
            verified=False,
            confidence=0.5,
            upvotes=0,
            downvotes=0,
            created_at=datetime.utcnow(),
            verified_at=None
        )
        
    except Exception as e:
        logger.error(f"Error submitting report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit report"
        )

@router.get("/nearby", response_model=List[ReportResponse])
async def get_nearby_reports(
    lat: float,
    lng: float,
    radius: int = 5000,
    limit: int = 50,
    verified_only: bool = False,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get reports near a specific location"""
    try:
        # Build query
        query = supabase.table('reports').select('*')
        
        if verified_only:
            query = query.eq('verified', True)
        
        # Use PostGIS function for radius search
        query = query.rpc('reports_within_radius', {
            'center_lat': lat,
            'center_lng': lng,
            'radius_meters': radius
        })
        
        result = query.limit(limit).execute()
        
        reports = []
        for row in result.data:
            # Parse location from PostGIS point
            location_parts = row['location'].replace('POINT(', '').replace(')', '').split()
            
            reports.append(ReportResponse(
                id=row['id'],
                user_id=str(row['user_id']),
                type=row['type'],
                location=ReportLocation(
                    lat=float(location_parts[1]),
                    lng=float(location_parts[0]),
                    accuracy=row['location_accuracy']
                ),
                description=row['description'],
                severity=row.get('severity', 'medium'),
                emergency_flag=row['emergency_flag'],
                affected_radius=row['affected_radius'],
                image_urls=row['image_urls'] or [],
                voice_recording_url=row['voice_recording_url'],
                verified=row['verified'],
                confidence=float(row['confidence']),
                upvotes=row['upvotes'],
                downvotes=row['downvotes'],
                created_at=datetime.fromisoformat(row['created_at']),
                verified_at=datetime.fromisoformat(row['verified_at']) if row['verified_at'] else None
            ))
        
        return reports
        
    except Exception as e:
        logger.error(f"Error fetching nearby reports: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch reports"
        )

@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client)
):
    """Get a specific report by ID"""
    try:
        result = supabase.table('reports').select('*').eq('id', report_id).execute()
        
        if not result.data:
            raise RecordNotFoundError("Report not found")
        
        row = result.data[0]
        location_parts = row['location'].replace('POINT(', '').replace(')', '').split()
        
        return ReportResponse(
            id=row['id'],
            user_id=str(row['user_id']),
            type=row['type'],
            location=ReportLocation(
                lat=float(location_parts[1]),
                lng=float(location_parts[0]),
                accuracy=row['location_accuracy']
            ),
            description=row['description'],
            severity=row.get('severity', 'medium'),
            emergency_flag=row['emergency_flag'],
            affected_radius=row['affected_radius'],
            image_urls=row['image_urls'] or [],
            voice_recording_url=row['voice_recording_url'],
            verified=row['verified'],
            confidence=float(row['confidence']),
            upvotes=row['upvotes'],
            downvotes=row['downvotes'],
            created_at=datetime.fromisoformat(row['created_at']),
            verified_at=datetime.fromisoformat(row['verified_at']) if row['verified_at'] else None
        )
        
    except RecordNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    except Exception as e:
        logger.error(f"Error fetching report {report_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch report"
        )

@router.put("/{report_id}/verify", response_model=Dict[str, Any])
async def verify_report(
    report_id: str,
    verification: ReportVerification,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client),
    firestore = Depends(get_firestore_db)
):
    """Verify or dispute a report (admin only)"""
    # Check admin permissions
    if not current_user.is_admin:
        raise PermissionDeniedError("Admin access required")
    
    try:
        # Update in Supabase
        update_data = {
            "verified": verification.status == "verified",
            "confidence": verification.confidence,
            "verified_at": datetime.utcnow().isoformat(),
            "verified_by": current_user.id
        }
        
        result = supabase.table('reports').update(update_data).eq('id', report_id).execute()
        
        if not result.data:
            raise RecordNotFoundError("Report not found")
        
        # Update in Firestore
        firestore.collection('reports').document(report_id).update({
            "verification.status": verification.status,
            "verification.confidence": verification.confidence,
            "verification.verifiedBy": str(current_user.id),
            "verification.verifiedAt": datetime.utcnow(),
            "lastUpdated": datetime.utcnow()
        })
        
        logger.info(f"Report {report_id} verified by admin {current_user.id}")
        
        return {
            "success": True,
            "message": f"Report {verification.status}",
            "report_id": report_id,
            "verified_by": str(current_user.id),
            "verified_at": datetime.utcnow().isoformat()
        }
        
    except RecordNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    except Exception as e:
        logger.error(f"Error verifying report {report_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify report"
        )

@router.post("/{report_id}/vote", response_model=Dict[str, Any])
async def vote_on_report(
    report_id: str,
    vote: ReportVote,
    current_user: User = Depends(get_current_user),
    supabase = Depends(get_supabase_client),
    firestore = Depends(get_firestore_db)
):
    """Vote on a community report"""
    try:
        # Get current report
        result = supabase.table('reports').select('upvotes, downvotes').eq('id', report_id).execute()
        
        if not result.data:
            raise RecordNotFoundError("Report not found")
        
        current_report = result.data[0]
        
        # Update vote counts
        update_data = {}
        if vote.vote_type == 'upvote':
            update_data['upvotes'] = current_report['upvotes'] + 1
        else:
            update_data['downvotes'] = current_report['downvotes'] + 1
        
        # Update in Supabase
        supabase.table('reports').update(update_data).eq('id', report_id).execute()
        
        # Update in Firestore
        firestore_update = {}
        if vote.vote_type == 'upvote':
            firestore_update['verification.communityVotes.upvotes'] = current_report['upvotes'] + 1
        else:
            firestore_update['verification.communityVotes.downvotes'] = current_report['downvotes'] + 1
        
        firestore_update['lastUpdated'] = datetime.utcnow()
        firestore.collection('reports').document(report_id).update(firestore_update)
        
        logger.info(f"User {current_user.id} voted {vote.vote_type} on report {report_id}")
        
        return {
            "success": True,
            "message": f"Vote recorded: {vote.vote_type}",
            "report_id": report_id,
            "new_upvotes": update_data.get('upvotes', current_report['upvotes']),
            "new_downvotes": update_data.get('downvotes', current_report['downvotes'])
        }
        
    except RecordNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    except Exception as e:
        logger.error(f"Error voting on report {report_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to record vote"
        )

@router.post("/upload-image", response_model=Dict[str, str])
async def upload_report_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload an image for a disaster report"""
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise ValidationError("Only JPEG, PNG, and WebP images are allowed")
    
    # Validate file size (max 10MB)
    file_content = await file.read()
    if len(file_content) > 10 * 1024 * 1024:
        raise ValidationError("File size must be less than 10MB")
    
    try:
        # Generate unique filename
        file_extension = file.filename.split('.')[-1]
        unique_filename = f"reports/{current_user.id}/{uuid.uuid4()}.{file_extension}"
        
        # TODO: Upload to cloud storage (AWS S3, Google Cloud Storage, etc.)
        # For now, return a placeholder URL
        image_url = f"https://storage.sentinelx.app/{unique_filename}"
        
        logger.info(f"Image uploaded by user {current_user.id}: {unique_filename}")
        
        return {
            "url": image_url,
            "filename": unique_filename
        }
        
    except Exception as e:
        logger.error(f"Error uploading image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload image"
        )

async def process_new_report(report_id: str, user_id: int, is_emergency: bool):
    """Background task to process new reports"""
    try:
        # TODO: Implement ML verification
        # TODO: Check for similar reports
        # TODO: Send notifications to nearby users
        # TODO: If emergency flag, send immediate alerts
        
        if is_emergency:
            # Send emergency notifications
            logger.info(f"Processing emergency report {report_id}")
        
        logger.info(f"Processed report {report_id} from user {user_id}")
        
    except Exception as e:
        logger.error(f"Error processing report {report_id}: {e}")