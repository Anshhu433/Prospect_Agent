from typing import List, Dict, Any
from models import Company, Contact, CompanySignals
import re

class DataNormalizer:
    """Normalize data from APIs into standard format"""
    
    @staticmethod
    def normalize_company_data(raw_companies: List[Dict[str, Any]]) -> List[Company]:
        normalized_companies = []
        
        for raw_company in raw_companies:
            try:
                normalized_company = DataNormalizer._normalize_single_company(raw_company)
                if normalized_company:
                    normalized_companies.append(normalized_company)
            except Exception as e:
                print(f"Error normalizing company data: {e}")
                continue
                
        print(f"✅ Successfully normalized {len(normalized_companies)} companies")
        return normalized_companies
    
    @staticmethod
    def _normalize_single_company(raw_company: Dict[str, Any]) -> Company:
        company_name = raw_company.get('company_name', '').strip()
        domain = DataNormalizer._extract_domain(raw_company.get('domain', ''))
        
        if not company_name:
            return None
            
        revenue = DataNormalizer._normalize_revenue(raw_company.get('revenue'))
        employee_count = DataNormalizer._normalize_employee_count(raw_company.get('employee_count'))
        industry = DataNormalizer._normalize_industry(raw_company.get('industry'))
        location = raw_company.get('location') or 'United States'
        funding_stage = raw_company.get('funding_stage')
        
        source = raw_company.get('source', [])
        if isinstance(source, str):
            source = [source]
            
        signals = DataNormalizer._extract_signals(raw_company)
        raw_contacts = raw_company.get('contacts', [])
        contacts = DataNormalizer._normalize_contacts(raw_contacts, domain)
        
        return Company(
            company_name=company_name,
            domain=domain,
            revenue=revenue,
            industry=industry,
            employee_count=employee_count,
            location=location,
            funding_stage=funding_stage,
            contacts=contacts,
            signals=signals,
            source=source,
            confidence=0.0
        )
    
    @staticmethod
    def _extract_signals(raw_company: Dict[str, Any]) -> CompanySignals:
        signals_data = raw_company.get('signals', {})
        
        recent_funding = (
            signals_data.get('recent_funding') or 
            raw_company.get('recent_funding') or
            False
        )
        
        hiring_data_roles = (
            signals_data.get('hiring_data_roles') or
            raw_company.get('hiring_data_roles') or
            False
        )
        
        tech_stack_matches = (
            signals_data.get('tech_stack_matches') or
            raw_company.get('tech_stack_matches') or
            False
        )
        
        growth_indicator = (
            signals_data.get('growth_indicator') or
            raw_company.get('growth_indicator') or
            False
        )
        
        return CompanySignals(
            recent_funding=recent_funding,
            hiring_data_roles=hiring_data_roles,
            tech_stack_matches=tech_stack_matches,
            growth_indicator=growth_indicator
        )
    
    @staticmethod
    def _extract_domain(domain_input: str) -> str:
        if not domain_input:
            return ""
            
        domain = domain_input.lower().strip()
        domain = re.sub(r'^https?://', '', domain)
        domain = re.sub(r'/.*$', '', domain)
        domain = re.sub(r'^www\.', '', domain)
        
        return domain
    
    @staticmethod
    def _normalize_revenue(revenue_input) -> int:
        if revenue_input is None:
            return None
            
        if isinstance(revenue_input, int):
            return revenue_input
            
        if isinstance(revenue_input, str):
            revenue_str = revenue_input.upper().replace('$', '').replace(',', '').replace(' ', '')
            
            if 'M' in revenue_str:
                number_part = revenue_str.replace('M', '').strip()
                try:
                    return int(float(number_part) * 1000000)
                except:
                    pass
            elif 'B' in revenue_str:
                number_part = revenue_str.replace('B', '').strip()
                try:
                    return int(float(number_part) * 1000000000)
                except:
                    pass
                    
        try:
            return int(float(revenue_input))
        except:
            return None
    
    @staticmethod
    def _normalize_employee_count(employee_input) -> int:
        if employee_input is None:
            return None
            
        if isinstance(employee_input, int):
            return employee_input
            
        if isinstance(employee_input, str):
            employee_str = employee_input.replace(',', '').replace(' ', '')
            try:
                return int(employee_str)
            except:
                pass
                
        try:
            return int(employee_input)
        except:
            return None
    
    @staticmethod
    def _normalize_industry(industry_input: str) -> str:
        if not industry_input:
            return "Unknown"
            
        industry = industry_input.strip()
        industry_mapping = {
            'software': 'B2B Software',
            'saas': 'B2B Software',
            'technology': 'B2B Software',
            'tech': 'B2B Software',
            'financial services': 'FinTech',
            'fintech': 'FinTech',
            'banking': 'FinTech',
            'finance': 'FinTech',
            'financial': 'FinTech',
        }
        
        industry_lower = industry.lower()
        for key, value in industry_mapping.items():
            if key in industry_lower:
                return value
        
        return industry
    
    @staticmethod
    def _normalize_contacts(raw_contacts: List[Dict[str, Any]], company_domain: str) -> List[Contact]:
        normalized_contacts = []
        seen_emails = set()
        
        for raw_contact in raw_contacts:
            try:
                contact = DataNormalizer._normalize_single_contact(raw_contact, company_domain)
                if contact and contact.name and contact.title:
                    # Only add if email is unique or contact doesn't have email
                    if not contact.email or contact.email not in seen_emails:
                        normalized_contacts.append(contact)
                        if contact.email:
                            seen_emails.add(contact.email)
            except Exception as e:
                print(f"Error normalizing contact: {e}")
                continue
                
        return normalized_contacts
    
    @staticmethod
    def _normalize_single_contact(raw_contact: Dict[str, Any], company_domain: str) -> Contact:
        name = raw_contact.get('name', '').strip()
        title = raw_contact.get('title', '').strip()
        email = DataNormalizer._normalize_email(raw_contact.get('email', ''), company_domain)
        linkedin = raw_contact.get('linkedin', '') or raw_contact.get('linkedin_url', '')
        source = raw_contact.get('source', 'Unknown')
        
        if not name:
            return None
            
        # Ensure title is not empty
        if not title:
            title = "Professional"
            
        return Contact(
            name=name,
            title=title,
            email=email,
            linkedin=linkedin,
            source=source
        )
    
    @staticmethod
    def _normalize_email(email_input: str, company_domain: str) -> str:
        if not email_input:
            return ""
            
        email = email_input.lower().strip()
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if re.match(email_pattern, email):
            return email
        
        # If email is invalid but we have a domain, try to construct one
        if company_domain and '@' not in email and email:
            return f"{email}@{company_domain}"
            
        return ""
    

    