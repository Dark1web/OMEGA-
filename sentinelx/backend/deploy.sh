#!/bin/bash
# deploy.sh - SentinelX Deployment Script

set -e

echo "🚀 Starting SentinelX Deployment..."

# Colors for output
RED='[0;31m'
GREEN='[0;32m'
YELLOW='[1;33m'
NC='[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
print_status "Creating necessary directories..."
mkdir -p logs ssl

# Build and start services
print_status "Building and starting SentinelX services..."
docker-compose build --no-cache

print_status "Starting services..."
docker-compose up -d

print_status "🎉 SentinelX deployment completed!"
print_status "Access the application at: http://localhost"
print_status "API documentation at: http://localhost:8000/docs"
