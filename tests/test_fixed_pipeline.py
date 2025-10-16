#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.state import create_initial_state
from app.core.graph import news_digest_graph
from app.services.cache import cache_manager

async def test_fixed_pipeline():
    """Test the pipeline with the fixes"""
    print("🧪 Testing fixed pipeline...")
    
    # Initialize system
    await cache_manager.initialize()
    
    # Create initial state
    initial_state = create_initial_state(
        categories=["technology"],
        max_articles=3,
        user_preferences={}
    )
    initial_state["digest_id"] = "fixed_test_001"
    
    try:
        result = await news_digest_graph.run(initial_state)
        
        print("✅ Pipeline completed successfully!")
        print(f"📊 Processed {len(result.get('processed_articles', []))} articles")
        print(f"📝 Generated {len(result.get('summaries', []))} summaries")
        print(f"⚖️  Analyzed {len(result.get('bias_analyses', []))} articles")
        
        newsletter = result.get('newsletter_content', {})
        print(f"🎨 Newsletter: {newsletter.get('title', 'No title')}")
        
        if newsletter.get('sections'):
            for section_name, section in newsletter['sections'].items():
                if section_name == 'top_stories' and section.get('stories'):
                    print(f"📰 Top Stories: {len(section['stories'])}")
                elif section_name == 'quick_briefs' and section.get('briefs'):
                    print(f"📋 Quick Briefs: {len(section['briefs'])}")
        
        return result
        
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_fixed_pipeline())