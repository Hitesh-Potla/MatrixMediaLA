# Matrix Media CRM Workflow

This repository contains the automated lead processing and email curation workflow. 

## Architectural Decisions

### 1. Pydantic AI over LangGraph & Claude SDK
The core workflow engine has been explicitly chosen to be **Pydantic AI**. 
- **Lightweight & Sufficient**: It is highly lightweight and provides exactly what is needed for this workflow. 
- **Simplicity over Complexity**: It avoids the unnecessary overhead and boilerplate associated with heavier frameworks like the Claude SDK or LangGraph.
- **Strict Data Validation**: Pydantic AI natively enforces structured data (e.g., separating subject lines, specific body text, and generalized templates), removing the need for brittle manual string parsing.

### 2. Explicit Data Provisioning over Tool Calling
We have intentionally chosen **not** to equip the LLM with active web scraping tools. Instead, we extract the data via Playwright/BeautifulSoup first and provide the text explicitly to the model in the prompt. 
- **Avoids Complex Guardrails**: Giving the LLM control over web browsing would require extensive guardrails to prevent it from getting stuck in navigation loops, hallucinating URLs, or hitting unintended internal endpoints (SSRF).
- **No Infrastructure Overhead**: Whether utilizing the Model Context Protocol (MCP) or native tool-calling abstractions, building a robust tool registry adds heavy infrastructure overhead that is completely unnecessary for this pipeline.
- **Determinism and Speed**: Hardcoding the scraping step ensures the data extraction is deterministic, significantly faster, and much easier to debug than relying on an LLM to decide what to scrape.

## Overview

The `workflow.py` script executes an end-to-end process for each lead:
1. **Homepage Scraping (Mandatory)**: Always fetches the lead's homepage using Playwright and BeautifulSoup. This is a compulsory step for every lead.
2. **Route Selection**: Uses an LLM agent to select up to 3 highly relevant subpages to explore further.
3. **About Page Scraping (Mandatory if available)**: The system automatically checks for an about page (e.g., `/about`, `/about-us`, `/company`, `/who-we-are`, `/our-story`, `/our-team`) in the site's discovered routes. If found, it is force-included in the scrape list regardless of LLM selection.
4. **Deep Scraping**: Fetches the content from the selected subpages (including any force-included compulsory pages).
5. **Company Profiling**: Extracts structured company data (industry, location, employee count, contact info, etc.) from the scraped content using an LLM agent.
6. **Email Curation**: Generates a hyper-personalized cold email tailored to the prospect based on the scraped intelligence.
7. **Logging**: Successfully processed leads are saved to `emails.json` and `scraped_companies.json`, while any leads that fail to load are gracefully logged to `missed_contacts.json`.

## Usage

1. Ensure your `.env` file is present and contains your `GROQ_API_KEY`.
2. Activate your virtual environment and run the script:
   ```bash
   source .venv/bin/activate
   python workflow.py
   ```
