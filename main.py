import asyncio
import sys
import os

# Add src to path
sys.path.append('src')

from dotenv import load_dotenv
load_dotenv()

async def main():
    """Run the final working system"""
    try:
        from agent import ProspectSearchAgent
        from utils.config_loader import ConfigLoader
        
        print(" FINAL WORKING PROSPECT SEARCH SYSTEM")
        print("=" * 50)
        
        # Load ICP configuration
        config_loader = ConfigLoader()
        icp_config = config_loader.create_sample_icp()
        
        print(" TARGET ICP:")
        print(f"   Industries: {icp_config.industry}")
        
        # Initialize agent
        agent = ProspectSearchAgent(use_real_apis=True)
        
        # Run search (now includes financial data enrichment)
        print("\n🔍 Searching for companies...")
        companies = await agent.search(icp_config)
        
        if not companies:
            print(" No companies found")
            return
        
        # Enrich with contacts
        print(f"\n Enriching {len(companies)} companies with contacts...")
        companies_with_contacts = await agent.enrich_with_contacts(companies)
        
        # Save results
        agent.save_results(companies_with_contacts, "final_results.json")
        
        # Print summary
        agent.print_summary(companies_with_contacts)
        
        # Close sessions properly
        await agent.close_sessions()
        
        print("\n SYSTEM COMPLETED SUCCESSFULLY!")
        
    except Exception as e:
        print(f" Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())