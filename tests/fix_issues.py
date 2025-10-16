#!/usr/bin/env python3
"""
Quick fix script for common setup issues
"""

import os
import json
import shutil
import asyncio
from pathlib import Path

async def fix_cache_issues():
    """Fix cache directory and file issues"""
    print("🛠️ Fixing cache issues...")
    
    cache_dir = "data/cache"
    
    # Recreate cache directory
    if os.path.exists(cache_dir):
        shutil.rmtree(cache_dir)
        print("✅ Removed old cache directory")
    
    os.makedirs(cache_dir, exist_ok=True)
    
    # Create fresh index file
    index_path = os.path.join(cache_dir, "index.json")
    with open(index_path, 'w') as f:
        json.dump({"cache_entries": {}}, f, indent=2)
    
    print("✅ Created fresh cache index")
    return True

async def check_directories():
    """Ensure all required directories exist"""
    print("📁 Checking directories...")
    
    directories = [
        "data/cache",
        "data/outputs", 
        "data/templates",
        "logs"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ {directory}")
    
    return True

async def check_imports():
    """Test that all modules can be imported"""
    print("🔍 Testing imports...")
    
    try:
        from app.core.config import settings
        print("✅ app.core.config")
        
        from app.core.clients import azure_clients
        print("✅ app.core.clients") 
        
        from app.agents.orchestrator import orchestrator
        print("✅ app.agents.orchestrator")
        
        from app.agents.news_collector import news_collector
        print("✅ app.agents.news_collector")
        
        from app.agents.summarizer import summarizer
        print("✅ app.agents.summarizer")
        
        from app.agents.bias_analyst import bias_analyst
        print("✅ app.agents.bias_analyst")
        
        from app.agents.newsletter_composer import newsletter_composer
        print("✅ app.agents.newsletter_composer")
        
        from app.services.cache import cache_manager
        print("✅ app.services.cache")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

async def main():
    """Run all fixes"""
    print("🚀 Starting system fixes...")
    
    success = True
    
    # Fix directories
    if not await check_directories():
        success = False
    
    # Fix cache
    if not await fix_cache_issues():
        success = False
    
    # Test imports
    if not await check_imports():
        success = False
    
    if success:
        print("\n🎉 All fixes completed successfully!")
        print("➡️ Try running the health check again:")
        print("  curl http://localhost:8000/health")
    else:
        print("\n❌ Some fixes failed. Check the errors above.")

if __name__ == "__main__":
    asyncio.run(main())