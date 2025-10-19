from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class Contact(BaseModel):
    name: str
    title: str
    email: Optional[str] = None
    linkedin: Optional[str] = None
    source: Optional[str] = None

class CompanySignals(BaseModel):
    recent_funding: Optional[bool] = False
    hiring_data_roles: Optional[bool] = False
    tech_stack_matches: Optional[bool] = False
    growth_indicator: Optional[bool] = False
    job_title: Optional[str] = None
    job_description: Optional[str] = None

class Company(BaseModel):
    company_name: str
    domain: str
    revenue: Optional[int] = None
    industry: Optional[str] = None
    employee_count: Optional[int] = None
    location: Optional[str] = None
    funding_stage: Optional[str] = None
    sector: Optional[str] = None
    market_cap: Optional[int] = None
    is_public_company: Optional[bool] = False
    contacts: List[Contact] = []
    signals: CompanySignals = CompanySignals()
    source: List[str] = []
    confidence: float = 0.0

class ICPConfig(BaseModel):
    revenue_min: Optional[int] = None
    revenue_max: Optional[int] = None
    industry: List[str] = []
    geography: List[str] = []
    employee_count_min: Optional[int] = None
    employee_count_max: Optional[int] = None
    keywords: List[str] = []
    signals: Dict[str, Any] = {}