#!/bin/bash

# Bitget Trading Bot Setup Script

echo "🚀 Setting up Bitget Trading Bot..."
echo "=================================="

# Check Python version
python_version=$(python3 --version 2>&1 | grep -oP '(?<=Python )\d+\.\d+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    echo "✅ Python $python_version detected (>= $required_version required)"
else
    echo "❌ Python $required_version or higher is required. Current version: $python_version"
    exit 1
fi

# Install dependencies
echo "📦 Installing Python dependencies..."
if pip3 install -r requirements.txt; then
    echo "✅ Dependencies installed successfully"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp env_example.txt .env
    echo "✅ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env file with your Bitget API credentials:"
    echo "   - BITGET_API_KEY"
    echo "   - BITGET_SECRET_KEY" 
    echo "   - BITGET_PASSPHRASE"
    echo ""
else
    echo "✅ .env file already exists"
fi

# Make scripts executable
chmod +x main.py
chmod +x example_usage.py

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Edit .env file with your Bitget API credentials"
echo "2. Test connection: python3 main.py --test-connection"
echo "3. Run examples: python3 example_usage.py"
echo "4. Start trading: python3 main.py"
echo ""
echo "📚 Read README.md for detailed instructions"
echo "⚠️  Start with small amounts and monitor closely!"
