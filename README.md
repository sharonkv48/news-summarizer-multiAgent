# Prerequisites
Python 3.11+

Azure OpenAI account with GPT-4 and GPT-3.5 Turbo access

NewsAPI account and API key

Gmail account with App Password (for email features)

#Installation Steps
1. Environment Setup
Clone repository
git clone https://github.com/your-username/news-digest-system.git
cd news-news-summarizer-multiAgent

Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
2. Configuration


Create .env file:

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-key
AZURE_OPENAI_API_VERSION=2024-12-01-preview
AZURE_GPT4_DEPLOYMENT=gpt-4
AZURE_GPT35_DEPLOYMENT=gpt-35-turbo
NEWS_API_KEY=your-newsapi-key
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
EMAIL_FROM_NAME=AI News Digest
MAX_ARTICLES_PER_REQUEST=20
LOG_LEVEL=INFO

# 3. Initialize System
Create required directories
mkdir -p data/cache data/outputs logs

# Test configuration
python test_configuration.py

# Run development server
python run.py
4. Verify Installation
bash
# Test health endpoint
curl http://localhost:8000/health

# Test basic digest generation
curl -X POST "http://localhost:8000/api/v1/digest" \
  -H "Content-Type: application/json" \
  -d '{"categories": ["technology"], "max_articles": 3}'
