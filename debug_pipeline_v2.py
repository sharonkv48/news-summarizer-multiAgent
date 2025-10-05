#!/usr/bin/env python3
import asyncio
import sys
import os
import logging

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up logging
logging.basicConfig(level=logging.DEBUG)

from app.core.state import create_initial_state
from app.agents.orchestrator import orchestrator
from app.agents.news_collector import news_collector
from app.services.cache import cache_manager

async def initialize_system():
    """Initialize system components"""
    print("🔧 Initializing system components...")
    
    try:
        # Initialize cache
        await cache_manager.initialize()
        print("✅ Cache initialized")
        
        return True
    except Exception as e:
        print(f"❌ System initialization failed: {e}")
        return False

async def debug_step_by_step():
    """Debug the pipeline step by step"""
    print("🐛 Debugging pipeline step by step...")
    
    # Create initial state
    state = create_initial_state(
        categories=["technology"],
        max_articles=2,
        user_preferences={}
    )
    state["digest_id"] = "debug_test_001"
    
    print("✅ Initial state created")
    print(f"State keys: {list(state.keys())}")
    
    try:
        # Step 1: Initialize workflow
        print("\n1. Testing orchestrator initialization...")
        state = await orchestrator.initialize_workflow(state)
        print("✅ Orchestrator initialization successful")
        print(f"orchestrator_decisions: {state.get('orchestrator_decisions', 'NOT FOUND')}")
        
        # Step 2: Route to collector
        print("\n2. Testing route to collector...")
        state = await orchestrator.route_to_collector(state)
        print("✅ Route to collector successful")
        
        # Step 3: Collect news
        print("\n3. Testing news collection...")
        state = await news_collector.collect_news(state)
        print(f"✅ News collection successful - got {len(state.get('raw_articles', []))} articles")
        
        # Step 4: Process articles
        print("\n4. Testing article processing...")
        state = await news_collector.process_articles(state)
        print(f"✅ Article processing successful - processed {len(state.get('processed_articles', []))} articles")
        
        print("\n🎉 First steps completed successfully!")
        return state
        
    except Exception as e:
        print(f"❌ Error at step: {e}")
        import traceback
        traceback.print_exc()
        return None

async def debug_full_pipeline():
    """Debug the full pipeline"""
    print("\n🚀 Testing full pipeline...")
    
    from app.core.graph import news_digest_graph
    
    initial_state = create_initial_state(
        categories=["technology"],
        max_articles=2,
        user_preferences={}
    )
    initial_state["digest_id"] = "debug_full_001"
    
    try:
        result = await news_digest_graph.run(initial_state)
        print("✅ Full pipeline completed!")
        print(f"Final newsletter title: {result.get('newsletter_content', {}).get('title', 'No title')}")
        return result
    except Exception as e:
        print(f"❌ Full pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("🔍 Starting debug session...")
    
    async def main():
        # Initialize system first
        if await initialize_system():
            # Test step by step first
            step_result = await debug_step_by_step()
            
            if step_result:
                # If step by step works, test full pipeline
                await debug_full_pipeline()
    
    asyncio.run(main())