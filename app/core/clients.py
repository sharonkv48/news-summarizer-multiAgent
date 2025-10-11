# Azure OpenAI clients
import os
import time
import logging
from typing import Optional, Dict, Any
from openai import AzureOpenAI, APIError, APITimeoutError, RateLimitError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .config import settings

logger = logging.getLogger(__name__)

class AzureClientManager:
    """Managed Azure OpenAI clients with error handling and retry logic"""
    
    def __init__(self):
        self._clients: Dict[str, AzureOpenAI] = {}
        self._last_request_time: Dict[str, float] = {}
        self._initialize_clients()
    
    def _initialize_clients(self) -> None:
        """Initialize Azure OpenAI clients for different models"""
        try:
            common_config = {
                "api_version": settings.AZURE_OPENAI_API_VERSION,
                "azure_endpoint": settings.AZURE_OPENAI_ENDPOINT,
                "api_key": settings.AZURE_OPENAI_API_KEY,
                "timeout": settings.REQUEST_TIMEOUT,
            }
            
            self._clients = {
                "gpt4": AzureOpenAI(**common_config),
                "gpt35": AzureOpenAI(**common_config),
                "embedding": AzureOpenAI(**common_config),
            }
            
            logger.info("[OK] Azure OpenAI clients initialized successfully")
            
        except Exception as e:
            logger.error(f"[ERROR] Failed to initialize Azure clients: {str(e)}")
            raise
    
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRY_ATTEMPTS),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((APIError, APITimeoutError, RateLimitError)),
        reraise=True
    )
    def _rate_limited_request(self, client_type: str, operation: str, **kwargs) -> Any:
        """Make rate-limited requests with exponential backoff"""
        client = self._clients.get(client_type)
        if not client:
            raise ValueError(f"Unknown client type: {client_type}")
        
        # Basic rate limiting
        current_time = time.time()
        last_request = self._last_request_time.get(client_type, 0)
        time_since_last = current_time - last_request
        
        min_interval = 60.0 / settings.REQUESTS_PER_MINUTE
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        try:
            self._last_request_time[client_type] = time.time()
            
            if operation == "chat_completion":
                return client.chat.completions.create(**kwargs)
            elif operation == "embedding":
                return client.embeddings.create(**kwargs)
            else:
                raise ValueError(f"Unknown operation: {operation}")
                
        except RateLimitError as e:
            logger.warning(f"Rate limit hit for {client_type}: {str(e)}")
            raise
        except APITimeoutError as e:
            logger.warning(f"Timeout for {client_type}: {str(e)}")
            raise
        except APIError as e:
            logger.error(f"API error for {client_type}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error for {client_type}: {str(e)}")
            raise
    
    def get_gpt4_client(self) -> AzureOpenAI:
        """Get GPT-4 client with validation"""
        if "gpt4" not in self._clients:
            raise RuntimeError("GPT-4 client not initialized")
        return self._clients["gpt4"]
    
    def get_gpt35_client(self) -> AzureOpenAI:
        """Get GPT-3.5 client with validation"""
        if "gpt35" not in self._clients:
            raise RuntimeError("GPT-3.5 client not initialized")
        return self._clients["gpt35"]
    
    def get_embedding_client(self) -> AzureOpenAI:
        """Get embedding client with validation"""
        if "embedding" not in self._clients:
            raise RuntimeError("Embedding client not initialized")
        return self._clients["embedding"]
    
    async def create_chat_completion(
        self, 
        client_type: str, 
        messages: list, 
        model_deployment: str,
        **kwargs
    ) -> Any:
        """Create chat completion with proper error handling"""
        try:
            # [OK] FIX: Ensure we're properly awaiting the rate-limited request
            response = self._rate_limited_request(
                client_type=client_type,
                operation="chat_completion",
                messages=messages,
                model=model_deployment,
                **kwargs
            )
            
            # [OK] FIX: Check if response is valid and extract content properly
            if hasattr(response, 'choices') and response.choices:
                message_content = response.choices[0].message.content
                if message_content:
                    return message_content
                else:
                    logger.warning(f"Empty response content from {client_type}")
                    return None
            else:
                logger.warning(f"Invalid response structure from {client_type}")
                return None
                
        except Exception as e:
            logger.error(f"Chat completion failed for {client_type}: {str(e)}")
            raise
    
    def create_embedding(self, text: str) -> list:
        """Create embeddings with proper error handling"""
        try:
            response = self._rate_limited_request(
                client_type="embedding",
                operation="embedding",
                input=text,
                model=settings.AZURE_EMBEDDING_DEPLOYMENT
            )
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Embedding creation failed: {str(e)}")
            raise

    async def health_check(self) -> Dict[str, bool]:
        """Check health of all Azure clients"""
        health_status = {}
        
        for client_type in ["gpt4", "gpt35", "embedding"]:
            try:
                # Simple test to verify client is working
                if client_type in ["gpt4", "gpt35"]:
                    test_response = await self.create_chat_completion(
                        client_type=client_type,
                        messages=[{"role": "user", "content": "Say 'healthy'"}],
                        model_deployment=getattr(settings, f"AZURE_{client_type.upper()}_DEPLOYMENT"),
                        max_tokens=10
                    )
                    health_status[client_type] = bool(test_response)
                else:
                    test_response = self.create_embedding("test")
                    health_status[client_type] = bool(test_response)
                    
            except Exception as e:
                logger.error(f"Health check failed for {client_type}: {str(e)}")
                health_status[client_type] = False
        
        return health_status

# Global client manager instance
azure_clients = AzureClientManager()