#!/usr/bin/env python3
import asyncio
import sys
import os

# Add app to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.clients import azure_clients
from app.core.config import settings

async def test_azure_client():
    """Test Azure OpenAI client directly"""
    print("🧪 Testing Azure OpenAI client directly...")
    
    try:
        # Test GPT-3.5 Turbo
        print("1. Testing GPT-3.5 Turbo...")
        response = await azure_clients.create_chat_completion(
            client_type="gpt35",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say 'Hello World' in 5 words or less."}
            ],
            model_deployment=settings.AZURE_GPT35_DEPLOYMENT,
            max_tokens=20,
            temperature=0.1
        )
        
        print(f"✅ GPT-3.5 Response: {response}")
        print(f"   Type: {type(response)}")
        
        # Test GPT-4
        print("\n2. Testing GPT-4...")
        response_gpt4 = await azure_clients.create_chat_completion(
            client_type="gpt4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say 'Hello World' in 5 words or less."}
            ],
            model_deployment=settings.AZURE_GPT4_DEPLOYMENT,
            max_tokens=20,
            temperature=0.1
        )
        
        print(f"✅ GPT-4 Response: {response_gpt4}")
        print(f"   Type: {type(response_gpt4)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Azure client test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_summarizer_directly():
    """Test summarizer directly"""
    print("\n🧪 Testing summarizer directly...")
    
    from app.agents.summarizer import summarizer
    
    test_article = {
        "id": "test_001",
        "title": "Test Article About Technology",
        "content": "Artificial intelligence is transforming many industries. Companies are adopting AI to improve efficiency and create new products. The technology shows great promise for the future."
    }
    
    try:
        summary = await summarizer._generate_single_summary(
            test_article, 
            {"max_tokens": 100, "temperature": 0.3, "prompt_template": "standard"}
        )
        
        if summary:
            print(f"✅ Summary generated: {summary.get('summary', 'No summary')}")
        else:
            print("❌ No summary generated")
            
        return summary
        
    except Exception as e:
        print(f"❌ Summarizer test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    async def main():
        # Test Azure client first
        if await test_azure_client():
            # Then test summarizer
            await test_summarizer_directly()
    
    asyncio.run(main())