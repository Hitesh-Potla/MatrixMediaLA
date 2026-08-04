# Matrix Media CRM - Lead Generation 

This repository contains an advanced **Lead Generation Automation** pipeline tailored for Matrix Media CRM. It is designed to automatically scrape, process, and analyze prospect websites when provided with a company's details, extracting valuable company intelligence and curating hyper-personalized cold emails for outreach.

The system is exposed as a single Python function that accepts company parameters and returns a strictly typed Pydantic response.

## How It Works

The `process_single_lead` function in `core.py` executes an end-to-end automated process for a single lead:
1. **Homepage Scraping (Mandatory)**: Fetches the lead's homepage using Playwright and BeautifulSoup to extract initial text and discover available navigation routes.
2. **Route Selection**: Uses an LLM agent to evaluate the discovered routes and intelligently select the most highly relevant subpages (such as `/pricing`, `/services`) to explore further, based on our company's expertise. The "about us" page is always prioritized.
3. **Deep Scraping**: Fetches the text content from the selected high-value subpages.
4. **Company Profiling**: Feeds the combined scraped content into an LLM agent to extract structured company data (industry, location, employee count, technical interests, and contact info).
5. **Email Curation**: Uses another LLM agent to generate a hyper-personalized, context-aware cold email tailored specifically to the prospect, bridging their needs with our services.
6. **Strict Output**: Returns a validated Python object built entirely from Pydantic models (`LeadResponse`).

## Architectural Decisions

### 1. Pydantic AI
- **Pydantic AI**: Natively enforces structured data parsing via Pydantic models (e.g., ensuring output matches strict schemas for emails and company profiles), removing the need for brittle manual string parsing.

### 2. Explicit Data Provisioning over Tool Calling
We have intentionally chosen **not** to equip the LLM with active web scraping tools or browser agents. Instead, we extract the data via Playwright/BeautifulSoup first and provide the text explicitly to the model in the prompt. 
- **Avoids Complex Guardrails**: Giving the LLM direct control over web browsing would require extensive guardrails to prevent it from getting stuck in navigation loops or hallucinating URLs.
- **Determinism and Speed**: Hardcoding the scraping step ensures the data extraction is highly predictable, significantly faster, and much easier to debug.

## Setup & Usage

1. **Install Dependencies**: Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
2. **Environment Variables**: Ensure your `.env` file is present in the root directory and contains your `GROQ_API_KEY` (and `LLM_MODEL` if configured).
3. **Input Data**: Place your company's pitch or capabilities in `expertise.txt`. This file is read automatically.

## How to Test and Run the Pipeline

I have included a dedicated `test_pipeline.py` script that you can run out of the box to see it in action. Simply run:
```bash
python test_pipeline.py
```

Alternatively, you can invoke the pipeline programmatically in your own Python scripts by importing the `process_single_lead` function from `core.py`:

```python
from core import process_single_lead

# Define the lead parameters
company_name = "OpenAI"
website = "https://openai.com"
email = "contact@openai.com"
contact_name = "Sam"

# Process the lead
response = process_single_lead(
    company_name=company_name,
    website=website,
    email=email,
    contact_name=contact_name
)

# Output is a strict Pydantic LeadResponse object
if response.status == "success":
    print("Industry:", response.company_profile.industry)
    print("Subject Line:", response.email_draft.specific_subject)
    print("Email Body:", response.email_draft.specific_body)
else:
    print("Failed to process lead:", response.message)
```
