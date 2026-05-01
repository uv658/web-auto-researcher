#!/bin/bash
# Quick start script for Web-Auto Researcher
set -e

echo "🔍 Web-Auto Researcher (WAR) — Setup"
echo "======================================"

# Check Python version
python3 -c "import sys; assert sys.version_info >= (3, 10), 'Python 3.10+ required'" 2>/dev/null || {
    echo "❌ Python 3.10+ is required"
    exit 1
}
echo "✅ Python version OK"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate
source .venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -e ".[dev]" --quiet

# Install Playwright browsers
echo "🌐 Installing Playwright Chromium..."
playwright install chromium

echo ""
echo "✅ Setup complete!"
echo ""
echo "Usage:"
echo "  war research 'minimalist UI trends'"
echo "  war research 'GitHub 最火 3D 渲染库' --sites google,github --compare"
echo "  war keywords '极简风格设计'"
echo ""
echo "Happy researching! 🔍"
