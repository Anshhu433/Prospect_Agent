from typing import List, Dict, Any
from models import Company, Contact
from rapidfuzz import fuzz
import re

class Deduplicator:
    """Deduplicate companies and contacts from real API sources"""
    
    @staticmethod
    def deduplicate_companies(companies: List[Company]) -> List[Company]:
        if not companies:
            return []
        
        print(f"Starting deduplication of {len(companies)} companies...")
        
        # Group by domain first (most reliable identifier)
        domain_groups = {}
        no_domain_companies = []
        
        for company in companies:
            if company.domain and company.domain != "unknown":
                clean_domain = Deduplicator._clean_domain(company.domain)
                if clean_domain not in domain_groups:
                    domain_groups[clean_domain] = []
                domain_groups[clean_domain].append(company)
            else:
                no_domain_companies.append(company)
        
        # Merge companies with same domain
        merged_companies = []
        for domain, domain_companies in domain_groups.items():
            if len(domain_companies) == 1:
                merged_companies.append(domain_companies[0])
            else:
                merged_company = Deduplicator._merge_companies(domain_companies)
                merged_companies.append(merged_company)
        
        # Handle companies without domains using fuzzy matching
        if no_domain_companies:
            deduplicated_no_domain = Deduplicator._deduplicate_by_multiple_attributes(no_domain_companies)
            merged_companies.extend(deduplicated_no_domain)
        
        # Final deduplication pass
        final_companies = Deduplicator._final_deduplication_pass(merged_companies)
        
        print(f"Deduplication complete: {len(companies)} -> {len(final_companies)} companies")
        return final_companies
    
    @staticmethod
    def _clean_domain(domain: str) -> str:
        """Clean and normalize domain name"""
        if not domain:
            return ""
        
        domain = domain.lower().strip()
        domain = re.sub(r'^https?://', '', domain)
        domain = re.sub(r'^www\.', '', domain)
        domain = re.sub(r'/.*$', '', domain)
        
        return domain
    
    @staticmethod
    def _deduplicate_by_multiple_attributes(companies: List[Company]) -> List[Company]:
        """Deduplicate companies using fuzzy matching on name and industry"""
        final_companies = []
        processed_indices = set()
        
        for i, company in enumerate(companies):
            if i in processed_indices:
                continue
            
            similar_companies = [company]
            
            for j, other_company in enumerate(companies[i+1:], i+1):
                if j in processed_indices:
                    continue
                
                similarity = Deduplicator._calculate_company_similarity(company, other_company)
                if similarity > 75:  # High similarity threshold
                    similar_companies.append(other_company)
                    processed_indices.add(j)
            
            if len(similar_companies) > 1:
                merged_company = Deduplicator._merge_companies(similar_companies)
                final_companies.append(merged_company)
            else:
                final_companies.append(company)
            
            processed_indices.add(i)
        
        return final_companies
    
    @staticmethod
    def _final_deduplication_pass(companies: List[Company]) -> List[Company]:
        """Final pass to catch any remaining duplicates"""
        final_companies = []
        seen_combinations = set()
        
        for company in companies:
            company_key = Deduplicator._create_company_key(company)
            if company_key not in seen_combinations:
                final_companies.append(company)
                seen_combinations.add(company_key)
        
        return final_companies
    
    @staticmethod
    def _create_company_key(company: Company) -> str:
        """Create a unique key for company identification"""
        name_part = company.company_name.lower().strip() if company.company_name else ""
        domain_part = company.domain.lower().strip() if company.domain else ""
        
        # Remove special characters for better matching
        name_part = re.sub(r'[^a-z0-9]', '', name_part)
        domain_part = re.sub(r'[^a-z0-9.]', '', domain_part)
        
        return f"{name_part}|{domain_part}"
    
    @staticmethod
    def _merge_companies(companies: List[Company]) -> Company:
        """Merge multiple company records into one"""
        if not companies:
            return None
        
        # Use the most complete company as base
        base_company = max(companies, key=lambda c: Deduplicator._company_completeness_score(c))
        
        # Merge all sources
        all_sources = set(base_company.source)
        all_contacts = base_company.contacts.copy()
        
        for company in companies:
            if company is base_company:
                continue
            
            all_sources.update(company.source)
            all_contacts.extend(company.contacts)
            
            # Merge revenue (use higher if both present)
            if not base_company.revenue and company.revenue:
                base_company.revenue = company.revenue
            elif base_company.revenue and company.revenue:
                if company.revenue > base_company.revenue and company.revenue < 1000000000:  # Sanity check
                    base_company.revenue = company.revenue
            
            # Merge employee count (use higher if both present)
            if not base_company.employee_count and company.employee_count:
                base_company.employee_count = company.employee_count
            elif base_company.employee_count and company.employee_count:
                if company.employee_count > base_company.employee_count:
                    base_company.employee_count = company.employee_count
            
            # Merge industry (use more specific if available)
            if not base_company.industry or base_company.industry == "Unknown":
                base_company.industry = company.industry
            elif base_company.industry and company.industry and company.industry != "Unknown":
                if len(company.industry) > len(base_company.industry):
                    base_company.industry = company.industry
            
            # Merge signals
            base_company.signals.recent_funding = (
                base_company.signals.recent_funding or company.signals.recent_funding
            )
            base_company.signals.hiring_data_roles = (
                base_company.signals.hiring_data_roles or company.signals.hiring_data_roles
            )
        
        # Deduplicate contacts
        base_company.contacts = Deduplicator._deduplicate_contacts(all_contacts)
        base_company.source = list(all_sources)
        
        return base_company
    
    @staticmethod
    def _company_completeness_score(company: Company) -> int:
        """Score company completeness for merging priority"""
        score = 0
        if company.company_name:
            score += 2
        if company.domain:
            score += 3
        if company.revenue:
            score += 2
        if company.employee_count:
            score += 2
        if company.industry and company.industry != "Unknown":
            score += 2
        if company.contacts:
            score += len(company.contacts)
        
        return score
    
    @staticmethod
    def _calculate_company_similarity(company1: Company, company2: Company) -> float:
        """Calculate similarity between two companies"""
        # Exact domain match = very high similarity
        if company1.domain and company2.domain and company1.domain == company2.domain:
            return 95.0
        
        # Name similarity
        name_similarity = fuzz.token_set_ratio(
            company1.company_name.lower(),
            company2.company_name.lower()
        )
        
        # Partial name similarity (for cases like "Inc" vs "Inc.")
        name_partial_similarity = fuzz.partial_ratio(
            company1.company_name.lower(),
            company2.company_name.lower()
        )
        
        name_score = max(name_similarity, name_partial_similarity)
        
        # Industry similarity
        industry_similarity = 0
        if company1.industry and company2.industry:
            if company1.industry == company2.industry:
                industry_similarity = 100
            else:
                industry_similarity = fuzz.partial_ratio(
                    company1.industry.lower(),
                    company2.industry.lower()
                )
        
        # Weighted combination
        total_similarity = (name_score * 0.7 + industry_similarity * 0.3)
        
        return total_similarity
    
    @staticmethod
    def _deduplicate_contacts(contacts: List[Contact]) -> List[Contact]:
        """Deduplicate contacts by email and name similarity"""
        if not contacts:
            return []
        
        # Group by email first
        email_groups = {}
        contacts_without_email = []
        
        for contact in contacts:
            if contact.email:
                clean_email = contact.email.lower().strip()
                if clean_email not in email_groups:
                    email_groups[clean_email] = []
                email_groups[clean_email].append(contact)
            else:
                contacts_without_email.append(contact)
        
        # Merge contacts with same email
        merged_contacts = []
        for email, email_contacts in email_groups.items():
            if len(email_contacts) == 1:
                merged_contacts.append(email_contacts[0])
            else:
                merged_contact = Deduplicator._merge_contacts(email_contacts)
                merged_contacts.append(merged_contact)
        
        # Handle contacts without email using name similarity
        if contacts_without_email:
            deduplicated_no_email = Deduplicator._deduplicate_contacts_by_name_and_title(contacts_without_email)
            merged_contacts.extend(deduplicated_no_email)
        
        return merged_contacts
    
    @staticmethod
    def _deduplicate_contacts_by_name_and_title(contacts: List[Contact]) -> List[Contact]:
        """Deduplicate contacts using name and title similarity"""
        final_contacts = []
        processed_indices = set()
        
        for i, contact in enumerate(contacts):
            if i in processed_indices:
                continue
            
            similar_contacts = [contact]
            
            for j, other_contact in enumerate(contacts[i+1:], i+1):
                if j in processed_indices:
                    continue
                
                name_similarity = fuzz.ratio(contact.name.lower(), other_contact.name.lower())
                title_similarity = fuzz.token_set_ratio(contact.title.lower(), other_contact.title.lower())
                
                if name_similarity > 90 and title_similarity > 60:
                    similar_contacts.append(other_contact)
                    processed_indices.add(j)
            
            if len(similar_contacts) > 1:
                merged_contact = Deduplicator._merge_contacts(similar_contacts)
                final_contacts.append(merged_contact)
            else:
                final_contacts.append(contact)
            
            processed_indices.add(i)
        
        return final_contacts
    
    @staticmethod
    def _merge_contacts(contacts: List[Contact]) -> Contact:
        """Merge multiple contact records into one"""
        if not contacts:
            return None
        
        # Use the highest quality contact as base
        base_contact = max(contacts, key=lambda c: Deduplicator._contact_quality_score(c))
        
        for contact in contacts:
            if contact is base_contact:
                continue
            
            # Merge email (prefer Apollo emails)
            if not base_contact.email and contact.email:
                base_contact.email = contact.email
            elif base_contact.email and contact.email:
                if "Apollo" in contact.source and "Apollo" not in base_contact.source:
                    base_contact.email = contact.email
            
            # Merge LinkedIn
            if not base_contact.linkedin and contact.linkedin:
                base_contact.linkedin = contact.linkedin
            
            # Merge title (use longer/more descriptive)
            if not base_contact.title or len(contact.title) > len(base_contact.title):
                base_contact.title = contact.title
        
        # Merge sources
        all_sources = set()
        for contact in contacts:
            if contact.source:
                if isinstance(contact.source, list):
                    all_sources.update(contact.source)
                else:
                    all_sources.add(contact.source)
        
        base_contact.source = list(all_sources) if all_sources else "Multiple"
        
        return base_contact
    
    @staticmethod
    def _contact_quality_score(contact: Contact) -> int:
        """Score contact quality for merging priority"""
        score = 0
        if contact.name:
            score += 2
        if contact.title:
            score += 2
        if contact.email:
            score += 3
            if '@' in contact.email and '.' in contact.email:
                score += 1
        if contact.linkedin:
            score += 2
        
        return score