#!/bin/bash

# Stop on error
set -e

echo "🧹🧼 cleaning old environment!"
rm -rf venv
rm -rf __pycache__
rm -rf .pytest_cache
rm -rf .ipynb_checkpoints
rm -rf .mypy

# Clean up any nested caches
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -type d -name ".ipynb_checkpoints" -exec rm -rf {} + 
find . -type d -name ".mypy" -exec rm -rf {} +

echo "🎈 creating new virtual env"
python3 -m venv venv
source venv/bin/activate

echo "🍽️ installing dependencies"
# FIXED: Added spaces around the brackets [ ]
if [ -f "requirements.txt" ]; then
    pip install --upgrade pip  
    pip install -r requirements.txt
else
    echo "❌ Error! requirements.txt not found"
    exit 1
fi

echo "✅ setup complete!"
echo "adk web"