from core import process_single_lead
import json

def test_pipeline():
    print("Initializing test for Matrix Media CRM Pipeline...")
    
    # Define sample lead parameters
    company_name = "OpenAI"
    website = "https://openai.com"
    email = "contact@openai.com"
    contact_name = "Sam"
    
    print(f"\nProcessing Lead: {company_name}")
    print("-" * 40)
    
    # Process the lead
    response = process_single_lead(
        company_name=company_name,
        website=website,
        email=email,
        contact_name=contact_name
    )
    
    print("\n" + "=" * 40)
    print("PIPELINE RESULT")
    print("=" * 40)
    
    # Output is a strict Pydantic LeadResponse object
    if response.company_profile and response.email_draft:
        print("\n[ COMPANY PROFILE ]")
        print(f"Industry: {response.company_profile.industry}")
        print(f"Location: {response.company_profile.location}")
        print(f"Employees: {response.company_profile.employee_count}")
        print(f"Summary: {response.company_profile.summary}")
        
        print("\n[ GENERATED EMAIL ]")
        print(f"Subject: {response.email_draft.specific_subject}")
        print("-" * 40)
        print(response.email_draft.specific_body)
    else:
        print(f"Failed to process lead (no profile/draft was generated).")

if __name__ == "__main__":
    test_pipeline()
