import logging
import sys
import os
from logging.handlers import RotatingFileHandler

def setup_logging(log_level: str = "INFO"):
    """Setup comprehensive logging configuration for Windows compatibility"""
    
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)
    
    # Windows-compatible log format (no emojis)
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        handlers=[
            RotatingFileHandler(
                "logs/news_digest.log",
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5,
                encoding='utf-8'  # Ensure UTF-8 encoding for file
            ),
            # For Windows console, use a handler that handles encoding properly
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set specific levels for noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    
    logger = logging.getLogger("news_digest")
    logger.info("Logging initialized with level: %s", log_level)
    
    return logger

# Global logger instance
logger = setup_logging()