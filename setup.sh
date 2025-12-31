#!/bin/bash

# Smart Parking System Setup Script

echo "======================================"
echo "Smart Parking System - Setup"
echo "======================================"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✓ Docker and Docker Compose found"
echo ""

# Create environment files from examples
echo "Setting up environment files..."

if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    echo "✓ Created backend/.env"
fi

if [ ! -f cv-service/.env ]; then
    cp cv-service/.env.example cv-service/.env
    echo "✓ Created cv-service/.env"
fi

if [ ! -f frontend/.env ]; then
    cp frontend/.env.example frontend/.env
    echo "✓ Created frontend/.env"
fi

echo ""
echo "Creating necessary directories..."

# Create log directories
mkdir -p backend/logs
mkdir -p cv-service/logs
mkdir -p cv-service/weights

echo "✓ Directories created"
echo ""

# Download model weights
echo "Downloading model weights..."
cd cv-service
python3 download_weights.py
cd ..

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Edit .env files with your configuration"
echo "2. Add your Razorpay credentials in backend/.env"
echo "3. Run: docker-compose up --build"
echo ""
echo "Access the application:"
echo "  - Frontend: http://localhost:3000"
echo "  - Backend API: http://localhost:5000"
echo "  - CV Service: http://localhost:8000"
echo ""
