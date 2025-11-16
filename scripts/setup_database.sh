#!/bin/bash

# ============================================
# Database Setup Script
# Initializes SQLite database and creates tables
# ============================================

set -e  # Exit on error

echo "🗄️  Setting up Editorial AI Agent Database"
echo "=============================================="

# Create data directories
mkdir -p data/database
mkdir -p data/articles_raw
mkdir -p data/articles_generated
mkdir -p data/images
mkdir -p data/logs

echo "📁 Created data directories"

# Initialize database
echo ""
echo "📦 Initializing SQLite database..."

python3 << EOF
import sys
sys.path.append('.')

from backend.src.database.models import Base
from sqlalchemy import create_engine

# Create database
engine = create_engine("sqlite:///data/database/editorial.db", echo=True)

# Create all tables
Base.metadata.create_all(engine)

print("\n✅ Database tables created successfully!")
print("\nTables:")
for table_name in Base.metadata.tables.keys():
    print(f"  - {table_name}")
EOF

echo ""
echo "=============================================="
echo "✅ Database Setup Complete!"
echo "=============================================="
echo ""
echo "Database location: data/database/editorial.db"
echo ""
echo "Next steps:"
echo "  1. Configure .env file with your settings"
echo "  2. Run docker-compose up -d to start services"
echo "  3. Access API docs at http://localhost:8000/api/docs"
echo ""
