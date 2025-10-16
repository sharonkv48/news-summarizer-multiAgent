#!/usr/bin/env python3
import asyncio
import sys
import os
import logging

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.state import create_initial_state
from app.agents.pattern_analyst import pattern_analyst
from app.agents.context_interpreter import context_interpreter
from app.agents.voice_agent import voice_agent
from app.services.cache import cache_manager

async def debug_pattern_analyst():
    """Debug pattern analyst specifically"""
    print("🔍 Debugging Pattern Analyst...")
    
    # Create test state with real summaries
    state = create_initial_state(
        categories=["business"],
        max_articles=5,
        user_preferences={}
    )
    
    # Add some test summaries
    state["summaries"] = [
        {
            "article_id": "test1",
            "article_title": "Global Markets React to Economic Data",
            "summary": "Stock markets worldwide showed mixed reactions to latest economic indicators. Asian markets gained while European indices declined slightly.",
            "source": "Reuters"
        },
        {
            "article_id": "test2", 
            "article_title": "Tech Companies Report Strong Earnings",
            "summary": "Major technology firms reported better-than-expected quarterly results, driving sector optimism despite broader market concerns.",
            "source": "Bloomberg"
        },
        {
            "article_id": "test3",
            "article_title": "Central Banks Consider Policy Changes",
            "summary": "Global central banks are evaluating monetary policy adjustments in response to changing inflation trends and economic growth patterns.",
            "source": "Financial Times"
        }
    ]
    
    try:
        result = await pattern_analyst.analyze_patterns(state)
        insights = result.get("pattern_analysis", {}).get("cross_story_insights", [])
        
        print(f"✅ Pattern Analyst generated {len(insights)} insights")
        for i, insight in enumerate(insights):
            print(f"  {i+1}. {insight.get('title', 'No title')}")
            
        return len(insights) > 0
        
    except Exception as e:
        print(f"❌ Pattern Analyst failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def debug_context_interpreter():
    """Debug context interpreter performance"""
    print("\n📚 Debugging Context Interpreter...")
    
    state = create_initial_state(
        categories=["business"], 
        max_articles=3,
        user_preferences={}
    )
    
    state["summaries"] = [
        {
            "article_id": "test1",
            "article_title": "Test Business Story",
            "summary": "Companies are adapting to new market conditions with strategic changes.",
            "source": "Test Source"
        }
    ]
    
    try:
        import time
        start_time = time.time()
        
        result = await context_interpreter.interpret_context(state)
        
        duration = time.time() - start_time
        print(f"✅ Context Interpreter completed in {duration:.1f}s")
        
        historical = result.get("context_interpretation", {}).get("historical_context", {})
        significance = result.get("context_interpretation", {}).get("significance_explanations", {})
        
        print(f"  Historical contexts: {len(historical)}")
        print(f"  Significance explanations: {len(significance)}")
        
        return duration < 30.0  # Should complete in under 30 seconds
        
    except Exception as e:
        print(f"❌ Context Interpreter failed: {e}")
        return False

async def debug_voice_agent():
    """Debug voice agent performance"""
    print("\n🎭 Debugging Voice Agent...")
    
    state = create_initial_state(
        categories=["business"],
        max_articles=2, 
        user_preferences={}
    )
    
    state["summaries"] = [
        {
            "article_id": "test1",
            "article_title": "Test Voice Story",
            "summary": "This is a test story to check voice enhancement functionality.",
            "source": "Test Source"
        }
    ]
    
    try:
        import time
        start_time = time.time()
        
        result = await voice_agent.enhance_voice(state)
        
        duration = time.time() - start_time
        print(f"✅ Voice Agent completed in {duration:.1f}s")
        
        enhancements = result.get("voice_enhancement", {}).get("content_enhancements", {})
        print(f"  Content enhancements: {len(enhancements)}")
        
        return duration < 20.0  # Should complete in under 20 seconds
        
    except Exception as e:
        print(f"❌ Voice Agent failed: {e}")
        return False

async def main():
    """Run all debug tests"""
    print("🚀 Starting Editorial Agents Debug...")
    
    # Initialize cache
    await cache_manager.initialize()
    
    # Test each agent
    pattern_ok = await debug_pattern_analyst()
    context_ok = await debug_context_interpreter() 
    voice_ok = await debug_voice_agent()
    
    print(f"\n🎯 Debug Summary:")
    print(f"  Pattern Analyst: {'✅' if pattern_ok else '❌'}")
    print(f"  Context Interpreter: {'✅' if context_ok else '❌'}")
    print(f"  Voice Agent: {'✅' if voice_ok else '❌'}")
    
    if not all([pattern_ok, context_ok, voice_ok]):
        print(f"\n🔧 Some agents need fixes. The enhanced newsletter will use fallback content.")
    else:
        print(f"\n🎉 All agents working correctly!")

if __name__ == "__main__":
    asyncio.run(main())