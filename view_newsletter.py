#!/usr/bin/env python3
import asyncio
import sys
import os
import json
from datetime import datetime

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def find_latest_newsletter():
    """Find and display the latest newsletter from output files"""
    print("🔍 Finding Latest Newsletter")
    print("=" * 50)
    
    output_dir = "data/outputs"
    
    if not os.path.exists(output_dir):
        print(f"❌ Output directory not found: {output_dir}")
        return None
    
    # Find all newsletter files
    newsletter_files = []
    for filename in os.listdir(output_dir):
        if filename.endswith('_newsletter.json'):
            newsletter_files.append(filename)
    
    if not newsletter_files:
        print("❌ No newsletter files found in data/outputs/")
        print("📁 Files in outputs directory:")
        for f in os.listdir(output_dir):
            print(f"   - {f}")
        return None
    
    # Sort by modification time (newest first)
    newsletter_files.sort(key=lambda x: os.path.getmtime(os.path.join(output_dir, x)), reverse=True)
    latest_file = newsletter_files[0]
    latest_path = os.path.join(output_dir, latest_file)
    
    print(f"📄 Latest newsletter file: {latest_file}")
    print(f"📁 Path: {latest_path}")
    
    try:
        with open(latest_path, 'r', encoding='utf-8') as f:
            newsletter = json.load(f)
        
        return newsletter, latest_file
    except Exception as e:
        print(f"❌ Failed to read newsletter file: {e}")
        return None

def display_newsletter(newsletter, filename):
    """Display the newsletter in a readable format"""
    print(f"\n🎉 DISPLAYING NEWSLETTER: {filename}")
    print("=" * 60)
    
    # Basic info
    print(f"🎯 TITLE: {newsletter.get('title', 'No Title')}")
    print(f"📊 Template: {newsletter.get('template', 'unknown')}")
    print(f"⏰ Generated: {newsletter.get('generated_at', 'unknown')}")
    
    sections = newsletter.get('sections', {})
    
    # Header Section
    if 'header' in sections:
        header = sections['header']
        print(f"\n📋 HEADER")
        print("-" * 40)
        print(f"Title: {header.get('title', '')}")
        print(f"Overview: {header.get('overview', '')}")
        print(f"Date: {header.get('date', '')}")
        if header.get('article_count'):
            print(f"Articles: {header.get('article_count')}")
        if header.get('top_topics'):
            print(f"Topics: {', '.join(header.get('top_topics', []))}")
    
    # Top Stories Section
    if 'top_stories' in sections:
        top_stories = sections['top_stories']
        stories = top_stories.get('stories', [])
        print(f"\n📰 TOP STORIES ({len(stories)} articles)")
        print("-" * 40)
        
        for i, story in enumerate(stories, 1):
            print(f"\n{i}. {story.get('headline', 'No headline')}")
            print(f"   Summary: {story.get('summary', 'No summary')}")
            print(f"   Source: {story.get('original_source', 'Unknown')}")
            
            bias = story.get('bias_indicators', {})
            if bias:
                print(f"   📊 Bias Analysis:")
                print(f"      - Political Leaning: {bias.get('leaning', 'unknown')}")
                print(f"      - Sentiment: {bias.get('sentiment', 'unknown')}")
                print(f"      - Factuality: {bias.get('factuality', 0.5)}")
            
            perspective = story.get('perspective_note', '')
            if perspective:
                print(f"   👁️ Perspective: {perspective}")
    
    # Quick Briefs Section
    if 'quick_briefs' in sections:
        quick_briefs = sections['quick_briefs']
        briefs = quick_briefs.get('briefs', [])
        print(f"\n⚡ QUICK BRIEFS ({len(briefs)} items)")
        print("-" * 40)
        
        for i, brief in enumerate(briefs, 1):
            print(f"{i}. {brief.get('headline', 'No headline')}")
            print(f"   {brief.get('brief', 'No brief')}")
            print(f"   Source: {brief.get('source', 'Unknown')}")
    
    # Analysis Section
    if 'analysis_insights' in sections:
        analysis = sections['analysis_insights']
        print(f"\n🔍 ANALYSIS & INSIGHTS")
        print("-" * 40)
        print(f"{analysis.get('content', 'No analysis content')}")
        
        takeaways = analysis.get('key_takeaways', [])
        if takeaways:
            print(f"\n💡 KEY TAKEAWAYS:")
            for takeaway in takeaways:
                print(f"   • {takeaway}")
    
    # Metadata
    metadata = newsletter.get('metadata', {})
    print(f"\n📊 NEWSLETTER METADATA")
    print("-" * 40)
    print(f"   Total Articles: {metadata.get('total_articles', 0)}")
    print(f"   Articles Analyzed: {metadata.get('articles_analyzed', 0)}")
    print(f"   Reading Time: {metadata.get('reading_time', 0)} minutes")
    
    perspective_balance = metadata.get('perspective_balance', {})
    if perspective_balance:
        print(f"   Perspective Balance:")
        for perspective, percentage in perspective_balance.items():
            print(f"      - {perspective}: {percentage}%")

async def main():
    """Main function to find and display newsletter"""
    result = await find_latest_newsletter()
    
    if result:
        newsletter, filename = result
        display_newsletter(newsletter, filename)
        
        # Also show where the file is located
        print(f"\n📍 Newsletter saved at: data/outputs/{filename}")
        print("💡 You can also open the HTML version in your browser!")
    else:
        print("\n❌ No newsletter found. Let's check if the pipeline is saving outputs...")
        check_output_files()

def check_output_files():
    """Check what files exist in outputs directory"""
    output_dir = "data/outputs"
    if os.path.exists(output_dir):
        print(f"\n📁 Files in {output_dir}:")
        files = os.listdir(output_dir)
        if files:
            for f in files:
                full_path = os.path.join(output_dir, f)
                mod_time = datetime.fromtimestamp(os.path.getmtime(full_path))
                print(f"   - {f} (modified: {mod_time})")
        else:
            print("   (empty directory)")
    else:
        print(f"❌ Directory {output_dir} does not exist")

if __name__ == "__main__":
    asyncio.run(main())