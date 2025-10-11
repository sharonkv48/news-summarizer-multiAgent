#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.state import create_initial_state
from app.core.graph import news_digest_graph
from app.services.cache import cache_manager

async def test_fixed_enhanced_pipeline():
    """Test the FIXED enhanced pipeline"""
    print("🧪 Testing FIXED Enhanced Pipeline...")
    
    # Initialize system
    await cache_manager.initialize()
    
    # Create initial state with enhanced preferences
    initial_state = create_initial_state(
        categories=["technology", "business"],
        max_articles=5,
        user_preferences={
            "voice_profile": "informed_analyst", 
            "newsletter_template": "analytical"
        }
    )
    initial_state["digest_id"] = "fixed_enhanced_test_001"
    
    try:
        result = await news_digest_graph.run(initial_state)
        
        print("🎉 FIXED ENHANCED PIPELINE COMPLETED!")
        print("=" * 60)
        
        # Get the enhanced newsletter
        newsletter = result.get('enhanced_newsletter_content', {})
        
        if newsletter:
            print(f"📰 Newsletter Title: {newsletter.get('title')}")
            print(f"📋 Template: {newsletter.get('template')}")
            
            sections = newsletter.get('sections', {})
            print(f"\n📊 Sections Generated: {len(sections)}")
            
            for section_name, section in sections.items():
                print(f"\n{'='*50}")
                print(f"🎯 SECTION: {section_name.upper()}")
                print(f"{'='*50}")
                
                if section_name == 'executive_insight':
                    content = section.get('content', '')
                    print(f"Content Length: {len(content)} characters")
                    if content:
                        print(f"Preview: {content[:200]}...")
                
                elif section_name == 'trend_watch':
                    trends = section.get('trends', [])
                    print(f"Trends Found: {len(trends)}")
                    for trend in trends[:2]:
                        print(f"  • {trend.get('trend', '')[:80]}...")
                
                elif section_name == 'deep_context':
                    contexts = section.get('article_contexts', []) + section.get('pattern_contexts', [])
                    print(f"Contexts: {len(contexts)}")
                    for ctx in contexts[:2]:
                        if 'article_title' in ctx:
                            print(f"  • Article: {ctx.get('article_title', '')[:60]}...")
                        else:
                            print(f"  • Pattern: {ctx.get('pattern_description', '')[:60]}...")
                
                elif section_name == 'enhanced_stories':
                    stories = section.get('stories', [])
                    print(f"Stories: {len(stories)}")
                    for story in stories[:2]:
                        print(f"  • {story.get('headline', '')[:70]}...")
                
                elif section_name == 'key_takeaways':
                    takeaways = section.get('takeaways', [])
                    print(f"Takeaways: {len(takeaways)}")
                    for takeaway in takeaways[:3]:
                        print(f"  • {takeaway[:80]}...")
        
        # Show enhancements
        enhancements = newsletter.get('enhancements', {})
        if enhancements:
            print(f"\n✨ ENHANCEMENTS:")
            for key, value in enhancements.items():
                print(f"   {key}: {value}")
        
        return result
        
    except Exception as e:
        print(f"❌ Fixed enhanced pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_fixed_enhanced_pipeline())