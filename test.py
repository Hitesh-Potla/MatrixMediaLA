from core import process_single_lead

response = process_single_lead(
    company_name="OpenAI",
    website="https://openai.com",
    email="contact@openai.com",
    contact_name="Sam"
)

print(response.email_draft.specific_body)