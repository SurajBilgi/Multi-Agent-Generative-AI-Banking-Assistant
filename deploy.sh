#!/bin/bash

# Multi-Agent Banking Assistant API Deployment Script
# Supports development, staging, and production environments

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="banking-assistant"
API_PORT=8000
FRONTEND_PORT=8501

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_requirements() {
    log_info "Checking system requirements..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if .env file exists
    if [ ! -f .env ]; then
        log_warning ".env file not found. Creating from template..."
        create_env_file
    fi
    
    log_success "Requirements check passed"
}

create_env_file() {
    cat > .env << EOF
# Database Configuration
DB_HOST=postgres
DB_PORT=5432
DB_NAME=banking_assistant
DB_USER=banking_user
DB_PASSWORD=banking_password

# Redis Configuration
REDIS_URL=redis://redis:6379

# OpenAI Configuration (REQUIRED - Add your API key)
OPENAI_API_KEY=your_openai_api_key_here

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=false

# Model Configuration
LLM_MODEL=gpt-3.5-turbo
TEMPERATURE=0.1
MAX_TOKENS=2000

# Security
SECRET_KEY=$(openssl rand -hex 32)
ALLOWED_HOSTS=localhost,127.0.0.1,api.bankingassistant.local

# Monitoring
ENABLE_MONITORING=true
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
EOF
    
    log_warning "Please edit .env file and add your OpenAI API key before continuing"
    read -p "Press Enter after updating the .env file..."
}

setup_directories() {
    log_info "Setting up directories..."
    
    # Create necessary directories
    mkdir -p logs
    mkdir -p monitoring/grafana/dashboards
    mkdir -p monitoring/grafana/provisioning
    mkdir -p nginx/ssl
    
    # Set permissions
    chmod 755 logs
    
    log_success "Directories created"
}

validate_env() {
    log_info "Validating environment configuration..."
    
    if grep -q "your_openai_api_key_here" .env; then
        log_error "Please update OPENAI_API_KEY in .env file"
        exit 1
    fi
    
    # Source environment variables
    set -a
    source .env
    set +a
    
    if [ -z "$OPENAI_API_KEY" ]; then
        log_error "OPENAI_API_KEY is not set"
        exit 1
    fi
    
    log_success "Environment validation passed"
}

build_images() {
    log_info "Building Docker images..."
    
    # Build API image
    log_info "Building API image..."
    docker build -f Dockerfile.api -t ${PROJECT_NAME}-api:latest .
    
    # Build frontend image
    log_info "Building frontend image..."
    docker build -f Dockerfile.frontend -t ${PROJECT_NAME}-frontend:latest .
    
    log_success "Docker images built successfully"
}

deploy_development() {
    log_info "Deploying in development mode..."
    
    # Use docker-compose for development
    docker-compose -f docker-compose.yml up -d postgres redis
    
    # Wait for services to be ready
    log_info "Waiting for database to be ready..."
    sleep 10
    
    # Start API and frontend
    docker-compose -f docker-compose.yml up -d api frontend
    
    # Wait for services to start
    sleep 15
    
    check_services
    
    log_success "Development deployment completed!"
    log_info "API available at: http://localhost:${API_PORT}"
    log_info "Frontend available at: http://localhost:${FRONTEND_PORT}"
    log_info "API Documentation: http://localhost:${API_PORT}/docs"
}

deploy_production() {
    log_info "Deploying in production mode..."
    
    # Use docker-compose with all services including monitoring
    docker-compose -f docker-compose.yml up -d
    
    # Wait for services to be ready
    log_info "Waiting for all services to be ready..."
    sleep 30
    
    check_services
    
    log_success "Production deployment completed!"
    log_info "API available at: http://localhost:${API_PORT}"
    log_info "Frontend available at: http://localhost:${FRONTEND_PORT}"
    log_info "Nginx available at: http://localhost:80"
    log_info "Prometheus available at: http://localhost:9090"
    log_info "Grafana available at: http://localhost:3000 (admin/admin123)"
}

check_services() {
    log_info "Checking service health..."
    
    # Check API health
    max_attempts=30
    attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f -s http://localhost:${API_PORT}/health > /dev/null; then
            log_success "API service is healthy"
            break
        else
            log_info "Waiting for API service... (attempt $attempt/$max_attempts)"
            sleep 5
            ((attempt++))
        fi
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "API service failed to start"
        show_logs
        exit 1
    fi
    
    # Check system status
    if curl -f -s http://localhost:${API_PORT}/system-status > /dev/null; then
        log_success "System status check passed"
    else
        log_warning "System status check failed - some components may not be ready"
    fi
}

show_logs() {
    log_info "Showing recent logs..."
    docker-compose logs --tail=50 api
}

stop_services() {
    log_info "Stopping services..."
    docker-compose down
    log_success "Services stopped"
}

clean_deployment() {
    log_info "Cleaning up deployment..."
    docker-compose down -v --remove-orphans
    docker system prune -f
    log_success "Cleanup completed"
}

backup_data() {
    log_info "Creating data backup..."
    
    timestamp=$(date +%Y%m%d_%H%M%S)
    backup_dir="backups/${timestamp}"
    mkdir -p "$backup_dir"
    
    # Backup database
    docker exec banking_postgres pg_dump -U banking_user banking_assistant > "$backup_dir/database.sql"
    
    # Backup Redis data (if needed)
    docker exec banking_redis redis-cli BGSAVE
    
    log_success "Backup created in $backup_dir"
}

restore_data() {
    if [ -z "$1" ]; then
        log_error "Please provide backup directory path"
        exit 1
    fi
    
    backup_dir="$1"
    
    if [ ! -d "$backup_dir" ]; then
        log_error "Backup directory not found: $backup_dir"
        exit 1
    fi
    
    log_info "Restoring data from $backup_dir..."
    
    # Restore database
    if [ -f "$backup_dir/database.sql" ]; then
        docker exec -i banking_postgres psql -U banking_user banking_assistant < "$backup_dir/database.sql"
        log_success "Database restored"
    fi
    
    log_success "Data restoration completed"
}

update_deployment() {
    log_info "Updating deployment..."
    
    # Pull latest changes
    git pull origin main
    
    # Rebuild images
    build_images
    
    # Restart services
    docker-compose up -d --force-recreate
    
    # Wait and check
    sleep 15
    check_services
    
    log_success "Deployment updated successfully"
}

scale_api() {
    replicas=${1:-3}
    log_info "Scaling API to $replicas replicas..."
    
    docker-compose up -d --scale api=$replicas
    
    log_success "API scaled to $replicas replicas"
}

show_status() {
    log_info "Service Status:"
    docker-compose ps
    
    echo ""
    log_info "System Resources:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"
    
    echo ""
    log_info "API Health:"
    curl -s http://localhost:${API_PORT}/health | jq '.' 2>/dev/null || echo "API not responding"
}

show_help() {
    echo "Multi-Agent Banking Assistant Deployment Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  dev         Deploy in development mode"
    echo "  prod        Deploy in production mode"
    echo "  stop        Stop all services"
    echo "  restart     Restart all services"
    echo "  clean       Clean up deployment (removes volumes)"
    echo "  backup      Create data backup"
    echo "  restore     Restore data from backup"
    echo "  update      Update deployment with latest changes"
    echo "  scale [N]   Scale API to N replicas (default: 3)"
    echo "  status      Show service status"
    echo "  logs        Show recent logs"
    echo "  help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 dev              # Deploy for development"
    echo "  $0 prod             # Deploy for production"
    echo "  $0 scale 5          # Scale API to 5 replicas"
    echo "  $0 restore backups/20240115_143000  # Restore from backup"
}

# Main script logic
case "${1:-help}" in
    "dev")
        check_requirements
        setup_directories
        validate_env
        build_images
        deploy_development
        ;;
    "prod")
        check_requirements
        setup_directories
        validate_env
        build_images
        deploy_production
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        stop_services
        sleep 5
        docker-compose up -d
        check_services
        ;;
    "clean")
        clean_deployment
        ;;
    "backup")
        backup_data
        ;;
    "restore")
        restore_data "$2"
        ;;
    "update")
        update_deployment
        ;;
    "scale")
        scale_api "$2"
        ;;
    "status")
        show_status
        ;;
    "logs")
        show_logs
        ;;
    "help"|*)
        show_help
        ;;
esac
