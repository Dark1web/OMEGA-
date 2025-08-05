-- SentinelX Supabase (PostgreSQL) Schema
-- Complete replacement for Firebase with real-time features and authentication

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Users table (replaces Firebase Auth)
CREATE TABLE auth.users (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    password_hash VARCHAR(255),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    avatar_url TEXT,
    language VARCHAR(10) DEFAULT 'en',
    gps_enabled BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP,
    deleted_at TIMESTAMP
);

-- User preferences (extends user profile)
CREATE TABLE user_preferences (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    regions JSONB DEFAULT '[]',
    alert_types JSONB DEFAULT '["flood", "heatwave", "earthquake", "wildfire"]',
    frequency VARCHAR(20) DEFAULT 'instant',
    notification_channels JSONB DEFAULT '{"email": true, "sms": false, "push": true, "telegram": false}',
    emergency_contacts JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- User statistics
CREATE TABLE user_stats (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    reports_submitted INTEGER DEFAULT 0,
    alerts_received INTEGER DEFAULT 0,
    accuracy_score DECIMAL(3, 2) DEFAULT 0.0,
    reputation_score INTEGER DEFAULT 0,
    last_updated TIMESTAMP DEFAULT NOW()
);

-- Real-time alerts
CREATE TABLE alerts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    type VARCHAR(50) NOT NULL,
    region JSONB NOT NULL,
    location POINT,
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    message JSONB NOT NULL, -- Multi-language support
    confidence DECIMAL(3, 2) CHECK (confidence >= 0 AND confidence <= 1),
    source VARCHAR(255),
    metadata JSONB DEFAULT '{}',
    affected_areas JSONB DEFAULT '[]',
    affected_radius INTEGER DEFAULT 1000, -- meters
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    acknowledged_by JSONB DEFAULT '[]',
    created_by UUID REFERENCES auth.users(id),
    priority INTEGER DEFAULT 1 CHECK (priority >= 1 AND priority <= 5)
);

-- Community reports
CREATE TABLE reports (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id),
    user_info JSONB NOT NULL, -- Cached user info
    type VARCHAR(50) NOT NULL,
    location POINT NOT NULL,
    location_accuracy DECIMAL(5, 2),
    address TEXT,
    description TEXT,
    media JSONB DEFAULT '{}', -- Images, videos, audio
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    emergency_flag BOOLEAN DEFAULT FALSE,
    affected_radius INTEGER DEFAULT 500,
    verification JSONB DEFAULT '{"status": "pending", "confidence": 0.5, "ml_score": 0.0, "community_votes": {"upvotes": 0, "downvotes": 0, "voters": []}}',
    responses JSONB DEFAULT '[]',
    tags TEXT[],
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Misinformation detection
CREATE TABLE misinformation (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    content TEXT NOT NULL,
    source JSONB NOT NULL,
    classification JSONB NOT NULL,
    analysis JSONB DEFAULT '{}',
    propagation JSONB DEFAULT '{}',
    related_reports JSONB DEFAULT '[]',
    corrections JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW(),
    last_analyzed TIMESTAMP DEFAULT NOW()
);

-- Emergency communications/chat
CREATE TABLE emergency_communications (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    participants JSONB NOT NULL, -- Array of user IDs
    type VARCHAR(20) DEFAULT 'emergency',
    location POINT,
    radius INTEGER DEFAULT 1000,
    messages JSONB DEFAULT '[]',
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- User location tracking
CREATE TABLE user_locations (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id),
    location POINT NOT NULL,
    accuracy DECIMAL(5, 2),
    altitude DECIMAL(8, 2),
    speed DECIMAL(5, 2),
    heading DECIMAL(5, 2),
    recorded_at TIMESTAMP DEFAULT NOW(),
    is_emergency BOOLEAN DEFAULT FALSE,
    battery_level INTEGER,
    network_type VARCHAR(20)
);

-- Weather data cache
CREATE TABLE weather_cache (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    location POINT NOT NULL,
    current JSONB NOT NULL,
    forecast JSONB DEFAULT '[]',
    alerts JSONB DEFAULT '[]',
    last_updated TIMESTAMP DEFAULT NOW(),
    source VARCHAR(100)
);

-- Disaster tracking
CREATE TABLE disaster_tracking (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    disaster_id UUID,
    location POINT NOT NULL,
    intensity DECIMAL(5, 2),
    movement_direction DECIMAL(5, 2),
    movement_speed DECIMAL(5, 2),
    affected_area GEOMETRY(POLYGON, 4326),
    estimated_casualties INTEGER,
    evacuation_zones GEOMETRY(MULTIPOLYGON, 4326),
    updated_at TIMESTAMP DEFAULT NOW(),
    data_source VARCHAR(100),
    confidence DECIMAL(3, 2)
);

-- Social media sentiment
CREATE TABLE social_sentiment (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    location POINT,
    sentiment_score DECIMAL(3, 2),
    panic_level DECIMAL(3, 2),
    misinformation_score DECIMAL(3, 2),
    post_count INTEGER,
    engagement_total INTEGER,
    trending_keywords TEXT[],
    time_window INTERVAL DEFAULT '1 hour',
    calculated_at TIMESTAMP DEFAULT NOW()
);

-- Notification log
CREATE TABLE notifications_sent (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id),
    alert_id UUID REFERENCES alerts(id),
    channel VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'sent',
    sent_at TIMESTAMP DEFAULT NOW(),
    delivered_at TIMESTAMP,
    acknowledged_at TIMESTAMP,
    error_message TEXT
);

-- Create indexes for performance
CREATE INDEX idx_alerts_location ON alerts USING GIST (location);
CREATE INDEX idx_alerts_active ON alerts (is_active, created_at);
CREATE INDEX idx_alerts_type ON alerts (type, severity);
CREATE INDEX idx_reports_location ON reports USING GIST (location);
CREATE INDEX idx_reports_verified ON reports USING GIN ((verification->>'status'));
CREATE INDEX idx_reports_user ON reports (user_id, created_at DESC);
CREATE INDEX idx_user_locations_recent ON user_locations (user_id, recorded_at DESC);
CREATE INDEX idx_user_locations_location ON user_locations USING GIST (location);
CREATE INDEX idx_disaster_tracking_location ON disaster_tracking USING GIST (location);
CREATE INDEX idx_social_sentiment_location ON social_sentiment USING GIST (location);
CREATE INDEX idx_weather_cache_location ON weather_cache USING GIST (location);
CREATE INDEX idx_notifications_user ON notifications_sent (user_id, sent_at DESC);

-- Enable Row Level Security (RLS)
ALTER TABLE auth.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_stats ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE misinformation ENABLE ROW LEVEL SECURITY;
ALTER TABLE emergency_communications ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE weather_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE disaster_tracking ENABLE ROW LEVEL SECURITY;
ALTER TABLE social_sentiment ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications_sent ENABLE ROW LEVEL SECURITY;

-- RLS Policies for authentication
CREATE POLICY "Users can view their own profile" ON auth.users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile" ON auth.users
    FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Users can view their own preferences" ON user_preferences
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can update their own preferences" ON user_preferences
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can view their own stats" ON user_stats
    FOR SELECT USING (auth.uid() = user_id);

-- RLS Policies for alerts
CREATE POLICY "Anyone can view active alerts" ON alerts
    FOR SELECT USING (is_active = true);

CREATE POLICY "Authenticated users can create alerts" ON alerts
    FOR INSERT WITH CHECK (auth.uid() IS NOT NULL);

CREATE POLICY "Admins can manage alerts" ON alerts
    FOR ALL USING (
        auth.uid() IN (
            SELECT user_id FROM user_preferences 
            WHERE (preferences->>'role')::text = 'admin'
        )
    );

-- RLS Policies for reports
CREATE POLICY "Users can view verified reports" ON reports
    FOR SELECT USING ((verification->>'status')::text = 'verified');

CREATE POLICY "Users can create reports" ON reports
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own reports" ON reports
    FOR UPDATE USING (auth.uid() = user_id);

-- RLS Policies for user locations
CREATE POLICY "Users can view their own location" ON user_locations
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own location" ON user_locations
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- RLS Policies for emergency communications
CREATE POLICY "Users can access communications they're part of" ON emergency_communications
    FOR ALL USING (auth.uid()::text = ANY(participants));

-- Functions for real-time features
CREATE OR REPLACE FUNCTION notify_new_alert()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('new_alert', row_to_json(NEW)::text);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION notify_new_report()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('new_report', row_to_json(NEW)::text);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION notify_emergency_communication()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('emergency_communication', row_to_json(NEW)::text);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for real-time notifications
CREATE TRIGGER alert_notification
    AFTER INSERT ON alerts
    FOR EACH ROW
    EXECUTE FUNCTION notify_new_alert();

CREATE TRIGGER report_notification
    AFTER INSERT ON reports
    FOR EACH ROW
    EXECUTE FUNCTION notify_new_report();

CREATE TRIGGER emergency_communication_notification
    AFTER INSERT OR UPDATE ON emergency_communications
    FOR EACH ROW
    EXECUTE FUNCTION notify_emergency_communication();

-- Function to calculate distance between points
CREATE OR REPLACE FUNCTION calculate_distance_meters(point1 POINT, point2 POINT)
RETURNS NUMERIC AS $$
BEGIN
    RETURN ST_Distance_Sphere(
        ST_MakePoint(point1[0], point1[1]),
        ST_MakePoint(point2[0], point2[1])
    );
END;
$$ LANGUAGE plpgsql;

-- Function to find users in affected area
CREATE OR REPLACE FUNCTION find_users_in_alert_area(alert_location POINT, alert_radius INTEGER)
RETURNS TABLE(user_id UUID, distance NUMERIC) AS $$
BEGIN
    RETURN QUERY
    SELECT ul.user_id, calculate_distance_meters(alert_location, ul.location) as distance
    FROM user_locations ul
    WHERE calculate_distance_meters(alert_location, ul.location) <= alert_radius
    AND ul.recorded_at > NOW() - INTERVAL '1 hour';
END;
$$ LANGUAGE plpgsql;

-- Function to update user stats
CREATE OR REPLACE FUNCTION update_user_stats()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO user_stats (user_id, reports_submitted, alerts_received, accuracy_score, reputation_score)
    VALUES (NEW.user_id, 1, 0, 0.0, 10)
    ON CONFLICT (user_id) 
    DO UPDATE SET 
        reports_submitted = user_stats.reports_submitted + 1,
        last_updated = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_stats_on_report
    AFTER INSERT ON reports
    FOR EACH ROW
    EXECUTE FUNCTION update_user_stats();

-- Function to hash passwords
CREATE OR REPLACE FUNCTION hash_password(password TEXT)
RETURNS TEXT AS $$
BEGIN
    RETURN crypt(password, gen_salt('bf'));
END;
$$ LANGUAGE plpgsql;

-- Function to verify passwords
CREATE OR REPLACE FUNCTION verify_password(password TEXT, hash TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN crypt(password, hash) = hash;
END;
$$ LANGUAGE plpgsql;

-- Create default admin user (password: admin123)
INSERT INTO auth.users (email, password_hash, first_name, last_name, is_verified, is_active)
VALUES (
    'admin@sentinelx.com',
    crypt('admin123', gen_salt('bf')),
    'Admin',
    'User',
    true,
    true
) ON CONFLICT (email) DO NOTHING;

-- Insert admin preferences
INSERT INTO user_preferences (user_id, regions, alert_types, frequency, notification_channels)
SELECT 
    id,
    '["global"]'::jsonb,
    '["flood", "heatwave", "earthquake", "wildfire", "tsunami", "volcanic"]'::jsonb,
    'instant',
    '{"email": true, "sms": true, "push": true, "telegram": true}'::jsonb
FROM auth.users 
WHERE email = 'admin@sentinelx.com'
ON CONFLICT (user_id) DO NOTHING;