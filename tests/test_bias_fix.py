#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.state import create_initial_state
from app.core.graph import news_digest_graph
from app.services.cache import cache_manager

async def test_bias_analysis():
    """Test that bias analysis is now working"""
    print("🧪 Testing Bias Analysis Fix...")
    
    # Initialize system
    await cache_manager.initialize()
    
    # Create initial state
    initial_state = create_initial_state(
        categories=["technology", "politics"],  # Add politics for more controversial content
        max_articles=5,
        user_preferences={}
    )
    initial_state["digest_id"] = "bias_test_001"
    
    try:
        result = await news_digest_graph.run(initial_state)
        
        print("🎉 Pipeline completed!")
        print("=" * 40)
        
        # Check bias analysis results
        bias_analyses = result.get("bias_analyses", [])
        summaries = result.get("summaries", [])
        
        print(f"📝 Summaries generated: {len(summaries)}")
        print(f"⚖️  Bias analyses completed: {len(bias_analyses)}")
        
        if bias_analyses:
            print("\n🔍 Bias Analysis Results:")
            for i, analysis in enumerate(bias_analyses[:3]):  # Show first 3
                print(f"  {i+1}. {analysis.get('article_title', 'Unknown')}")
                print(f"     - Political Leaning: {analysis.get('political_leaning', 'unknown')}")
                print(f"     - Sentiment: {analysis.get('sentiment', 'unknown')}")
                print(f"     - Factuality: {analysis.get('factuality_score', 0)}")
        else:
            print("❌ No bias analyses generated - fix didn't work")
        
        # Show newsletter status
        newsletter = result.get("newsletter_content", {})
        print(f"\n🎨 Newsletter: {newsletter.get('title', 'No title')}")
        
        return result
        
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_bias_analysis())