// MongoDB initialization script for SentinelX
db = db.getSiblingDB('sentinelx');

// Create collections
db.createCollection('users');
db.createCollection('emergency_resources');
db.createCollection('seismic_readings');
db.createCollection('aid_distributions');
db.createCollection('issue_reports');

// Create indexes
db.users.createIndex({ "username": 1 }, { unique: true });
db.users.createIndex({ "email": 1 }, { unique: true });

db.emergency_resources.createIndex({ "type": 1, "status": 1 });
db.emergency_resources.createIndex({ "lat": "2dsphere", "lng": "2dsphere" });

db.seismic_readings.createIndex({ "timestamp": -1 });
db.seismic_readings.createIndex({ "lat": "2dsphere", "lng": "2dsphere" });

db.aid_distributions.createIndex({ "timestamp": -1 });

// Create admin user
db.users.insertOne({
    username: "admin",
    email: "admin@sentinelx.com",
    password: "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/vYqHh6e", // "admin123"
    role: "admin",
    created_at: new Date(),
    is_verified: true,
    contributions: 0,
    points: 0
});

print("SentinelX database initialized successfully!"); 