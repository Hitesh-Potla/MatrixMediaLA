# Matrix Media CRM - Lead Generation Automation

This repository contains an advanced **Lead Generation Automation** project tailored for Matrix Media CRM. It is designed to automatically scrape, process, and analyze prospect websites from a list of leads, extracting valuable company intelligence and curating hyper-personalized cold emails for outreach.

## How It Works

The `workflow.py` script executes an end-to-end automated process for each lead:
1. **Homepage Scraping (Mandatory)**: Fetches the lead's homepage using Playwright and BeautifulSoup to extract initial text and discover available navigation routes. This is a compulsory step for every lead.
2. **Route Selection**: Uses an LLM agent to evaluate the discovered routes and intelligently select the most highly relevant subpages (such as `/pricing`, `/services`) to explore further, based on our company's expertise.
3. **About Page Scraping (Mandatory if available)**: The system automatically checks for an "about" or "company" page (e.g., `/about`, `/about-us`, `/team`, `/our-story`) in the discovered routes. If found, it is force-included in the deep scrape list to ensure we always gather fundamental company info.
4. **Deep Scraping**: Fetches the text content from the selected high-value subpages (including any force-included compulsory pages).
5. **Company Profiling**: Feeds the combined scraped content into an LLM agent to extract structured company data (industry, location, employee count, technical interests, and contact info).
6. **Email Curation**: Uses another LLM agent to generate a hyper-personalized, context-aware cold email tailored specifically to the prospect, bridging their needs with our services.
7. **Resilience & State Management**: Supports pausing and resuming via `tracker_state.json`, and automatically retries requests if rate-limited by the LLM API.
8. **Logging**: Successfully processed leads are structured and saved to `emails.json` and `scraped_companies.json`, while leads that fail to load or have no content are gracefully logged to `missed_contacts.json`.

## Architectural Decisions

### 1. Pydantic AI over LangGraph & Claude SDK
The core workflow engine has been explicitly chosen to be **Pydantic AI**. 
- **Lightweight & Sufficient**: It is highly lightweight and provides exactly what is needed for this workflow without heavy abstractions.
- **Simplicity over Complexity**: It avoids the unnecessary overhead and boilerplate associated with heavier frameworks like LangGraph.
- **Strict Data Validation**: Pydantic AI natively enforces structured data parsing via Pydantic models (e.g., ensuring output matches strict JSON schemas for emails and company profiles), removing the need for brittle manual string parsing.

### 2. Explicit Data Provisioning over Tool Calling
We have intentionally chosen **not** to equip the LLM with active web scraping tools or browser agents. Instead, we extract the data via Playwright/BeautifulSoup first and provide the text explicitly to the model in the prompt. 
- **Avoids Complex Guardrails**: Giving the LLM direct control over web browsing would require extensive guardrails to prevent it from getting stuck in navigation loops or hallucinating URLs.
- **No Infrastructure Overhead**: Building a robust tool registry or MCP server adds heavy infrastructure overhead that is completely unnecessary for this deterministic pipeline.
- **Determinism and Speed**: Hardcoding the scraping step ensures the data extraction is highly predictable, significantly faster, and much easier to debug than relying on an LLM to decide what to click or scrape.

## Setup & Usage

1. **Install Dependencies**: Install the required Python packages (e.g., `playwright`, `beautifulsoup4`, `pandas`, `pydantic-ai`). Make sure to install Playwright browsers as well (`playwright install chromium`).
2. **Environment Variables**: Ensure your `.env` file is present in the root directory and contains your `GROQ_API_KEY` (and `LLM_MODEL` if configured).
3. **Input Data**: Provide your leads in `sample_raw_excel.xlsx` and place your company's pitch or capabilities in `expertise.txt`.
4. **Run the Script**:
   ```bash
   source .venv/bin/activate
   python workflow.py
   ```
