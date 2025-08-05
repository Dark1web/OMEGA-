-- SentinelX MySQL Database Schema
-- Primary relational data storage

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    uid VARCHAR(128) UNIQUE,
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- User preferences
CREATE TABLE user_preferences (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    regions JSON,
    alert_types JSON,
    frequency ENUM('instant', 'hourly', 'daily'),
    gps_enabled BOOLEAN DEFAULT TRUE,
    language VARCHAR(10) DEFAULT 'en',
    notification_channels JSON,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Weather data
CREATE TABLE weather_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    location_lat DECIMAL(10, 8),
    location_lng DECIMAL(11, 8),
    temperature DECIMAL(5, 2),
    humidity DECIMAL(5, 2),
    rainfall DECIMAL(8, 2),
    wind_speed DECIMAL(5, 2),
    pressure DECIMAL(7, 2),
    recorded_at TIMESTAMP,
    INDEX idx_location (location_lat, location_lng),
    INDEX idx_time (recorded_at)
);

-- News articles
CREATE TABLE news_articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(500),
    content TEXT,
    source VARCHAR(255),
    url VARCHAR(1000),
    location_mentioned VARCHAR(255),
    location_lat DECIMAL(10, 8),
    location_lng DECIMAL(11, 8),
    disaster_type ENUM('flood', 'heatwave', 'earthquake', 'wildfire', 'cyclone', 'drought', 'landslide', 'other'),
    sentiment_score DECIMAL(3, 2),
    credibility_score DECIMAL(3, 2),
    published_at TIMESTAMP,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_disaster_type (disaster_type),
    INDEX idx_published (published_at),
    INDEX idx_location_news (location_lat, location_lng)
);

-- Social media posts
CREATE TABLE social_posts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    platform ENUM('twitter', 'facebook', 'instagram', 'telegram', 'reddit'),
    post_id VARCHAR(255),
    content TEXT,
    author VARCHAR(255),
    author_verified BOOLEAN DEFAULT FALSE,
    location_lat DECIMAL(10, 8),
    location_lng DECIMAL(11, 8),
    hashtags JSON,
    engagement_score INT,
    disaster_relevance DECIMAL(3, 2),
    misinformation_score DECIMAL(3, 2),
    posted_at TIMESTAMP,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_platform (platform),
    INDEX idx_relevance (disaster_relevance),
    INDEX idx_location_social (location_lat, location_lng)
);

-- Disaster events
CREATE TABLE disaster_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type ENUM('flood', 'heatwave', 'earthquake', 'wildfire', 'cyclone', 'drought', 'landslide', 'other'),
    location_lat DECIMAL(10, 8),
    location_lng DECIMAL(11, 8),
    affected_radius INT, -- in meters
    severity ENUM('low', 'medium', 'high', 'critical'),
    confidence DECIMAL(3, 2),
    status ENUM('predicted', 'active', 'resolved'),
    source VARCHAR(255),
    description TEXT,
    started_at TIMESTAMP,
    ended_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_type_status (type, status),
    INDEX idx_location_disaster (location_lat, location_lng),
    INDEX idx_severity (severity)
);

-- ML model predictions
CREATE TABLE ml_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(100),
    input_data JSON,
    prediction_result JSON,
    confidence DECIMAL(3, 2),
    location_lat DECIMAL(10, 8),
    location_lng DECIMAL(11, 8),
    prediction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_model (model_name),
    INDEX idx_confidence (confidence),
    INDEX idx_location_ml (location_lat, location_lng)
);

-- API usage tracking
CREATE TABLE api_usage (
    id INT AUTO_INCREMENT PRIMARY KEY,
    endpoint VARCHAR(255),
    user_id INT NULL,
    ip_address VARCHAR(45),
    request_method VARCHAR(10),
    response_status INT,
    response_time_ms INT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_endpoint (endpoint),
    INDEX idx_timestamp (timestamp)
);