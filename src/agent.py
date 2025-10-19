import asyncio
import json
from typing import List, Dict, Any, Optional

class ProspectSearchAgent:
    """Main agent for prospect search with multiple REAL API clients"""
    
    def __init__(self, use_real_apis: bool = True):
        self.use_real_apis = use_real_apis
        self.api_clients = self._initialize_api_clients()
        self.normalizer = self._get_normalizer()
        self.deduplicator = self._get_deduplicator()
        self.scorer = self._get_scorer()
    
    def _initialize_api_clients(self):
        """Initialize REAL API clients"""
        clients = []
        
        from utils.env_loader import EnvLoader
        
        if self.use_real_apis:
            try:
                print(" Initializing REAL API clients...")
                
                # Import all REAL APIs
                from api_clients.serpapi_client import SerpApiClient
                from api_clients.free_contact_client import FreeContactClient
                from api_clients.free_financial_client import FreeFinancialClient
                
                # Check if SerpAPI key exists
                serpapi_key = EnvLoader.get_serpapi_api_key()
                if not serpapi_key:
                    raise ValueError(" SERPAPI_API_KEY not found in environment variables")
                
                # Initialize REAL clients only
                clients.append(SerpApiClient())        # For company data & hiring signals
                clients.append(FreeContactClient())    # For contact records
                clients.append(FreeFinancialClient())  # For REAL financial data
                
                print(" REAL APIs initialized successfully")
                print(" SerpAPI → Company data & hiring signals")
                print(" Free Contact → Real contact generation") 
                print(" Free Financial → REAL financial data")
                
            except Exception as e:
                print(f" Failed to initialize REAL APIs: {e}")
                # Instead of mock clients, raise the error
                raise Exception(f"Cannot proceed without REAL APIs: {e}")
        else:
            # If someone sets use_real_apis=False, we don't support mock mode
            raise ValueError("Mock mode not supported. Only REAL APIs are available.")
                
        return clients
    
    def _get_normalizer(self):
        from processors.normalizer import DataNormalizer
        return DataNormalizer()
    
    def _get_deduplicator(self):
        from processors.deduplicator import Deduplicator
        return Deduplicator()
    
    def _get_scorer(self):
        from processors.scorer import ConfidenceScorer
        return ConfidenceScorer()
    
    async def search(self, icp_config) -> List[Any]:
        """Main search with parallel API execution"""
        from models import Company
        
        print("\n STARTING PARALLEL PROSPECT SEARCH")
        print("=" * 50)
        
        # Step 1: Query all APIs in parallel
        print(" Executing parallel API calls...")
        raw_companies = await self._query_all_sources_parallel(icp_config)
        print(f" Retrieved {len(raw_companies)} company records")
        
        # Step 2: Normalize data
        normalized_companies = self.normalizer.normalize_company_data(raw_companies)
        print(f" Normalized {len(normalized_companies)} companies")
        
        # Step 3: Deduplicate companies
        deduplicated_companies = self.deduplicator.deduplicate_companies(normalized_companies)
        print(f" Deduplicated to {len(deduplicated_companies)} unique companies")
        
        # Step 4: Enrich with financial data
        print(" Enriching companies with REAL financial data...")
        companies_with_financials = await self._enrich_with_financial_data(deduplicated_companies)
        
        # Step 5: Calculate confidence scores
        scored_companies = self.scorer.calculate_confidence_scores(companies_with_financials, icp_config)
        print(f" Scored {len(scored_companies)} companies")
        
        # Step 6: Filter by confidence
        filtered_companies = [company for company in scored_companies if company.confidence >= 0.3]
        print(f" {len(filtered_companies)} high-confidence companies")
        
        return filtered_companies
    
    async def _query_all_sources_parallel(self, icp_config) -> List[Dict[str, Any]]:
        """Query all REAL APIs in parallel"""
        tasks = []
        for client in self.api_clients:
            task = asyncio.create_task(self._safe_api_call(client.search_companies, icp_config))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        all_companies = []
        
        for i, result in enumerate(results):
            client_name = self.api_clients[i].__class__.__name__
            if isinstance(result, Exception):
                print(f"{client_name} error: {result}")
            elif isinstance(result, list):
                print(f"{client_name}: {len(result)} companies")
                all_companies.extend(result)
        
        return all_companies
    
    async def _enrich_with_financial_data(self, companies: List[Any]) -> List[Any]:
        """Enrich companies with REAL financial data"""
        print(f" Enriching {len(companies)} companies with REAL financial data...")
        
        enriched_companies = []
        
        for i, company in enumerate(companies, 1):
            print(f"Processing {i}/{len(companies)}: {company.company_name}")
            
            # Get financial data from FreeFinancialClient
            financial_data = None
            for client in self.api_clients:
                if hasattr(client, 'get_company_financials'):
                    try:
                        financial_data = await client.get_company_financials(company.company_name)
                        if financial_data:
                            break
                    except Exception as e:
                        print(f"Financial data error for {company.company_name}: {e}")
            
            # Update company with financial data - ONLY if we have real data
            if financial_data:
                # Only update if we have REAL data (not None)
                if financial_data.get('revenue') is not None:
                    company.revenue = financial_data.get('revenue')
                if financial_data.get('employee_count') is not None:
                    company.employee_count = financial_data.get('employee_count')
                if financial_data.get('sector') is not None:
                    company.sector = financial_data.get('sector')
                if financial_data.get('industry') is not None:
                    company.industry = financial_data.get('industry')
                if financial_data.get('market_cap') is not None:
                    company.market_cap = financial_data.get('market_cap')
                
                # Always update these as they provide important information
                company.is_public_company = financial_data.get('is_public_company', False)
                
                # Update recent_funding signal if we have financial data
                if financial_data.get('recent_funding') is not None:
                    company.signals.recent_funding = financial_data.get('recent_funding')
                
                # Add financial source only if we got real data
                financial_source = financial_data.get('source')
                if financial_source and financial_source not in company.source:
                    company.source.append(financial_source)
                
                print(f"Added REAL financial data to {company.company_name}")
            else:
                print(f" No REAL financial data available for {company.company_name}")
            
            enriched_companies.append(company)
        
        print(f" Enriched {len(enriched_companies)} companies with financial data")
        return enriched_companies
    
    async def _safe_api_call(self, api_method, *args):
        """Safe API call with error handling"""
        try:
            return await api_method(*args)
        except Exception as e:
            print(f"API call error: {e}")
            return []
    
    async def enrich_with_contacts(self, companies: List[Any]) -> List[Any]:
        """Enrich companies with contacts from Free Contact API"""
        print(f"\n Enriching {len(companies)} companies with contact data...")
        
        enriched_companies = []
        
        for i, company in enumerate(companies, 1):
            print(f"\n Processing {i}/{len(companies)}: {company.company_name} ({company.domain})")
            
            all_contacts = []
            
            # Get contacts from ALL API clients that have get_contacts method
            for client in self.api_clients:
                client_name = client.__class__.__name__
                print(f"Checking {client_name} for contacts...")
                
                if hasattr(client, 'get_contacts'):
                    try:
                        print(f"Calling {client_name}.get_contacts() for {company.domain}...")
                        contacts = await client.get_contacts(company.domain)
                        
                        if contacts:
                            print(f"    {client_name}: Returned {len(contacts)} contacts")
                            # Add source information to each contact
                            for contact in contacts:
                                if not contact.get('source'):
                                    contact['source'] = client_name
                            all_contacts.extend(contacts)
                        else:
                            print(f"{client_name}: No contacts returned")
                            
                    except Exception as e:
                        print(f"{client_name} error: {str(e)}")
                        continue
                else:
                    print(f"{client_name} has no get_contacts method")
            
            # Normalize and add contacts
            if all_contacts:
                normalized_contacts = self.normalizer._normalize_contacts(all_contacts, company.domain)
                company.contacts = normalized_contacts
                print(f" Added {len(normalized_contacts)} contacts to {company.company_name}")
                
                # Print contact sources for verification
                sources = set(contact.source for contact in normalized_contacts if hasattr(contact, 'source'))
                print(f"Contact sources: {', '.join(sources)}")
            else:
                print(f"No contacts found for {company.company_name}")
                company.contacts = []
            
            enriched_companies.append(company)
            
            # Small delay to be respectful to APIs
            await asyncio.sleep(0.3)
        
        print(f"\n Enriched {len(enriched_companies)} companies with contact data")
        return enriched_companies
    
    async def close_sessions(self):
        """Close all API client sessions"""
        for client in self.api_clients:
            if hasattr(client, 'close_session'):
                await client.close_session()
            elif hasattr(client, 'session') and client.session and not client.session.closed:
                await client.session.close()
    
    def save_results(self, companies: List[Any], output_file: str = "prospect_search_results.json"):
        """Save results to JSON file"""
        try:
            companies_dict = [company.dict() for company in companies]
            with open(output_file, 'w') as f:
                json.dump(companies_dict, f, indent=2, default=str)
            print(f" Results saved to {output_file}")
            return True
        except Exception as e:
            print(f" Error saving results: {e}")
            return False
    
    def print_summary(self, companies: List[Any]):
        """Print a summary of results"""
        print("\n" + "="*60)
        print(" PROSPECT SEARCH SUMMARY")
        print("="*60)
        
        if not companies:
            print(" No companies found matching the ICP criteria.")
            return
        
        print(f" Total companies found: {len(companies)}")
        print(f" Average confidence score: {sum(c.confidence for c in companies) / len(companies):.2f}")
        print(f" Top confidence score: {companies[0].confidence:.2f}")
        
        # Calculate contact statistics
        total_contacts = sum(len(company.contacts) for company in companies)
        companies_with_contacts = sum(1 for company in companies if company.contacts)
        
        print(f" Total contacts found: {total_contacts}")
        print(f" Companies with contacts: {companies_with_contacts}/{len(companies)}")
        
        # Analyze contact sources
        contact_sources = {}
        for company in companies:
            for contact in company.contacts:
                source = contact.source if hasattr(contact, 'source') else 'Unknown'
                contact_sources[source] = contact_sources.get(source, 0) + 1
        
        if contact_sources:
            print(f" Contact sources: {', '.join([f'{source}({count})' for source, count in contact_sources.items()])}")
        
        # Analyze financial data sources
        financial_sources = {}
        public_companies = 0
        companies_with_financials = 0
        
        for company in companies:
            for source in company.source:
                if any(fin_keyword in source.lower() for fin_keyword in ['yahoo', 'financial', 'fmp', 'finance']):
                    financial_sources[source] = financial_sources.get(source, 0) + 1
                    companies_with_financials += 1
                    break
            
            if hasattr(company, 'is_public_company') and company.is_public_company:
                public_companies += 1
        
        if financial_sources:
            print(f" Financial sources: {', '.join([f'{source}({count})' for source, count in financial_sources.items()])}")
            print(f"  Public companies: {public_companies}/{len(companies)}")
            print(f" Companies with financial data: {companies_with_financials}/{len(companies)}")
        
        print("\n🏅 TOP 5 COMPANIES:")
        for i, company in enumerate(companies[:5], 1):
            print(f"\n{i}. {company.company_name} ({company.domain})")
            print(f"Confidence: {company.confidence:.2f}")
            print(f" Revenue: ${company.revenue:,}" if company.revenue else "   💰 Revenue: N/A")
            print(f" Employees: {company.employee_count}" if company.employee_count else "   👥 Employees: N/A")
            print(f" Public Company: {'Yes' if getattr(company, 'is_public_company', False) else 'No'}")
            print(f" Contacts: {len(company.contacts)}")
            print(f" Sources: {', '.join(company.source)}")
            
            # Show hiring signals
            signals = []
            if company.signals.hiring_data_roles:
                signals.append("Hiring Data Roles")
            if company.signals.recent_funding:
                signals.append("Recent Funding")
            if company.signals.tech_stack_matches:
                signals.append("Tech Stack Match")
            if signals:
                print(f"    Signals: {', '.join(signals)}")
            
            # Show first contact if available
            if company.contacts:
                contact = company.contacts[0]
                print(f"    Key Contact: {contact.name} - {contact.title}")
                print(f"    Email: {contact.email}")
                print(f"    Source: {contact.source}")
    