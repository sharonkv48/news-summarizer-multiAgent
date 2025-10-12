import logging
import smtplib
import asyncio
import markdown
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import Optional, Dict, Any
from datetime import datetime
import json
import os

from ..core.config import settings  # UPDATED: Use centralized config
from ..utils.logger import logger

class EmailSender:
    """Email service for sending newsletters via SMTP"""
    
    def __init__(self):
        # UPDATED: Get configuration from centralized settings
        self.smtp_server = settings.SMTP_SERVER
        self.smtp_port = settings.SMTP_PORT
        self.email_username = settings.EMAIL_USERNAME
        self.email_password = settings.EMAIL_PASSWORD
        self.email_from_name = settings.EMAIL_FROM_NAME
        
        # Rate limiting
        self.sent_emails = 0
        self.rate_limit_reset = datetime.now()
        self.max_emails_per_hour = settings.MAX_EMAILS_PER_HOUR  # UPDATED
    
    async def send_newsletter_email(self, digest_id: str, email: str, newsletter_data: Dict[str, Any]) -> bool:
        """Send newsletter to email address"""
        try:
            # Check if email is enabled
            if not self.is_email_enabled():
                logger.warning("Email functionality disabled - missing configuration")
                return False
            
            # Check rate limit
            if not self._check_rate_limit():
                logger.warning(f"Rate limit exceeded for email sending to {email}")
                return False
            
            # Create email content
            subject = self._generate_subject(newsletter_data)
            html_content = self._generate_html_email(newsletter_data)
            text_content = self._generate_text_email(newsletter_data)
            
            # Send email
            success = await self._send_email_async(email, subject, html_content, text_content)
            
            if success:
                logger.info(f"✅ Newsletter email sent to {email} for digest {digest_id}")
                self.sent_emails += 1
            else:
                logger.error(f"❌ Failed to send email to {email}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Email sending failed for {email}: {str(e)}")
            return False
    
    def is_email_enabled(self) -> bool:
        """Check if email functionality is properly configured"""
        return bool(self.email_username and self.email_password)
    
    async def _send_email_async(self, to_email: str, subject: str, html_content: str, text_content: str) -> bool:
        """Send email asynchronously"""
        try:
            # Run SMTP operations in thread pool
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None, 
                self._send_email_sync, 
                to_email, subject, html_content, text_content
            )
        except Exception as e:
            logger.error(f"Async email sending failed: {str(e)}")
            return False
    
    def _send_email_sync(self, to_email: str, subject: str, html_content: str, text_content: str) -> bool:
        """Synchronous email sending with SMTP"""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.email_from_name} <{self.email_username}>"
            msg['To'] = to_email
            
            # Add text and HTML parts
            part1 = MIMEText(text_content, 'plain')
            part2 = MIMEText(html_content, 'html')
            
            msg.attach(part1)
            msg.attach(part2)
            
            # Connect to SMTP server and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()  # Secure connection
                server.login(self.email_username, self.email_password)
                server.send_message(msg)
            
            return True
            
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Email sending error: {str(e)}")
            return False
    
    def _generate_subject(self, newsletter_data: Dict[str, Any]) -> str:
        """Generate email subject"""
        title = newsletter_data.get('title', 'Your News Digest')
        date = datetime.now().strftime('%B %d, %Y')
        return f"{title} - {date}"
    
    def _format_markdown_to_html(self, content: str) -> str:
        """Convert markdown content to HTML with custom styling"""
        if not content:
            return ""
        
        # Convert markdown to HTML using the markdown library
        html_content = markdown.markdown(
            content,
            extensions=[
                'extra',  # Support for tables, fenced code blocks, etc.
                'nl2br',  # Convert newlines to <br>
                'sane_lists'  # Better list handling
            ]
        )
        
        # Add custom styling to the generated HTML
        # Replace h2 tags with styled versions
        html_content = html_content.replace('<h2>', '<h2 style="color: #2c3e50; margin-top: 25px; margin-bottom: 15px; font-size: 20px; border-bottom: 2px solid #ecf0f1; padding-bottom: 8px;">')
        html_content = html_content.replace('<h3>', '<h3 style="color: #34495e; margin-top: 20px; margin-bottom: 12px; font-size: 18px;">')
        html_content = html_content.replace('<h4>', '<h4 style="color: #34495e; margin-top: 15px; margin-bottom: 10px; font-size: 16px;">')
        
        # Style paragraphs
        html_content = html_content.replace('<p>', '<p style="margin: 12px 0; line-height: 1.7; color: #333;">')
        
        # Style lists
        html_content = html_content.replace('<ul>', '<ul style="margin: 10px 0 10px 20px; line-height: 1.8;">')
        html_content = html_content.replace('<ol>', '<ol style="margin: 10px 0 10px 20px; line-height: 1.8;">')
        html_content = html_content.replace('<li>', '<li style="margin: 5px 0;">')
        
        # Style strong/bold text
        html_content = html_content.replace('<strong>', '<strong style="color: #2c3e50; font-weight: 600;">')
        
        # Style em/italic text
        html_content = html_content.replace('<em>', '<em style="color: #555;">')
        
        return html_content
    
    def _generate_html_email(self, newsletter_data: Dict[str, Any]) -> str:
        """Generate professional HTML email content"""
        title = newsletter_data.get('title', 'AI News Digest')
        date = datetime.now().strftime('%B %d, %Y')
        sections = newsletter_data.get('sections', {})
        
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #f9f9f9;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px;
                    border-radius: 10px;
                    text-align: center;
                    margin-bottom: 30px;
                }}
                .header h1 {{
                    margin: 0;
                    font-size: 28px;
                    font-weight: 300;
                }}
                .header .date {{
                    opacity: 0.9;
                    font-size: 14px;
                    margin-top: 10px;
                }}
                .section {{
                    background: white;
                    padding: 25px;
                    margin-bottom: 20px;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    border-left: 4px solid #667eea;
                }}
                .section-title {{
                    color: #2c3e50;
                    border-bottom: 2px solid #ecf0f1;
                    padding-bottom: 10px;
                    margin-top: 0;
                    font-size: 20px;
                }}
                .story {{
                    margin-bottom: 20px;
                    padding-bottom: 20px;
                    border-bottom: 1px solid #ecf0f1;
                }}
                .story:last-child {{
                    border-bottom: none;
                    margin-bottom: 0;
                }}
                .story-headline {{
                    font-size: 18px;
                    font-weight: 600;
                    color: #2c3e50;
                    margin-bottom: 8px;
                }}
                .story-summary {{
                    color: #555;
                    line-height: 1.6;
                }}
                .story-meta {{
                    font-size: 12px;
                    color: #7f8c8d;
                    margin-top: 8px;
                }}
                .insight {{
                    background: #e8f4fd;
                    padding: 20px;
                    border-radius: 6px;
                    margin: 15px 0;
                    border-left: 4px solid #3498db;
                }}
                .footer {{
                    text-align: center;
                    padding: 20px;
                    color: #7f8c8d;
                    font-size: 12px;
                    border-top: 1px solid #ecf0f1;
                    margin-top: 30px;
                }}
                .unsubscribe {{
                    color: #95a5a6;
                    text-decoration: none;
                }}
                @media (max-width: 600px) {{
                    body {{
                        padding: 10px;
                    }}
                    .section {{
                        padding: 15px;
                    }}
                    .header h1 {{
                        font-size: 24px;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{title}</h1>
                <div class="date">{date}</div>
            </div>
        """
        
        # Add sections content
        for section_name, section in sections.items():
            if section_name == 'header':
                continue
                
            section_title = section.get('title', section_name.replace('_', ' ').title())
            html_template += f"""
            <div class="section">
                <h2 class="section-title">{section_title}</h2>
            """
            
            if section_name == 'top_stories' and section.get('stories'):
                for story in section['stories']:
                    html_template += f"""
                    <div class="story">
                        <div class="story-headline">{story.get('headline', '')}</div>
                        <div class="story-summary">{story.get('summary', '')}</div>
                        <div class="story-meta">Source: {story.get('original_source', 'Various')}</div>
                    </div>
                    """
            
            elif section_name == 'quick_briefs' and section.get('briefs'):
                for brief in section['briefs']:
                    html_template += f"""
                    <div class="story">
                        <div class="story-headline">{brief.get('headline', '')}</div>
                        <div class="story-summary">{brief.get('brief', '')}</div>
                        <div class="story-meta">Source: {brief.get('source', 'Various')}</div>
                    </div>
                    """
            
            elif section_name in ['executive_insight', 'analysis_insights', 'enhanced_analysis'] and section.get('content'):
                # Convert markdown content to formatted HTML
                formatted_content = self._format_markdown_to_html(section['content'])
                html_template += f"""
                <div class="insight">
                    {formatted_content}
                </div>
                """
            
            elif section.get('content'):
                # For other sections, also apply markdown formatting
                formatted_content = self._format_markdown_to_html(section['content'])
                html_template += f"<div>{formatted_content}</div>"
            
            html_template += "</div>"
        
        # Add footer
        html_template += """
            <div class="footer">
                <p>This newsletter was generated by AI News Digest</p>
                <p>
                    <a href="#" class="unsubscribe">Unsubscribe</a> | 
                    <a href="#" class="unsubscribe">Preferences</a>
                </p>
                <p>&copy; 2024 AI News Digest. All rights reserved.</p>
            </div>
        </body>
        </html>
        """
        
        return html_template
    
    def _generate_text_email(self, newsletter_data: Dict[str, Any]) -> str:
        """Generate plain text email content"""
        title = newsletter_data.get('title', 'AI News Digest')
        date = datetime.now().strftime('%B %d, %Y')
        sections = newsletter_data.get('sections', {})
        
        text_content = f"""
        {title}
        {date}
        {'=' * 50}

        """
        
        for section_name, section in sections.items():
            if section_name == 'header':
                continue
                
            section_title = section.get('title', section_name.replace('_', ' ').title())
            text_content += f"\n{section_title}\n{'-' * len(section_title)}\n\n"
            
            if section_name == 'top_stories' and section.get('stories'):
                for i, story in enumerate(section['stories'], 1):
                    text_content += f"{i}. {story.get('headline', '')}\n"
                    text_content += f"   {story.get('summary', '')}\n"
                    text_content += f"   Source: {story.get('original_source', 'Various')}\n\n"
            
            elif section_name == 'quick_briefs' and section.get('briefs'):
                for brief in section['briefs']:
                    text_content += f"• {brief.get('headline', '')}\n"
                    text_content += f"  {brief.get('brief', '')}\n"
                    text_content += f"  Source: {brief.get('source', 'Various')}\n\n"
            
            elif section.get('content'):
                text_content += f"{section['content']}\n\n"
        
        text_content += """
        ========================================
        AI News Digest
        This newsletter was generated automatically.
        """
        
        return text_content
    
    def _validate_config(self) -> bool:
        """Validate email configuration"""
        if not all([self.email_username, self.email_password]):
            logger.error("Email credentials not configured")
            return False
        return True
    
    def _check_rate_limit(self) -> bool:
        """Check and enforce rate limiting"""
        now = datetime.now()
        
        # Reset counter if hour has passed
        if (now - self.rate_limit_reset).total_seconds() > 3600:
            self.sent_emails = 0
            self.rate_limit_reset = now
        
        # Check if under limit
        if self.sent_emails >= self.max_emails_per_hour:  # UPDATED: Use config value
            logger.warning(f"Rate limit exceeded: {self.sent_emails}/{self.max_emails_per_hour} emails this hour")
            return False
        
        return True

# Global email sender instance
email_sender = EmailSender()