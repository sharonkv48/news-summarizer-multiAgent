# File storage
import logging
import json
import aiofiles
import os
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from ..utils.logger import logger

class NewsletterExporter:
    """Service for exporting newsletters to various formats"""
    
    def __init__(self):
        self.output_dir = "data/outputs"
        self.ensure_output_dir()
    
    def ensure_output_dir(self):
        """Ensure output directory exists"""
        os.makedirs(self.output_dir, exist_ok=True)
    
    async def export_newsletter_json(self, newsletter: Dict[str, Any], digest_id: str) -> str:
        """Export newsletter as JSON file"""
        try:
            filename = f"{digest_id}_newsletter.json"
            filepath = os.path.join(self.output_dir, filename)
            
            async with aiofiles.open(filepath, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(newsletter, indent=2, ensure_ascii=False))
            
            logger.info(f"📄 Exported newsletter JSON: {filename}")
            return filepath
            
        except Exception as e:
            logger.error(f"JSON export failed: {str(e)}")
            raise
    
    async def export_newsletter_html(self, newsletter: Dict[str, Any], digest_id: str) -> str:
        """Export newsletter as HTML file with better error handling"""
        try:
            # ✅ FIX: Clean the newsletter data first
            newsletter = self._clean_export_data(newsletter)
            
            html_content = self._generate_html(newsletter)
            filename = f"{digest_id}_newsletter.html"
            filepath = os.path.join(self.output_dir, filename)
            
            async with aiofiles.open(filepath, 'w', encoding='utf-8') as f:
                await f.write(html_content)
            
            logger.info(f"📄 Exported newsletter HTML: {filename}")
            return filepath
            
        except Exception as e:
            logger.error(f"HTML export failed: {str(e)}")
            raise
    
    async def export_newsletter_markdown(self, newsletter: Dict[str, Any], digest_id: str) -> str:
        """Export newsletter as Markdown file with better error handling"""
        try:
            # ✅ FIX: Clean the newsletter data first
            newsletter = self._clean_export_data(newsletter)
            
            markdown_content = self._generate_markdown(newsletter)
            filename = f"{digest_id}_newsletter.md"
            filepath = os.path.join(self.output_dir, filename)
            
            async with aiofiles.open(filepath, 'w', encoding='utf-8') as f:
                await f.write(markdown_content)
            
            logger.info(f"📄 Exported newsletter Markdown: {filename}")
            return filepath
            
        except Exception as e:
            logger.error(f"Markdown export failed: {str(e)}")
            raise
    
    def _clean_export_data(self, data: Any) -> Any:
        """Clean data for export by removing non-serializable items"""
        try:
            if isinstance(data, dict):
                return {k: self._clean_export_data(v) for k, v in data.items() 
                       if not isinstance(v, (dict, list)) or self._is_serializable(v)}
            elif isinstance(data, list):
                return [self._clean_export_data(item) for item in data 
                       if self._is_serializable(item)]
            else:
                return data
        except:
            return str(data)
    
    def _is_serializable(self, obj: Any) -> bool:
        """Check if object is serializable"""
        try:
            import json
            json.dumps(obj)
            return True
        except:
            return False
    
    def _generate_html(self, newsletter: Dict[str, Any]) -> str:
        """Generate HTML content from newsletter WITH SOURCE LINKS"""
        sections = newsletter.get("sections", {})
        metadata = newsletter.get("metadata", {})
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{newsletter.get('title', 'News Digest')}</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 20px; }}
                .header {{ background: #f4f4f4; padding: 20px; border-radius: 5px; margin-bottom: 20px; }}
                .section {{ margin-bottom: 30px; }}
                .section-title {{ color: #333; border-bottom: 2px solid #007cba; padding-bottom: 5px; }}
                .story {{ background: white; padding: 15px; margin: 10px 0; border-left: 4px solid #007cba; }}
                .brief {{ background: #f9f9f9; padding: 10px; margin: 5px 0; border-radius: 3px; }}
                .source-link {{ color: #007cba; text-decoration: none; font-size: 0.9em; margin-left: 10px; }}
                .source-link:hover {{ text-decoration: underline; }}
                .metadata {{ background: #e9e9e9; padding: 10px; border-radius: 3px; font-size: 0.9em; }}
                .read-more {{ margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{newsletter.get('title', 'News Digest')}</h1>
                <p>{sections.get('header', {}).get('overview', '')}</p>
                <p><strong>Date:</strong> {sections.get('header', {}).get('date', '')}</p>
            </div>
        """
        
        # Add sections with SOURCE LINKS
        for section_name, section_content in sections.items():
            if section_name == "header":
                continue
                
            html += f"""
            <div class="section">
                <h2 class="section-title">{section_content.get('title', section_name.title())}</h2>
            """
            
            if section_name == "top_stories":
                for story in section_content.get("stories", []):
                    source_url = story.get('source_url', '')
                    source_link = f'<a href="{source_url}" class="source-link" target="_blank">📖 Read full article</a>' if source_url else '<span class="source-link">🔗 Source link unavailable</span>'
                    
                    html += f"""
                    <div class="story">
                        <h3>{story.get('headline', '')}</h3>
                        <p>{story.get('summary', '')}</p>
                        <div class="read-more">
                            <small>
                                <strong>Source:</strong> {story.get('original_source', 'Unknown')} | 
                                <strong>Perspective:</strong> {story.get('bias_indicators', {{}}).get('leaning', 'unknown')} | 
                                <strong>Sentiment:</strong> {story.get('bias_indicators', {{}}).get('sentiment', 'neutral')}
                                <br>
                                {source_link}
                            </small>
                        </div>
                    </div>
                    """
            
            elif section_name == "quick_briefs":
                for brief in section_content.get("briefs", []):
                    source_url = brief.get('source_url', '')
                    source_link = f'<a href="{source_url}" class="source-link" target="_blank">📖 Read more</a>' if source_url else '<span class="source-link">🔗 Source link unavailable</span>'
                    
                    html += f"""
                    <div class="brief">
                        <strong>{brief.get('headline', '')}</strong>
                        <p>{brief.get('brief', '')}</p>
                        <small>
                            <strong>Source:</strong> {brief.get('source', 'Unknown')}
                            {source_link}
                        </small>
                    </div>
                    """
            
            else:
                html += f"<p>{section_content.get('content', '')}</p>"
            
            html += "</div>"
        
        # Add metadata
        html += f"""
        <div class="metadata">
            <p><strong>Generated:</strong> {newsletter.get('generated_at', '')}</p>
            <p><strong>Total Articles:</strong> {metadata.get('total_articles', 0)}</p>
            <p><strong>Reading Time:</strong> {metadata.get('reading_time', 0)} minutes</p>
            <p><strong>Note:</strong> Click "Read full article" links to access original source content</p>
        </div>
        </body>
        </html>
        """
        
        return html
    
    def _generate_markdown(self, newsletter: Dict[str, Any]) -> str:
        """Generate Markdown content from newsletter WITH SOURCE LINKS"""
        sections = newsletter.get("sections", {})
        metadata = newsletter.get("metadata", {})
        
        markdown = f"# {newsletter.get('title', 'News Digest')}\n\n"
        
        # Header section
        header = sections.get("header", {})
        markdown += f"**Date:** {header.get('date', '')}\n\n"
        markdown += f"{header.get('overview', '')}\n\n"
        
        # Other sections with SOURCE LINKS
        for section_name, section_content in sections.items():
            if section_name == "header":
                continue
                
            markdown += f"## {section_content.get('title', section_name.title())}\n\n"
            
            if section_name == "top_stories":
                for story in section_content.get("stories", []):
                    source_url = story.get('source_url', '')
                    source_link = f"[Read full article]({source_url})" if source_url else "*Source link unavailable*"
                    
                    markdown += f"### {story.get('headline', '')}\n\n"
                    markdown += f"{story.get('summary', '')}\n\n"
                    markdown += f"*Source: {story.get('original_source', 'Unknown')} | "
                    markdown += f"Perspective: {story.get('bias_indicators', {}).get('leaning', 'unknown')} | "
                    markdown += f"Sentiment: {story.get('bias_indicators', {}).get('sentiment', 'neutral')}*\n"
                    markdown += f"*{source_link}*\n\n"
            
            elif section_name == "quick_briefs":
                for brief in section_content.get("briefs", []):
                    source_url = brief.get('source_url', '')
                    source_link = f"[Read more]({source_url})" if source_url else "*Source link unavailable*"
                    
                    markdown += f"**{brief.get('headline', '')}**\n"
                    markdown += f"{brief.get('brief', '')}\n"
                    markdown += f"*Source: {brief.get('source', 'Unknown')} | {source_link}*\n\n"
            
            else:
                markdown += f"{section_content.get('content', '')}\n\n"
        
        # Metadata
        markdown += "---\n"
        markdown += f"*Generated: {newsletter.get('generated_at', '')}*\n"
        markdown += f"*Total Articles: {metadata.get('total_articles', 0)}*\n"
        markdown += f"*Reading Time: ~{metadata.get('reading_time', 0)} minutes*\n"
        markdown += f"*Click links to access original source content*\n"
        
        return markdown

# Global exporter instance
newsletter_exporter = NewsletterExporter()