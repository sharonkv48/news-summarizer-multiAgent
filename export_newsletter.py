#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.cache import cache_manager
from app.services.storage import newsletter_exporter

async def export_latest_newsletter():
    """Export the latest newsletter to files"""
    print("📤 Exporting Latest Newsletter")
    
    await cache_manager.initialize()
    
    try:
        # Get the most recent digest
        index_path = "data/cache/index.json"
        if os.path.exists(index_path):
            import json
            with open(index_path, 'r') as f:
                index_data = json.load(f)
                if 'digests' in index_data.get('cache_entries', {}):
                    digest_keys = list(index_data['cache_entries']['digests'].keys())
                    if digest_keys:
                        latest_key = digest_keys[-1]
                        
                        digest_data = await cache_manager.get("digests", latest_key)
                        if digest_data:
                            newsletter = digest_data.get('newsletter_content', {})
                            
                            if newsletter:
                                # Export to multiple formats
                                json_path = await newsletter_exporter.export_newsletter_json(newsletter, latest_key)
                                html_path = await newsletter_exporter.export_newsletter_html(newsletter, latest_key)
                                md_path = await newsletter_exporter.export_newsletter_markdown(newsletter, latest_key)
                                
                                print("✅ Newsletter exported to:")
                                print(f"   📄 JSON: {json_path}")
                                print(f"   🌐 HTML: {html_path}") 
                                print(f"   📝 Markdown: {md_path}")
                                
                                # Tell user how to view
                                print(f"\n👀 To view the HTML newsletter:")
                                print(f"   Open this file in your browser: {html_path}")
                                return
        
        print("❌ No newsletter found to export")
        
    except Exception as e:
        print(f"❌ Export failed: {e}")

if __name__ == "__main__":
    asyncio.run(export_latest_newsletter())