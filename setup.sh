#!/bin/bash
# Legal FAQ Assistant - Setup Script
# This script sets up the development environment

set -e

echo "🏢 Legal FAQ Assistant - Development Setup"
echo "==========================================="
echo ""

# Check Python version
echo "✓ Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "  Found Python: $PYTHON_VERSION"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 11) else 1)"; then
    echo "❌ Python 3.11+ required"
    exit 1
fi

# Create virtual environment
echo "✓ Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
echo "✓ Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install dependencies
echo "✓ Installing dependencies..."
pip install -r requirements.txt

# Install development dependencies
echo "✓ Installing dev dependencies..."
pip install -e ".[dev]"

# Generate encryption key
echo ""
echo "✓ Generating encryption key..."
ENCRYPTION_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# Create .env file
echo "✓ Creating .env file..."
cp .env.example .env
sed -i "s/your-secure-32-byte-master-key-here/$ENCRYPTION_KEY/" .env

# Run tests
echo ""
echo "✓ Running tests..."
pytest tests/unit/test_data_pipeline.py -v --tb=short

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Review .env configuration (especially for production)"
echo "2. Test encryption: pytest tests/unit/test_data_pipeline.py::TestSecureDataLoader -v"
echo "3. Start Docker services: docker-compose -f docker/docker-compose.yml up -d"
echo "4. See README.md for full documentation"
echo ""
echo "Your ENCRYPTION_KEY (save this securely):"
echo "  $ENCRYPTION_KEY"
echo ""
