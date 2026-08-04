
import json
import os
import re
import time
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

from pydantic_ai import Agent

from models import RouteSelection, EmailDraft, ContactInfo, CompanyProfile, LeadResponse
from prompts import ROUTE_SELECTOR_PROMPT, EMAIL_CURATOR_PROMPT, COMPANY_PROFILER_PROMPT

# Load expertise content on startup
EXPERTISE_FILE = "expertise.txt"
if os.path.exists(EXPERTISE_FILE):
    with open(EXPERTISE_FILE, "r") as f:
        EXPERTISE_CONTENT = f.read()
else:
    EXPERTISE_CONTENT = ""

# Load environment variables (like GROQ_API_KEY)
load_dotenv()

# Load LLM model from config
LLM_MODEL = os.getenv("LLM_MODEL")

# Define Pydantic AI Agents using Groq models

route_selector_agent = Agent(
    LLM_MODEL,
    output_type=RouteSelection,
    retries=3,
    system_prompt=ROUTE_SELECTOR_PROMPT
)

email_curator_agent = Agent(
    LLM_MODEL,
    output_type=EmailDraft,
    retries=3,
    system_prompt=EMAIL_CURATOR_PROMPT
)

company_profiler_agent = Agent(
    LLM_MODEL,
    output_type=CompanyProfile,
    retries=5,
    system_prompt=COMPANY_PROFILER_PROMPT
)


def _parse_company_profile(raw_exception: Exception, company: str, website: str) -> Dict[str, Any]:
    """
    Fallback parser: extract JSON from LLM responses wrapped in XML/function tags.
    
    Args:
        raw_exception (Exception): The exception raised during parsing that contains the raw string.
        company (str): The name of the company.
        website (str): The website URL of the company.
        
    Returns:
        Dict[str, Any]: The extracted company profile as a dictionary, or an empty profile if parsing fails.
    """
    error_str = str(raw_exception)
    # Try to extract JSON from <function=...>{...}</function> wrappers
    match = re.search(r'\{[\s\S]*\}', error_str)
    if match:
        try:
            data = json.loads(match.group())
            # Normalize contact_info keys to match our schema
            contact_raw = data.get("contact_info", {})
            if not isinstance(contact_raw, dict):
                contact_raw = {}
            contact = {
                "email": contact_raw.get("email"),
                "phone": contact_raw.get("phone"),
                "address": contact_raw.get("address"),
                "social_media": contact_raw.get("social_media") or contact_raw.get("social_media_links"),
            }
            # Convert string "null" to actual None
            for k, v in contact.items():
                if v == "null":
                    contact[k] = None
            return {
                "company_name": company,
                "website": website,
                "industry": data.get("industry") if data.get("industry") != "null" else None,
                "employee_count": data.get("employee_count") if data.get("employee_count") != "null" else None,
                "location": data.get("location") if data.get("location") != "null" else None,
                "interested_fields": data.get("interested_fields"),
                "contact_info": contact,
                "summary": data.get("summary") if data.get("summary") != "null" else None,
            }
        except (json.JSONDecodeError, KeyError):
            pass
    # If all parsing fails, return empty profile
    print(f"  WARNING: Could not parse profiler output, using empty profile.")
    return {
        "company_name": company,
        "website": website,
        "industry": None,
        "employee_count": None,
        "location": None,
        "interested_fields": None,
        "contact_info": {"email": None, "phone": None, "address": None, "social_media": None},
        "summary": None,
    }


def process_single_lead(company_name: str, website: str, email: str = None, contact_name: str = None) -> LeadResponse:
    """
    Process a single lead to extract company profile and curate a personalized email.
    
    Args:
        company_name (str): Name of the company.
        website (str): The website URL of the company.
        email (str, optional): Contact email address.
        contact_name (str, optional): Name of the contact person.
        
    Returns:
        LeadResponse: A Pydantic model containing the generated email data and company profile, or a 'status' key if missed.
    """
    website = website.strip()
    website = re.sub(r'^.*?://', 'https://', website)
    if not website.startswith('http'):
        website = 'https://' + website
    
    contact_name = contact_name or "There"

    # 1. Scrape Homepage
    print(f"\n--- Processing Lead: {company_name} ---")
    print(f"Scraping homepage: {website}")
    page_text = ""
    routes = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
        )
        try:
            page = context.new_page()
            page.goto(website, timeout=60000, wait_until="domcontentloaded")
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass  # Content is already usable after domcontentloaded
            page.wait_for_timeout(3000)  # Let JS render content
            soup = BeautifulSoup(page.content(), 'html.parser')
            page_text = soup.get_text(separator=' ', strip=True)[:5000]
            
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                if href.startswith('/') or website in href:
                    if website in href: href = href.replace(website, '')
                    if not href.startswith('/'): href = '/' + href
                    if len(href) > 1: routes.append(href)
            routes = list(set(routes))
        except Exception as e:
            print(f"Failed to scrape homepage {website}: {e}")
        finally:
            browser.close()

    if not page_text:
        print("No homepage text found. Logging as missed contact.")
        return LeadResponse()
        
    # 2. Call route selector
    print(f"Selecting routes from {len(routes)} found routes...")
    route_prompt = (
        f"Our Company Expertise:\n{EXPERTISE_CONTENT}\n\n"
        f"Prospect Homepage Text:\n{page_text}\n\n"
        f"Available Routes on their site:\n{', '.join(routes[:50])}\n\n"
        f"Based on our expertise, which of these routes (maximum 10) are most likely to contain information "
        f"that will help us understand if they need our services? If none are useful, return an empty list."
    )
    route_result = route_selector_agent.run_sync(route_prompt)
    useful_routes = route_result.output.useful_routes

    # 3. Scrape chosen routes
    print(f"Scraping chosen routes: {useful_routes}")
    subpage_texts = []
    if useful_routes:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
                locale="en-US",
            )
            for route in useful_routes:
                try:
                    url = website.rstrip('/') + route
                    page = context.new_page()
                    page.goto(url, timeout=60000, wait_until="domcontentloaded")
                    try:
                        page.wait_for_load_state("networkidle", timeout=10000)
                    except Exception:
                        pass  # Content is already usable after domcontentloaded
                    page.wait_for_timeout(3000)  # Let JS render content
                    soup = BeautifulSoup(page.content(), 'html.parser')
                    text = soup.get_text(separator=' ', strip=True)[:3000]
                    subpage_texts.append(f"--- CONTENT FROM {route} ---\n{text}")
                except Exception as e:
                    print(f"Failed to scrape {url}: {e}")
            browser.close()
            
    combined_subpage_text = "\n\n".join(subpage_texts)

    # 4. Extract company profile from scraped data
    print("Extracting company profile from scraped data...")
    time.sleep(5)  # Rate limit pause between agent calls
    profiler_prompt = (
        f"Company Name: {company_name}\n"
        f"Website: {website}\n\n"
        f"Homepage Content:\n{page_text}\n\n"
        f"Subpage Content:\n{combined_subpage_text}\n\n"
        f"Extract the following structured information about this company from the above content. "
        f"If any piece of information is not found, use null:\n"
        f"1. Industry / business domain\n"
        f"2. Employee count (number or range)\n"
        f"3. Location (headquarters or primary office)\n"
        f"4. Fields of interest (e.g., AI, data science, web development, cloud, payments, etc.)\n"
        f"5. Contact information (keys: email, phone, address, social_media)\n"
        f"6. A concise 3-line summary of what the company does"
    )
    try:
        profiler_result = company_profiler_agent.run_sync(profiler_prompt)
        profile = profiler_result.output
    except Exception as e:
        print(f"  Profiler agent failed, attempting fallback parse...")
        profile_dict = _parse_company_profile(e, company_name, website)
        profile = CompanyProfile(**profile_dict)

    # 5. Curate personalized email via LLM
    print("Curating personalized email...")
    time.sleep(5)  # Rate limit pause between agent calls
    curator_prompt = (
        f"Our Expertise:\n{EXPERTISE_CONTENT}\n\n"
        f"Prospect Company: {company_name}\n"
        f"Contact Name: {contact_name}\n\n"
        f"Prospect Homepage Content:\n{page_text}\n\n"
        f"Deeper Pages Content:\n{combined_subpage_text}\n\n"
        f"Write creatively how we can cater to them with our services.\n"
        f"Draft a highly personalized cold email to {contact_name} at {company_name}.\n"
        f"Salutation: Best Regards from MatrixMedia."
    )
    curator_result = email_curator_agent.run_sync(curator_prompt)
    draft = curator_result.output

    return LeadResponse(
        company_profile=profile,
        email_draft=draft
    )



