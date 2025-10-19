from typing import List
from models import Company, ICPConfig

class ConfidenceScorer:
    """Calculate confidence scores for companies"""
    
    @staticmethod
    def calculate_confidence_scores(companies: List[Company], icp_config: ICPConfig) -> List[Company]:
        print(f"📈 Calculating confidence scores for {len(companies)} companies...")
        
        scored_companies = []
        for company in companies:
            confidence_score = ConfidenceScorer._calculate_single_confidence(company, icp_config)
            company.confidence = round(confidence_score, 2)
            scored_companies.append(company)
        
        # Sort by confidence score
        scored_companies.sort(key=lambda x: x.confidence, reverse=True)
        return scored_companies
    
    @staticmethod
    def _calculate_single_confidence(company: Company, icp_config: ICPConfig) -> float:
        total_score = 0.0
        max_possible_score = 0.0
        
        # 1. Revenue match (30% weight) - HIGHER WEIGHT NOW
        revenue_score = ConfidenceScorer._calculate_revenue_score(company.revenue, icp_config)
        total_score += revenue_score * 0.30
        max_possible_score += 0.30
        
        # 2. Industry match (25% weight)
        industry_score = ConfidenceScorer._calculate_industry_score(company.industry, icp_config)
        total_score += industry_score * 0.25
        max_possible_score += 0.25
        
        # 3. Employee count match (20% weight)
        employee_score = ConfidenceScorer._calculate_employee_score(company.employee_count, icp_config)
        total_score += employee_score * 0.20
        max_possible_score += 0.20
        
        # 4. Signal matches (15% weight)
        signal_score = ConfidenceScorer._calculate_signal_score(company, icp_config)
        total_score += signal_score * 0.15
        max_possible_score += 0.15
        
        # 5. Data completeness (10% weight) - LOWER WEIGHT
        completeness_score = ConfidenceScorer._calculate_completeness_score(company)
        total_score += completeness_score * 0.10
        max_possible_score += 0.10
        
        if max_possible_score > 0:
            normalized_score = total_score / max_possible_score
        else:
            normalized_score = 0.0
            
        return min(normalized_score, 1.0)
    
    @staticmethod
    def _calculate_revenue_score(revenue: int, icp_config: ICPConfig) -> float:
        if revenue is None:
            return 0.2  # LOW score for missing revenue
            
        if icp_config.revenue_min is None or icp_config.revenue_max is None:
            return 0.8  # Good score if no revenue constraints
            
        # Perfect match within range
        if icp_config.revenue_min <= revenue <= icp_config.revenue_max:
            return 1.0
            
        # Close to range (within 50% - MORE FORGIVING)
        elif revenue < icp_config.revenue_min:
            if icp_config.revenue_min > 0:
                ratio = revenue / icp_config.revenue_min
                if ratio >= 0.5:  # Within 50% of minimum
                    return 0.7
                else:
                    return max(0.3, ratio)
            else:
                return 0.6
        else:  # revenue > icp_config.revenue_max
            if revenue > 0:
                ratio = icp_config.revenue_max / revenue
                if ratio >= 0.5:  # Within 50% of maximum
                    return 0.7
                else:
                    return max(0.3, ratio)
            else:
                return 0.6
    
    @staticmethod
    def _calculate_industry_score(industry: str, icp_config: ICPConfig) -> float:
        if not industry:
            return 0.2
            
        if not icp_config.industry:
            return 0.8
            
        industry_lower = industry.lower()
        target_industries = [ind.lower() for ind in icp_config.industry]
        
        # Exact match
        if industry_lower in target_industries:
            return 1.0
            
        # Partial match
        for target_industry in target_industries:
            if target_industry in industry_lower or industry_lower in target_industry:
                return 0.8
                
        return 0.3  # Some credit for having industry data
    
    @staticmethod
    def _calculate_employee_score(employee_count: int, icp_config: ICPConfig) -> float:
        if employee_count is None:
            return 0.3
            
        if icp_config.employee_count_min is None:
            return 0.7
            
        if employee_count >= icp_config.employee_count_min:
            return 1.0
        else:
            if icp_config.employee_count_min > 0:
                ratio = employee_count / icp_config.employee_count_min
                if ratio >= 0.6:  # More forgiving
                    return 0.6
                else:
                    return max(0.2, ratio * 0.8)
            else:
                return 0.5
    
    @staticmethod
    def _calculate_signal_score(company: Company, icp_config: ICPConfig) -> float:
        signal_score = 0.0
        signal_count = 0
        
        # Hiring signal (always valuable)
        signal_count += 1
        if company.signals.hiring_data_roles:
            signal_score += 1.0
        else:
            signal_score += 0.1
        
        # Funding signal
        signal_count += 1
        if company.signals.recent_funding:
            signal_score += 1.0
        else:
            signal_score += 0.3
        
        # Tech stack signal
        signal_count += 1
        if company.signals.tech_stack_matches:
            signal_score += 1.0
        else:
            signal_score += 0.4
        
        return signal_score / signal_count
    
    @staticmethod
    def _calculate_completeness_score(company: Company) -> float:
        factors = []
        
        # Company name (essential)
        factors.append(1.0 if company.company_name else 0.0)
        
        # Domain (important)
        factors.append(1.0 if company.domain else 0.0)
        
        # Revenue (valuable)
        factors.append(1.0 if company.revenue else 0.0)
        
        # Industry (important)
        factors.append(1.0 if company.industry else 0.0)
        
        # Employee count (valuable)
        factors.append(1.0 if company.employee_count else 0.0)
        
        # Contacts (very valuable)
        factors.append(min(1.0, len(company.contacts) / 3.0))
        
        return sum(factors) / len(factors)
        