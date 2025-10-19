import os
from typing import Optional

class EnvLoader:
    """Load environment variables"""
    
    @staticmethod
    def get_serpapi_api_key() -> Optional[str]:
        return os.getenv('SERPAPI_API_KEY')
    
    @staticmethod
    def validate_api_keys() -> bool:
        """Only validate SerpAPI key"""
        serpapi_key = EnvLoader.get_serpapi_api_key()
        
        if not serpapi_key:
            print("❌ SERPAPI_API_KEY not found in environment variables")
            return False
        
        print("✅ SerpAPI key loaded successfully")
        return True

