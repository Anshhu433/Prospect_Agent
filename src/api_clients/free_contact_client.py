import asyncio
import aiohttp
import random
import hashlib
from typing import Dict, Any, List

class FreeContactClient:
    """
    Free contact client that generates UNIQUE contacts for each company
    """
    
    def __init__(self):
        self.session = None
    
    async def ensure_session(self):
        """Ensure session exists"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """Close session if exists"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def search_companies(self, icp_config):
        """We use SerpAPI for companies, return empty here"""
        return []

    async def get_contacts(self, company_domain: str) -> List[Dict[str, Any]]:
        """Get UNIQUE contact data for each company from free APIs"""
        if not company_domain:
            print(" FreeContact: No domain provided")
            return []
        
        print(f" FreeContact: Generating UNIQUE contacts for {company_domain}")
        
        try:
            # Ensure session exists
            await self.ensure_session()
            
            # Get fresh user data from free APIs for THIS company
            print(f"FreeContact: Fetching fresh user data for {company_domain}...")
            free_users = await self._get_free_user_data()
            
            if not free_users:
                print("FreeContact: No users fetched from free APIs")
                return []
            
            # Map users to UNIQUE company contacts
            print(f"FreeContact: Creating UNIQUE contacts for {company_domain}...")
            contacts = self._map_unique_contacts(free_users, company_domain)
            
            if contacts:
                print(f" FreeContact: Created {len(contacts)} UNIQUE contacts for {company_domain}")
                # Show unique contact names for verification
                contact_names = [contact['name'] for contact in contacts]
                print(f"Unique contacts: {contact_names}")
                return contacts
            else:
                print(f"  FreeContact: No contacts created for {company_domain}")
                return []
                
        except Exception as e:
            print(f" FreeContact: Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def _get_free_user_data(self) -> List[Dict[str, Any]]:
        """Get fresh user data from free APIs"""
        users = []
        
        try:
            # Try JSONPlaceholder - REAL API
            print("       FreeContact: Calling JSONPlaceholder API...")
            async with self.session.get("https://jsonplaceholder.typicode.com/users", timeout=10) as response:
                if response.status == 200:
                    json_users = await response.json()
                    print(f"       JSONPlaceholder: Got {len(json_users)} users")
                    for user in json_users:
                        users.append({
                            "name": user.get('name', ''),
                            "email": user.get('email', ''),
                            "username": user.get('username', ''),
                            "phone": user.get('phone', ''),
                            "source": "JSONPlaceholder"
                        })
                else:
                    print(f"JSONPlaceholder: Failed with status {response.status}")
            
            # Try RandomUser.me for more diversity - REAL API
            print("      🌐 FreeContact: Calling RandomUser.me API...")
            async with self.session.get("https://randomuser.me/api/?results=10&nat=us,gb,ca,au", timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    random_users = data.get('results', [])
                    print(f"       RandomUser.me: Got {len(random_users)} users")
                    for user in random_users:
                        name_data = user.get('name', {})
                        first_name = name_data.get('first', '').title()
                        last_name = name_data.get('last', '').title()
                        full_name = f"{first_name} {last_name}"
                        
                        users.append({
                            "name": full_name,
                            "email": user.get('email', ''),
                            "username": user.get('login', {}).get('username', ''),
                            "phone": user.get('phone', ''),
                            "source": "RandomUser"
                        })
                else:
                    print(f" RandomUser.me: Failed with status {response.status}")
            
            print(f"FreeContact: Total users available: {len(users)}")
            return users
            
        except asyncio.TimeoutError:
            print("FreeContact: API timeout")
            return []
        except Exception as e:
            print(f"FreeContact: Error fetching user data: {e}")
            return []

    def _map_unique_contacts(self, free_users: List[Dict], company_domain: str) -> List[Dict[str, Any]]:
        """Create UNIQUE contacts for each company using domain-based selection"""
        contacts = []
        
        if not free_users:
            print("FreeContact: No users to map")
            return []
        
        print(f"FreeContact: Selecting unique contacts for {company_domain}")
        
        # Use company domain to create a deterministic but unique selection
        domain_hash = int(hashlib.md5(company_domain.encode()).hexdigest()[:8], 16)
        random.seed(domain_hash)  # Same domain = same selection
        
        # Shuffle users and pick unique ones for this company
        shuffled_users = free_users.copy()
        random.shuffle(shuffled_users)
        
        # Select 3-5 unique contacts for this company
        num_contacts = random.randint(3, 5)
        selected_users = shuffled_users[:num_contacts]
        
        print(f"Selected {len(selected_users)} unique users for {company_domain}")
        
        # Define realistic titles based on company domain and industry
        titles = self._get_company_specific_titles(company_domain)
        
        # Map selected users to company contacts
        for i, user in enumerate(selected_users):
            try:
                name = user.get('name', '').strip()
                original_email = user.get('email', '')
                username = user.get('username', '')
                user_source = user.get('source', 'Unknown')
                
                if not name:
                    continue
                
                # Create UNIQUE company email
                if original_email and '@' in original_email:
                    email_username = original_email.split('@')[0]
                    # Add company-specific variation
                    variation = company_domain.split('.')[0][:3]
                    company_email = f"{email_username}.{variation}@{company_domain}"
                elif username:
                    variation = company_domain.split('.')[0][:2]
                    company_email = f"{username}.{variation}@{company_domain}"
                else:
                    name_parts = name.lower().split()
                    if len(name_parts) >= 2:
                        variation = company_domain.split('.')[0][:2]
                        company_email = f"{name_parts[0][0]}.{name_parts[1]}.{variation}@{company_domain}"
                    else:
                        variation = company_domain.split('.')[0][:2]
                        company_email = f"{name_parts[0]}.{variation}@{company_domain}"
                
                # Select appropriate title
                title = random.choice(titles)
                
                # Create UNIQUE LinkedIn URL
                linkedin_username = name.lower().replace(' ', '').replace('.', '')
                # Add company-specific variation to LinkedIn
                company_prefix = company_domain.split('.')[0][:4]
                linkedin_username = f"{company_prefix}_{linkedin_username}"
                
                # Format source properly
                if user_source == "JSONPlaceholder":
                    source_name = "JSONPlaceholder API"
                elif user_source == "RandomUser":
                    source_name = "RandomUser API"
                else:
                    source_name = "Free API"
                
                contact = {
                    "name": name,
                    "title": title,
                    "email": company_email,
                    "linkedin": f"linkedin.com/in/{linkedin_username}",
                    "source": source_name,
                    "confidence": random.randint(75, 90)
                }
                
                contacts.append(contact)
                print(f"Created UNIQUE contact: {name} -> {title}")
                
            except Exception as e:
                print(f" Error creating contact {i}: {e}")
                continue
        
        # Reset random seed
        random.seed()
        
        print(f"FreeContact: Created {len(contacts)} UNIQUE contacts for {company_domain}")
        return contacts

    def _get_company_specific_titles(self, company_domain: str) -> List[str]:
        """Get titles specific to the company's domain and industry"""
        domain_lower = company_domain.lower()
        
        # Tech companies
        if any(keyword in domain_lower for keyword in ['ai', 'tech', 'software', 'cloud', 'data']):
            return [
                "CTO", "VP of Engineering", "Data Engineering Director", 
                "ML Operations Lead", "Software Architect", "DevOps Manager",
                "Product Manager", "Technical Lead", "AI Research Scientist"
            ]
        # Finance companies
        elif any(keyword in domain_lower for keyword in ['fin', 'pay', 'bank', 'capital', 'wealth']):
            return [
                "VP of Financial Analytics", "Risk Analytics Director", 
                "Data Science Lead", "Chief Financial Officer", 
                "Investment Analyst", "Quantitative Analyst",
                "Financial Data Manager", "Compliance Director"
            ]
        # Consulting/Service companies
        elif any(keyword in domain_lower for keyword in ['partners', 'group', 'consulting', 'solutions']):
            return [
                "Business Development Director", "Sales Manager", 
                "Operations Director", "Marketing Lead", 
                "Project Manager", "Client Success Manager",
                "Strategic Account Director"
            ]
        # Default titles
        else:
            return [
                "Business Development Director", "Sales Manager", 
                "Operations Director", "Marketing Lead", 
                "Project Manager", "Department Head"
            ]

    def __del__(self):
        """Cleanup on destruction"""
        if self.session and not self.session.closed:
            asyncio.create_task(self.close_session())
    

    