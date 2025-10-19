import aiohttp
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class BaseAPIClient(ABC):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url
        self.session = None
        self.rate_limit_delay = 1.0

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make API request with error handling and rate limiting"""
        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            url = f"{self.base_url}/{endpoint}"
            headers = self._get_headers()
            
            if params is None:
                params = {}
            
            await asyncio.sleep(self.rate_limit_delay)
            
            print(f"Making request to: {url}")
            
            async with self.session.get(url, params=params, headers=headers) as response:
                response_text = await response.text()
                print(f"Response status: {response.status}")
                
                if response.status == 200:
                    try:
                        return await response.json()
                    except Exception as e:
                        print(f"JSON parsing error: {e}")
                        print(f"Response text: {response_text}")
                        return {}
                elif response.status == 401:
                    raise Exception(f"API authentication failed - check your API key")
                elif response.status == 403:
                    raise Exception(f"API access forbidden - check your permissions")
                elif response.status == 422:
                    raise Exception(f"API validation error - check your parameters")
                elif response.status == 429:
                    print("Rate limit exceeded, waiting 5 seconds...")
                    await asyncio.sleep(5)
                    return await self.make_request(endpoint, params)
                else:
                    raise Exception(f"API request failed with status {response.status}: {response_text}")
                    
        except aiohttp.ClientError as e:
            print(f"Network error making request to {endpoint}: {str(e)}")
            return {}
        except Exception as e:
            print(f"Error making request to {endpoint}: {str(e)}")
            return {}

    def _get_headers(self) -> Dict[str, str]:
        return {
            "User-Agent": "ProspectSearchAgent/1.0",
            "Accept": "application/json"
        }

    @abstractmethod
    async def search_companies(self, icp_config) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_contacts(self, company_domain: str) -> List[Dict[str, Any]]:
        pass
    
