"""
Background Services for SentinelX Disaster Monitoring Platform
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import numpy as np
from sklearn.cluster import DBSCAN
from bson import ObjectId

logger = logging.getLogger(__name__)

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
        
        # Import manager here to avoid circular imports
        from .main import manager
        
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
        from .main import manager
        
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