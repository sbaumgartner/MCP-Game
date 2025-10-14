#!/bin/bash

# MCP MUD Game Setup Script

echo "Setting up MCP MUD Game..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create data directories
echo "Creating data directories..."
mkdir -p docker/dynamodb
mkdir -p data/logs

# Copy environment file
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp env.example .env
    echo "Please edit .env file with your configuration before continuing."
fi

# Build Docker images
echo "Building Docker images..."
docker-compose build

# Start infrastructure services
echo "Starting infrastructure services..."
docker-compose up -d dynamodb-local rabbitmq ollama

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 10

# Check if services are running
echo "Checking service status..."
docker-compose ps

# Pull Ollama model
echo "Pulling Ollama model (this may take a while)..."
docker exec ollama ollama pull llama3.2

echo "Setup complete!"
echo ""
echo "To start the game server:"
echo "  docker-compose up -d mcp-mud-server"
echo ""
echo "To start n8n agents:"
echo "  docker-compose up -d n8n-player1 n8n-player2 n8n-dm"
echo ""
echo "Access points:"
echo "  - MCP Server: localhost:8080"
echo "  - RabbitMQ Management: http://localhost:15672 (guest/guest)"
echo "  - n8n Player 1: http://localhost:5679 (player1/player1)"
echo "  - n8n Player 2: http://localhost:5680 (player2/player2)"
echo "  - n8n DM: http://localhost:5681 (dm/dm)"
echo "  - Ollama: http://localhost:11434"
