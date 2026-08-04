# Matrix Media CRM - Lead Generation API

This repository contains an advanced **Lead Generation Automation API** tailored for Matrix Media CRM. It is designed to automatically scrape, process, and analyze prospect websites when provided with a company's details, extracting valuable company intelligence and curating hyper-personalized cold emails for outreach.

The system is exposed as a Fast API service that receives a JSON payload and returns a strictly typed Pydantic response.

## How It Works

The `/process-lead` endpoint executes an end-to-end automated process for a single lead:
1. **Homepage Scraping (Mandatory)**: Fetches the lead's homepage using Playwright and BeautifulSoup to extract initial text and discover available navigation routes.
2. **Route Selection**: Uses an LLM agent to evaluate the discovered routes and intelligently select the most highly relevant subpages (such as `/pricing`, `/services`) to explore further, based on our company's expertise. The "about us" page is always prioritized.
3. **Deep Scraping**: Fetches the text content from the selected high-value subpages.
4. **Company Profiling**: Feeds the combined scraped content into an LLM agent to extract structured company data (industry, location, employee count, technical interests, and contact info).
5. **Email Curation**: Uses another LLM agent to generate a hyper-personalized, context-aware cold email tailored specifically to the prospect, bridging their needs with our services.
6. **Strict Output**: Returns a validated JSON response built entirely from Pydantic models (`LeadResponse`).

## Architectural Decisions

### 1. FastAPI + Pydantic AI
- **FastAPI Integration**: Transformed the pipeline from a local batch processing script into an accessible API service to integrate seamlessly with existing CRM tools.
- **Pydantic AI**: Natively enforces structured data parsing via Pydantic models (e.g., ensuring output matches strict JSON schemas for emails and company profiles), removing the need for brittle manual string parsing.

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
3. **Input Data**: Place your company's pitch or capabilities in `expertise.txt`. This file will be read on server startup.

## How to Start and Test the API

1. **Start the API Server**:
   Run the Uvicorn server to host the FastAPI application:
   ```bash
   uvicorn api:app --reload
   ```

2. **Test the API**:
   
   **Option A: Using the Interactive Swagger UI**
   - Open your browser and navigate to: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - Click on the `POST /process-lead` endpoint and click **"Try it out"**.
   - Provide the requested JSON payload:
     ```json
     {
       "company_name": "OpenAI",
       "website": "https://openai.com",
       "email": "contact@openai.com",
       "contact_name": "Sam"
     }
     ```
   - Click **"Execute"** to view the generated `LeadResponse`.

   **Option B: Using cURL**
   Open a new terminal window and run:
   ```bash
   curl -X 'POST' \
     'http://127.0.0.1:8000/process-lead' \
     -H 'accept: application/json' \
     -H 'Content-Type: application/json' \
     -d '{
     "company_name": "OpenAI",
     "website": "https://openai.com",
     "email": "contact@openai.com",
     "contact_name": "Sam"
   }'
   ```
