import yaml
import json
from typing import Dict, Any

# Import models directly
try:
    from models import ICPConfig
except ImportError:
    # Fallback for different import structure
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
    from models import ICPConfig

class ConfigLoader:
    @staticmethod
    def load_icp_config(file_path: str) -> ICPConfig:
        """Load ICP configuration from YAML or JSON file"""
        try:
            with open(file_path, 'r') as file:
                if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                    config_data = yaml.safe_load(file)
                elif file_path.endswith('.json'):
                    config_data = json.load(file)
                else:
                    raise ValueError("Unsupported file format. Use YAML or JSON")
            
            return ICPConfig(**config_data)
        
        except Exception as e:
            raise Exception(f"Error loading ICP config: {str(e)}")

    @staticmethod
    def create_sample_icp():
        """Create a sample ICP configuration"""
        sample_icp = {
            "revenue_min": 20000000,
            "revenue_max": 200000000,
            "industry": ["B2B Software", "FinTech"],
            "geography": ["USA"],
            "employee_count_min": 100,
            "keywords": ["AI", "data analytics", "automation", "machine learning"],
            "signals": {
                "funding": True,
                "hiring_data_roles": True,
                "tech_stack": ["Snowflake", "AWS"]
            }
        }
        return ICPConfig(**sample_icp)