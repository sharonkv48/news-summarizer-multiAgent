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
        """Export newsletter as HTML file"""
        try:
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
        """Export newsletter as Markdown file"""
        try:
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
    
    def _generate_html(self, newsletter: Dict[str, Any]) -> str:
        """Generate HTML content from newsletter"""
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
                .metadata {{ background: #e9e9e9; padding: 10px; border-radius: 3px; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{newsletter.get('title', 'News Digest')}</h1>
                <p>{sections.get('header', {}).get('overview', '')}</p>
                <p><strong>Date:</strong> {sections.get('header', {}).get('date', '')}</p>
            </div>
        """
        
        # Add sections
        for section_name, section_content in sections.items():
            if section_name == "header":
                continue
                
            html += f"""
            <div class="section">
                <h2 class="section-title">{section_content.get('title', section_name.title())}</h2>
            """
            
            if section_name == "top_stories":
                for story in section_content.get("stories", []):
                    html += f"""
                    <div class="story">
                        <h3>{story.get('headline', '')}</h3>
                        <p>{story.get('summary', '')}</p>
                        <small>Source: {story.get('original_source', 'Unknown')} | Perspective: {story.get('bias_indicators', {}).get('leaning', 'unknown')}</small>
                    </div>
                    """
            
            elif section_name == "quick_briefs":
                for brief in section_content.get("briefs", []):
                    html += f"""
                    <div class="brief">
                        <strong>{brief.get('headline', '')}</strong>
                        <p>{brief.get('brief', '')}</p>
                        <small>Source: {brief.get('source', 'Unknown')}</small>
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
        </div>
        </body>
        </html>
        """
        
        return html
    
    def _generate_markdown(self, newsletter: Dict[str, Any]) -> str:
        """Generate Markdown content from newsletter"""
        sections = newsletter.get("sections", {})
        metadata = newsletter.get("metadata", {})
        
        markdown = f"# {newsletter.get('title', 'News Digest')}\n\n"
        
        # Header section
        header = sections.get("header", {})
        markdown += f"**Date:** {header.get('date', '')}\n\n"
        markdown += f"{header.get('overview', '')}\n\n"
        
        # Other sections
        for section_name, section_content in sections.items():
            if section_name == "header":
                continue
                
            markdown += f"## {section_content.get('title', section_name.title())}\n\n"
            
            if section_name == "top_stories":
                for story in section_content.get("stories", []):
                    markdown += f"### {story.get('headline', '')}\n\n"
                    markdown += f"{story.get('summary', '')}\n\n"
                    markdown += f"*Source: {story.get('original_source', 'Unknown')} | Perspective: {story.get('bias_indicators', {}).get('leaning', 'unknown')}*\n\n"
            
            elif section_name == "quick_briefs":
                for brief in section_content.get("briefs", []):
                    markdown += f"**{brief.get('headline', '')}**\n"
                    markdown += f"{brief.get('brief', '')}\n"
                    markdown += f"*Source: {brief.get('source', 'Unknown')}*\n\n"
            
            else:
                markdown += f"{section_content.get('content', '')}\n\n"
        
        # Metadata
        markdown += "---\n"
        markdown += f"*Generated: {newsletter.get('generated_at', '')}*\n"
        markdown += f"*Total Articles: {metadata.get('total_articles', 0)}*\n"
        markdown += f"*Reading Time: ~{metadata.get('reading_time', 0)} minutes*\n"
        
        return markdown

# Global exporter instance
newsletter_exporter = NewsletterExporter()