import aiohttp
import yfinance as yf
from typing import Dict, Any, Optional

class FreeFinancialClient:
    """
    Free financial data client using multiple free APIs
    """
    
    def __init__(self):
        self.session = None
        # Company ticker mapping for Yahoo Finance
        self.company_tickers = {
            "equifax": "EFX",
            "global payments": "GPN", 
            "microsoft": "MSFT",
            "google": "GOOGL",
            "apple": "AAPL",
            "amazon": "AMZN",
            "salesforce": "CRM",
            "snowflake": "SNOW",
            "oracle": "ORCL",
            "ibm": "IBM",
            "intel": "INTC",
            "cisco": "CSCO",
            "adobe": "ADBE",
            "servicenow": "NOW",
            "workday": "WDAY",
            "atlassian": "TEAM",
            "databricks": "Private",  # Private company
            "stripe": "Private",      # Private company
            "hug": "Private",         # Private company
            "impacterai": "Private",  # Private company
            "coenterprise": "Private" # Private company
        }
    
    async def ensure_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        if self.session:
            await self.session.close()
    
    async def get_company_financials(self, company_name: str) -> Dict[str, Any]:
        """Get REAL financial data from free APIs"""
        print(f"FreeFinancial: Fetching financial data for {company_name}")
        
        try:
            await self.ensure_session()
            
            # Try Yahoo Finance first (most reliable)
            financial_data = await self._get_yahoo_finance_data(company_name)
            if financial_data:
                print(f"FreeFinancial: Got real financial data from Yahoo Finance")
                return financial_data
            
            # Try Financial Modeling Prep as fallback
            financial_data = await self._get_fmp_data(company_name)
            if financial_data:
                print(f"FreeFinancial: Got financial data from FMP")
                return financial_data
            
            # If no financial data found, return minimal info
            print(f"FreeFinancial: No financial data found for {company_name}")
            return {
                "revenue": None,
                "employee_count": None, 
                "market_cap": None,
                "sector": None,
                "industry": None,
                "source": "No financial data available",
                "is_public_company": False
            }
            
        except Exception as e:
            print(f"FreeFinancial: Error fetching financial data: {e}")
            return {
                "revenue": None,
                "employee_count": None,
                "market_cap": None,
                "sector": None,
                "industry": None,
                "source": f"Error: {str(e)}",
                "is_public_company": False
            }
    
    async def _get_yahoo_finance_data(self, company_name: str) -> Optional[Dict[str, Any]]:
        """Get data from Yahoo Finance API"""
        try:
            # Find ticker for company
            ticker = self._find_ticker(company_name)
            if ticker == "Private":
                return {
                    "revenue": None,
                    "employee_count": None,
                    "market_cap": None,
                    "sector": None,
                    "industry": None,
                    "source": "Private Company - No financial data available",
                    "is_public_company": False
                }
                
            if not ticker:
                return None
            
            print(f"FreeFinancial: Using Yahoo Finance ticker {ticker}")
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Extract REAL financial data
            revenue = info.get('totalRevenue')
            employees = info.get('fullTimeEmployees')
            market_cap = info.get('marketCap')
            sector = info.get('sector')
            industry = info.get('industry')
            
            return {
                "revenue": revenue,
                "employee_count": employees,
                "market_cap": market_cap,
                "sector": sector,
                "industry": industry,
                "source": "Yahoo Finance API",
                "is_public_company": True
            }
                
        except Exception as e:
            print(f"Yahoo Finance error: {e}")
        
        return None
    
    async def _get_fmp_data(self, company_name: str) -> Optional[Dict[str, Any]]:
        """Get data from Financial Modeling Prep"""
        try:
            async with self.session.get(
                f"https://financialmodelingprep.com/api/v3/profile/{company_name.upper()}",
                timeout=10
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 0:
                        company_data = data[0]
                        return {
                            "revenue": company_data.get('revenue'),
                            "employee_count": company_data.get('fullTimeEmployees'),
                            "market_cap": company_data.get('mktCap'),
                            "sector": company_data.get('sector'),
                            "industry": company_data.get('industry'),
                            "source": "Financial Modeling Prep",
                            "is_public_company": True
                        }
        except Exception as e:
            print(f"FMP error: {e}")
        
        return None
    
    def _find_ticker(self, company_name: str) -> str:
        """Find stock ticker for company"""
        company_lower = company_name.lower()
        
        # Direct mapping
        for name, ticker in self.company_tickers.items():
            if name in company_lower:
                return ticker
        
        # Try common patterns
        if "inc" in company_lower or "corp" in company_lower or "llc" in company_lower:
            # Extract main name and try to find ticker
            clean_name = company_lower.replace('inc', '').replace('corp', '').replace('llc', '').replace(',', '').strip()
            for name, ticker in self.company_tickers.items():
                if name in clean_name:
                    return ticker
        
        return ""
    
    def _search_ticker(self, company_name: str) -> str:
        """Search for ticker based on company name patterns"""
        # This is a simplified version - in reality you'd use a search API
        common_mappings = {
            "ibm": "IBM",
            "oracle": "ORCL",
            "intel": "INTC",
            "cisco": "CSCO",
            "adobe": "ADBE",
            "servicenow": "NOW",
            "workday": "WDAY",
            "atlassian": "TEAM"
        }
        
        company_lower = company_name.lower()
        for name, ticker in common_mappings.items():
            if name in company_lower:
                return ticker
        
        return ""
    
    async def search_companies(self, icp_config):
        """We use SerpAPI for company search"""
        return []
    
    async def get_contacts(self, company_domain: str):
        """We use FreeContactClient for contacts"""
        return []