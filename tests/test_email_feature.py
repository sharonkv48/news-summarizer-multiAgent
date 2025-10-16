#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.email_sender import email_sender
from app.core.config import settings

async def test_email_config():
    """Test email configuration"""
    print("🧪 Testing Email Configuration...")
    
    print(f"SMTP Server: {settings.SMTP_SERVER}")
    print(f"SMTP Port: {settings.SMTP_PORT}")
    print(f"Email Username: {settings.EMAIL_USERNAME}")
    print(f"Email From Name: {settings.EMAIL_FROM_NAME}")
    print(f"Max Emails Per Hour: {settings.MAX_EMAILS_PER_HOUR}")
    
    # Test if email is enabled
    is_enabled = email_sender.is_email_enabled()
    print(f"Email Enabled: {'✅ YES' if is_enabled else '❌ NO'}")
    
    if not is_enabled:
        print("⚠️  Email functionality disabled - check EMAIL_USERNAME and EMAIL_PASSWORD in .env")
    
    return is_enabled

async def test_email_service():
    """Test email service functionality"""
    print("\n🧪 Testing Email Service...")
    
    if not email_sender.is_email_enabled():
        print("❌ Email service disabled - skipping test")
        return False
    
    # Test newsletter data (same as before)
    test_newsletter = {
        "title": "Test AI News Digest",
        "sections": {
            "header": {
                "title": "Test Digest", 
                "overview": "This is a test newsletter email.",
                "date": "October 05, 2025"
            },
            "top_stories": {
                "title": "Top Stories",
                "stories": [
                    {
                        "headline": "AI Breakthrough in Healthcare",
                        "summary": "Researchers have developed new AI models that can diagnose diseases with unprecedented accuracy.",
                        "original_source": "Tech Journal"
                    }
                ]
            }
        }
    }
    
    test_email = "test@example.com"  # Replace with actual test email
    
    try:
        success = await email_sender.send_newsletter_email(
            "test_digest_001", 
            test_email, 
            test_newsletter
        )
        
        if success:
            print("✅ Email service test PASSED")
            print("📧 Email queued for delivery")
        else:
            print("❌ Email service test FAILED")
            
        return success
        
    except Exception as e:
        print(f"❌ Email test error: {e}")
        return False

if __name__ == "__main__":
    async def main():
        # Test configuration first
        config_ok = await test_email_config()
        
        # Only test sending if configuration is ok
        if config_ok:
            # Uncomment to test actual email sending
            # await test_email_service()
            print("\n📧 Email configuration is ready! Uncomment test_email_service() to test sending.")
        else:
            print("\n❌ Please configure EMAIL_USERNAME and EMAIL_PASSWORD in .env file")
    
    asyncio.run(main())