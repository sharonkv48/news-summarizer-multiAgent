# Caching layer
import json
import asyncio
import aiofiles
import os
from datetime import datetime, timedelta
from typing import Any, Optional, Dict
import logging

from ..core.config import settings
from ..utils.logger import logger

class CacheManager:
    """File-based cache manager for production use"""
    
    def __init__(self):
        self.cache_dir = "data/cache"
        self.locks: Dict[str, asyncio.Lock] = {}
        self._initialized = False
    
    async def initialize(self):
        """Initialize cache directory and structure"""
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            os.makedirs("data/outputs", exist_ok=True)
            os.makedirs("data/templates", exist_ok=True)
            
            # Create cache index file
            index_path = os.path.join(self.cache_dir, "index.json")
            if not os.path.exists(index_path):
                async with aiofiles.open(index_path, 'w') as f:
                    await f.write(json.dumps({"cache_entries": {}}))
            
            self._initialized = True
            logger.info("[OK] Cache manager initialized successfully")
            
        except Exception as e:
            logger.error(f"[ERROR] Failed to initialize cache manager: {str(e)}")
            raise
    
    def _get_cache_key(self, category: str, key: str) -> str:
        """Generate filesystem-safe cache key"""
        import hashlib
        full_key = f"{category}:{key}"
        return hashlib.md5(full_key.encode()).hexdigest()
    
    def _get_lock(self, key: str) -> asyncio.Lock:
        """Get or create lock for a cache key"""
        if key not in self.locks:
            self.locks[key] = asyncio.Lock()
        return self.locks[key]
    
    def _make_serializable(self, obj: Any) -> Any:
        """Convert an object to a JSON-serializable form"""
        try:
            if obj is None or isinstance(obj, (str, int, float, bool)):
                return obj
            elif isinstance(obj, (list, tuple)):
                return [self._make_serializable(item) for item in obj]
            elif isinstance(obj, dict):
                return {str(k): self._make_serializable(v) for k, v in obj.items()}
            elif hasattr(obj, 'isoformat'):
                # Handle datetime objects
                return obj.isoformat()
            elif hasattr(obj, '__dict__'):
                # Convert objects to dict
                return self._make_serializable(obj.__dict__)
            else:
                # For other types, return string representation
                return str(obj)
        except Exception as e:
            logger.warning(f"Failed to make object serializable: {e}")
            return f"<unserializable: {type(obj).__name__}>"
    
    def _json_fallback(self, obj):
        """Fallback for JSON serialization of complex objects"""
        try:
            if hasattr(obj, 'isoformat'):
                return obj.isoformat()
            elif hasattr(obj, '__dict__'):
                return {k: self._json_fallback(v) for k, v in obj.__dict__.items() if not k.startswith('_')}
            else:
                return str(obj)
        except:
            return f"<unserializable: {type(obj).__name__}>"
    
    async def get(self, category: str, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self._initialized:
            raise RuntimeError("Cache manager not initialized")
        
        cache_key = self._get_cache_key(category, key)
        file_path = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        try:
            if os.path.exists(file_path):
                async with aiofiles.open(file_path, 'r') as f:
                    data = json.loads(await f.read())
                
                # Check expiration
                expires_at = datetime.fromisoformat(data['expires_at'])
                if datetime.now() < expires_at:
                    return data['value']
                else:
                    # Clean up expired cache
                    await self.delete(category, key)
                    return None
            
            return None
            
        except Exception as e:
            logger.warning(f"Cache read error for {category}:{key}: {str(e)}")
            return None
    
    async def set(self, category: str, key: str, value: Any, ttl_hours: Optional[int] = None):
        """Set value in cache with TTL and circular reference handling"""
        if not self._initialized:
            raise RuntimeError("Cache manager not initialized")
        
        cache_key = self._get_cache_key(category, key)
        file_path = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        ttl = ttl_hours or settings.CACHE_TTL_HOURS
        expires_at = datetime.now() + timedelta(hours=ttl)
        
        # [OK] FIX: Create cache data with safe serialization
        cache_data = {
            'key': key,
            'category': category,
            'value': self._make_serializable(value),  # ← FIX: Make value serializable
            'created_at': datetime.now().isoformat(),
            'expires_at': expires_at.isoformat(),
            'ttl_hours': ttl
        }
        
        lock = self._get_lock(cache_key)
        async with lock:
            try:
                # [OK] FIX: Use custom JSON encoder
                json_data = json.dumps(cache_data, indent=2, default=self._json_fallback)
                async with aiofiles.open(file_path, 'w') as f:
                    await f.write(json_data)
                
                # Update index
                await self._update_index(category, key, cache_key, expires_at)
                
            except Exception as e:
                logger.error(f"Cache write error for {category}:{key}: {str(e)}")
                raise
    
    async def delete(self, category: str, key: str) -> bool:
        """Delete value from cache"""
        cache_key = self._get_cache_key(category, key)
        file_path = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                await self._remove_from_index(category, key)
                return True
            return False
        except Exception as e:
            logger.warning(f"Cache delete error for {category}:{key}: {str(e)}")
            return False
    
    async def clear_category(self, category: str) -> int:
        """Clear all cache entries for a category"""
        count = 0
        index_path = os.path.join(self.cache_dir, "index.json")
        
        try:
            async with aiofiles.open(index_path, 'r') as f:
                index_data = json.loads(await f.read())
            
            if category in index_data['cache_entries']:
                for key_info in index_data['cache_entries'][category]:
                    cache_key = key_info['cache_key']
                    file_path = os.path.join(self.cache_dir, f"{cache_key}.json")
                    if os.path.exists(file_path):
                        os.remove(file_path)
                        count += 1
                
                del index_data['cache_entries'][category]
                
                async with aiofiles.open(index_path, 'w') as f:
                    await f.write(json.dumps(index_data, indent=2))
            
            logger.info(f"Cleared {count} cache entries for category: {category}")
            return count
            
        except Exception as e:
            logger.error(f"Error clearing cache category {category}: {str(e)}")
            return 0
    
    async def get_status(self) -> Dict[str, Any]:
        """Get cache status and statistics"""
        index_path = os.path.join(self.cache_dir, "index.json")
        
        try:
            async with aiofiles.open(index_path, 'r') as f:
                index_data = json.loads(await f.read())
            
            total_entries = 0
            category_stats = {}
            
            for category, entries in index_data['cache_entries'].items():
                category_stats[category] = len(entries)
                total_entries += len(entries)
            
            return {
                "status": "healthy",
                "total_entries": total_entries,
                "categories": category_stats,
                "cache_dir": self.cache_dir,
                "initialized": self._initialized
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "initialized": self._initialized
            }
    
    async def _update_index(self, category: str, key: str, cache_key: str, expires_at: datetime):
        """Update cache index"""
        index_path = os.path.join(self.cache_dir, "index.json")
        lock = self._get_lock("index")
        
        async with lock:
            try:
                async with aiofiles.open(index_path, 'r') as f:
                    index_data = json.loads(await f.read())
                
                if category not in index_data['cache_entries']:
                    index_data['cache_entries'][category] = []
                
                # Remove existing entry if present
                index_data['cache_entries'][category] = [
                    entry for entry in index_data['cache_entries'][category]
                    if entry['key'] != key
                ]
                
                # Add new entry
                index_data['cache_entries'][category].append({
                    'key': key,
                    'cache_key': cache_key,
                    'expires_at': expires_at.isoformat(),
                    'updated_at': datetime.now().isoformat()
                })
                
                async with aiofiles.open(index_path, 'w') as f:
                    await f.write(json.dumps(index_data, indent=2))
                    
            except Exception as e:
                logger.error(f"Index update error: {str(e)}")
    
    async def _remove_from_index(self, category: str, key: str):
        """Remove entry from cache index"""
        index_path = os.path.join(self.cache_dir, "index.json")
        lock = self._get_lock("index")
        
        async with lock:
            try:
                async with aiofiles.open(index_path, 'r') as f:
                    index_data = json.loads(await f.read())
                
                if category in index_data['cache_entries']:
                    index_data['cache_entries'][category] = [
                        entry for entry in index_data['cache_entries'][category]
                        if entry['key'] != key
                    ]
                    
                    async with aiofiles.open(index_path, 'w') as f:
                        await f.write(json.dumps(index_data, indent=2))
                        
            except Exception as e:
                logger.error(f"Index removal error: {str(e)}")
    
    async def close(self):
        """Cleanup cache manager"""
        self.locks.clear()
        logger.info("[OK] Cache manager closed")

# Global cache manager instance
cache_manager = CacheManager()