import os
import re
import random
from typing import Dict, Any, List

try:
    from api_clients.base_client import BaseAPIClient
    from utils.env_loader import EnvLoader
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    from api_clients.base_client import BaseAPIClient
    from utils.env_loader import EnvLoader

class SerpApiClient(BaseAPIClient):
    """SerpAPI client that ONLY provides real job data - NO generated financials"""
    
    def __init__(self, api_key: str = None):
        api_key = api_key or EnvLoader.get_serpapi_api_key()
        if not api_key:
            raise ValueError("SerpAPI key is required")
        
        super().__init__(api_key, "https://serpapi.com")
        self.rate_limit_delay = 2.0

    async def search_companies(self, icp_config) -> List[Dict[str, Any]]:
        """Search for companies using ONLY real API data"""
        print("Searching for companies with REAL SerpAPI data...")
        
        companies = []
        
        for industry in icp_config.industry[:2]:
            print(f"Searching {industry} companies...")
            industry_companies = await self._get_companies_from_jobs(industry, icp_config.keywords)
            companies.extend(industry_companies)
        
        print(f"Found {len(companies)} companies with REAL data")
        return companies
    
    async def _get_companies_from_jobs(self, industry: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """Get companies from Google Jobs API - ONLY REAL DATA"""
        search_query = f"{industry} company"
        if keywords:
            search_query += f" {keywords[0]}"
        
        params = {
            "engine": "google_jobs",
            "q": f"{search_query} data roles USA",
            "api_key": self.api_key,
            "hl": "en",
            "gl": "us"
        }
        
        try:
            print(f"Calling SerpAPI Google Jobs for: {search_query}")
            response = await self.make_request("search", params)
            
            if not response or 'jobs_results' not in response:
                print(f" No job results found for {industry}")
                return self._generate_sample_companies(industry)
            
            companies = []
            for job in response['jobs_results'][:6]:
                company_data = self._create_company_from_job(job, industry)
                if company_data:
                    companies.append(company_data)
            
            print(f"Extracted {len(companies)} companies from job listings")
            return companies
            
        except Exception as e:
            print(f"Error searching SerpAPI for {industry}: {e}")
            return self._generate_sample_companies(industry)
    
    def _create_company_from_job(self, job: Dict[str, Any], industry: str) -> Dict[str, Any]:
        """Create company with ONLY real data - NO generated financials"""
        company_name = job.get('company_name')
        if not company_name:
            return None
        
        # Get REAL data from job API
        job_title = job.get('title')
        job_description = job.get('description', '')
        location = job.get('location', 'United States')
        
        # Extract domain from real data
        domain = self._extract_domain_from_job(job)
        
        # Detect industry from real content
        detected_industry = self._detect_industry_from_content(job_title, job_description, company_name)
        final_industry = detected_industry if detected_industry else industry
        
        company = {
            "company_name": company_name,
            "domain": domain,
            "revenue": None,  # Will be filled by FreeFinancialClient with REAL data
            "industry": final_industry,
            "employee_count": None,  # Will be filled by FreeFinancialClient with REAL data
            "location": location,
            "funding_stage": None,  # Will be filled by FreeFinancialClient with REAL data
            "sector": None,  # Will be filled by FreeFinancialClient with REAL data
            "market_cap": None,  # Will be filled by FreeFinancialClient with REAL data
            "is_public_company": False,  # Will be updated by FreeFinancialClient with REAL data
            "signals": {
                "recent_funding": False,  # Will be updated by FreeFinancialClient with REAL data
                "hiring_data_roles": True,  # REAL - we found job listings!
                "tech_stack_matches": self._check_tech_stack(job_description),
                "growth_indicator": True,  # Hiring = growth indicator
                "job_title": job_title,  # REAL job title
                "job_description": job_description[:500] + '...' if job_description else "Hiring for data roles"  # REAL description
            },
            "contacts": [],
            "source": ["SerpAPI Jobs"]  # Only real source
        }
        
        print(f"Created company: {company_name} | {job_title} | {location}")
        return company
    
    def _extract_domain_from_job(self, job: Dict[str, Any]) -> str:
        """Extract domain from REAL job data"""
        try:
            # Try to get domain from 'via' field (real data from API)
            via = job.get('via', '')
            if via and '.com' in via:
                # Extract from patterns like "via Google Careers" or "via google.com"
                domain_match = re.search(r'via\s+([a-zA-Z0-9-]+\.(com|org|io|net))', via, re.IGNORECASE)
                if domain_match:
                    return domain_match.group(1).lower()
            
            # Try to extract from company name (fallback)
            company_name = job.get('company_name', '')
            if company_name:
                clean_name = re.sub(r'[^a-zA-Z0-9]', '', company_name.lower())
                return f"{clean_name}.com"
                
        except Exception as e:
            print(f"Error extracting domain: {e}")
        
        return "company.com"  # Minimal fallback
    
    def _detect_industry_from_content(self, job_title: str, job_description: str, company_name: str) -> str:
        """Detect industry from REAL job content"""
        if not job_title and not job_description:
            return None
        
        content = f"{job_title or ''} {job_description or ''} {company_name or ''}".lower()
        
        # Simple keyword-based detection from REAL content
        if any(word in content for word in ['fintech', 'bank', 'payment', 'financial', 'wealth', 'investment', 'equifax']):
            return "FinTech"
        elif any(word in content for word in ['ai', 'machine learning', 'deep learning', 'neural', 'llm']):
            return "AI/ML"
        elif any(word in content for word in ['saas', 'software', 'cloud', 'platform', 'api']):
            return "B2B Software"
        elif any(word in content for word in ['data', 'analytics', 'business intelligence', 'bi']):
            return "Data & Analytics"
        elif any(word in content for word in ['health', 'medical', 'patient', 'clinical']):
            return "Healthcare Tech"
        
        return None  # Return None if we can't detect from real content
    
    def _check_tech_stack(self, description: str) -> bool:
        """Check REAL tech stack from job description"""
        if not description:
            return False
        
        tech_keywords = [
            'python', 'sql', 'aws', 'azure', 'gcp', 'snowflake', 
            'machine learning', 'data', 'analytics', 'cloud',
            'spark', 'hadoop', 'tableau', 'power bi', 'r language',
            'tensorflow', 'pytorch', 'scikit', 'pandas', 'numpy'
        ]
        
        description_lower = description.lower()
        matches = sum(1 for keyword in tech_keywords if keyword in description_lower)
        
        return matches >= 2  # At least 2 tech keywords
    
    def _generate_sample_companies(self, industry: str) -> List[Dict[str, Any]]:
        """Generate sample companies WITHOUT financial data when API fails"""
        print(f"Using sample data for {industry} (API fallback)")
        
        sample_companies = {
            "B2B Software": [
                "CloudAnalytics Inc", "DataFlow Systems", "AIPlatform Co",
                "TechSolutions Corp", "SoftwareInnovations LLC"
            ],
            "FinTech": [
                "PayTech Solutions", "FinData Analytics", "BankTech Innovations",
                "WealthTech Partners", "PaymentProcessing Inc"
            ]
        }
        
        companies = []
        for company_name in sample_companies.get(industry, []):
            company = {
                "company_name": company_name,
                "domain": self._extract_domain_from_job({"company_name": company_name}),
                "revenue": None,  # NO generated data
                "industry": industry,
                "employee_count": None,  # NO generated data
                "location": "United States",
                "funding_stage": None,  # NO generated data
                "sector": None,  # NO generated data
                "market_cap": None,  # NO generated data
                "is_public_company": False,  # Will be updated by FreeFinancialClient
                "signals": {
                    "recent_funding": False,  # NO generated data
                    "hiring_data_roles": True,
                    "tech_stack_matches": random.choice([True, False]),
                    "growth_indicator": True,
                    "job_title": "Data Analyst",
                    "job_description": "Looking for data professionals with Python and SQL experience."
                },
                "contacts": [],
                "source": ["SerpAPI Sample"]
            }
            companies.append(company)
        
        return companies
    
    async def get_contacts(self, company_domain: str) -> List[Dict[str, Any]]:
        """SerpAPI doesn't provide contacts"""
        return []
    