import pandas as pd
import json
import os
import re
import time
from typing import List, Optional
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

from pydantic import BaseModel, Field
from pydantic_ai import Agent

# Load environment variables (like GROQ_API_KEY)
load_dotenv()

# Load LLM model from config
LLM_MODEL = os.getenv("LLM_MODEL")

# Define Pydantic Models for structured outputs
class RouteSelection(BaseModel):
    useful_routes: List[str] = Field(description="List of maximum of 10 route strings (like /pricing, /about) that are most likely to contain useful info. Empty list if none.")

class EmailDraft(BaseModel):
    specific_subject: str = Field(description="The specific email subject line for this company.")
    specific_body: str = Field(description="The specific email body for this company.")

class ContactInfo(BaseModel):
    email: Optional[str] = Field(default=None, description="Contact email address")
    phone: Optional[str] = Field(default=None, description="Contact phone number")
    address: Optional[str] = Field(default=None, description="Physical address or headquarters")
    social_media: Optional[str] = Field(default=None, description="Social media links or handles")

class CompanyProfile(BaseModel):
    industry: Optional[str] = Field(default=None, description="Industry or business domain of the company")
    employee_count: Optional[str] = Field(default=None, description="Estimated employee count or range")
    location: Optional[str] = Field(default=None, description="Headquarters or primary location of the company")
    interested_fields: Optional[List[str]] = Field(default=None, description="Fields of interest such as AI, data science, web development, cloud computing, etc.")
    contact_info: ContactInfo = Field(default_factory=ContactInfo, description="Contact information including phone, email, address, and social media links. Always provide all four keys.")
    summary: Optional[str] = Field(default=None, description="A concise 3-line summary of the company and what it does")

# Define Pydantic AI Agents using Groq models

route_selector_agent = Agent(
    LLM_MODEL,
    output_type=RouteSelection,
    retries=3,
    system_prompt=(
        "You are a strategic web intelligence analyst for a B2B marketing agency. "
        "Your job is to identify which subpages on a prospect's website contain the most "
        "valuable sales intelligence for our outreach.\n\n"
        "SELECTION CRITERIA — prioritize routes that reveal:\n"
        "- Pain points we can solve (e.g. /pricing, /plans → CRO opportunities)\n"
        "- Content gaps (e.g. /blog, /resources → SEO opportunities)\n"
        "- Company info useful for personalization (e.g. /about, /team, /careers)\n"
        "- Product/service details that help us tailor our pitch (e.g. /products, /features, /solutions)\n\n"
        "RULES:\n"
        "- Return a MAXIMUM of 10 routes, ranked by sales intelligence value.\n"
        "- Only select routes from the provided list — do NOT invent new ones.\n"
        "- Exclude generic/unhelpful routes like /login, /signup, /terms, /privacy, /cookie-policy, /404.\n"
        "- If no routes are useful, return an empty list.\n"
        "- Respond with ONLY raw JSON. No XML tags, no markdown, no explanation.\n"
        "Example: {\"useful_routes\": [\"/about\", \"/pricing\", \"/blog\"]}"
    )
)

email_curator_agent = Agent(
    LLM_MODEL,
    output_type=EmailDraft,
    retries=3,
    system_prompt=(
        "You are an elite B2B cold email copywriter for a marketing agency that specializes in "
        "SEO, PPC, CRO, and Email Automation for SaaS companies and tech startups.\n\n"
        "OBJECTIVE: Write a hyper-personalized cold email that gets a reply.\n\n"
        "EMAIL STRUCTURE:\n"
        "1. Subject line: Short (under 8 words), curiosity-driven, specific to their company. "
        "Avoid generic openers like 'Unlock Growth' or 'Quick Question'.\n"
        "2. Opening line: Reference something specific you observed about their website, product, "
        "or recent activity. Show you did your homework — never start with 'I came across your company'.\n"
        "3. Value bridge: Connect ONE specific gap or opportunity you identified on their site "
        "to ONE of our services. Be specific (e.g., 'Your /pricing page has no social proof or "
        "testimonials — our CRO team typically lifts conversion 20-35%% with these additions').\n"
        "4. CTA: Soft, low-commitment ask (e.g., 'Worth a 15-min chat?' not 'Schedule a demo').\n\n"
        "TONE & STYLE:\n"
        "- Conversational and confident, not salesy or desperate.\n"
        "- Write like a peer, not a vendor. No corporate jargon.\n"
        "- Keep the body under 150 words. Short paragraphs (2-3 sentences max).\n"
        "- Use the contact's first name, not full name.\n\n"
        "AVOID:\n"
        "- Generic flattery ('I was impressed by your innovative approach...')\n"
        "- Listing all our services — focus on the ONE most relevant.\n"
        "- Placeholder signatures like '[Your Name]' — sign off with 'Best,' or 'Cheers,'\n"
        "- Overuse of exclamation marks.\n\n"
        "Respond with ONLY raw JSON. No XML tags, no markdown.\n"
        "Example: {\"specific_subject\": \"...\", \"specific_body\": \"...\"}"
    )
)

company_profiler_agent = Agent(
    LLM_MODEL,
    output_type=CompanyProfile,
    retries=5,
    system_prompt=(
        "You are a business intelligence analyst. Extract structured company data from website content.\n\n"
        "FIELD-BY-FIELD INSTRUCTIONS:\n"
        "1. industry: The company's primary industry or business domain (e.g., 'Financial Technology', "
        "'Project Management Software', 'E-commerce Platform'). Be specific, not vague.\n"
        "2. employee_count: Look for team size indicators — careers page mentions, 'Join our team of X', "
        "LinkedIn references, or 'trusted by X employees'. Return as a string like '500+', '50-200', or '10000+'. "
        "If not found, use null.\n"
        "3. location: Headquarters city and country. Look in footer, contact page, or about page. "
        "Format as 'City, State/Country' (e.g., 'San Francisco, CA, USA'). If not found, use null.\n"
        "4. interested_fields: List the company's technology domains and areas of focus "
        "(e.g., ['payments', 'API', 'developer tools', 'financial infrastructure']). "
        "Infer from product descriptions and features. Return as a JSON array of lowercase strings.\n"
        "5. contact_info: Extract into exactly these 4 keys:\n"
        "   - email: Support or contact email found on the site\n"
        "   - phone: Phone number if listed\n"
        "   - address: Physical office address\n"
        "   - social_media: Comma-separated social links (Twitter, LinkedIn, GitHub, etc.)\n"
        "   Use null for any key not found. ALWAYS return all 4 keys.\n"
        "6. summary: Write EXACTLY 3 concise sentences: (1) What the company is, "
        "(2) What its core product/service does, (3) Who its target customers are.\n\n"
        "CRITICAL FORMATTING RULES:\n"
        "- Respond with ONLY the raw JSON object. Nothing else.\n"
        "- Do NOT wrap in <function>, <result>, or ANY XML/HTML tags.\n"
        "- Do NOT use <function=final_result> or similar wrappers.\n"
        "- Use actual null (not the string \"null\") for missing values.\n"
        "- contact_info MUST always be an object with all 4 keys, never null itself."
    )
)


def _parse_company_profile(raw_exception, company, website):
    """Fallback parser: extract JSON from LLM responses wrapped in XML/function tags."""
    import traceback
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


def _run_with_rate_limit(agent, prompt, max_retries=3, base_wait=5):
    """Run an agent with automatic retry on rate limit (429) errors."""
    for attempt in range(max_retries):
        try:
            return agent.run_sync(prompt)
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "rate_limit" in error_str.lower() or "Rate limit" in error_str:
                wait_time = base_wait * (2 ** attempt)  # Exponential backoff: 5, 10, 20, 40, 80
                print(f"  Rate limited (attempt {attempt + 1}/{max_retries}). Waiting {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise  # Non-rate-limit error, re-raise immediately
    raise Exception(f"Rate limit exceeded after {max_retries} retries")

def process_single_lead(record, expertise_content):
    website = str(record.get('Website', '')).strip()
    website = re.sub(r'^.*?://', 'https://', website)
    if not website.startswith('http'):
        website = 'https://' + website
    
    # 1. Scrape Homepage
    print(f"\n--- Processing Lead: {record.get('Company Name', 'Unknown')} ---")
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
        return {"status": "missed"}
        
    # 2. Call route selector
    print(f"Selecting routes from {len(routes)} found routes...")
    route_prompt = (
        f"Our Company Expertise:\n{expertise_content}\n\n"
        f"Prospect Homepage Text:\n{page_text}\n\n"
        f"Available Routes on their site:\n{', '.join(routes[:50])}\n\n"
        f"Based on our expertise, which of these routes (maximum 10) are most likely to contain information "
        f"that will help us understand if they need our services? If none are useful, return an empty list."
    )
    route_result = _run_with_rate_limit(route_selector_agent, route_prompt)
    useful_routes = route_result.output.useful_routes

    # Force-include compulsory pages (about us) if available on the site
    about_keywords = ['/about', '/about-us', '/about_us', '/company', '/who-we-are', '/our-story', '/our-team']
    about_route = None
    for route in routes:
        route_lower = route.lower().rstrip('/')
        if route_lower in about_keywords or any(route_lower.startswith(kw + '/') for kw in about_keywords):
            about_route = route
            break
    if about_route and about_route not in useful_routes:
        useful_routes.insert(0, about_route)
        print(f"Force-included compulsory about page: {about_route}")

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
    company = str(record.get("Company Name", "There"))
    contact = str(record.get("Contact Name", "There"))
    emailid = record.get("Email")

    print("Extracting company profile from scraped data...")
    time.sleep(5)  # Rate limit pause between agent calls
    profiler_prompt = (
        f"Company Name: {company}\n"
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
        profiler_result = _run_with_rate_limit(company_profiler_agent, profiler_prompt)
        profile = profiler_result.output
        company_profile_data = {
            "company_name": company,
            "website": website,
            "industry": profile.industry,
            "employee_count": profile.employee_count,
            "location": profile.location,
            "interested_fields": profile.interested_fields,
            "contact_info": profile.contact_info.model_dump(),
            "summary": profile.summary
        }
    except Exception as e:
        print(f"  Profiler agent failed, attempting fallback parse...")
        company_profile_data = _parse_company_profile(e, company, website)

    # 5. Curate personalized email via LLM
    print("Curating personalized email...")
    time.sleep(5)  # Rate limit pause between agent calls
    curator_prompt = (
        f"Our Expertise:\n{expertise_content}\n\n"
        f"Prospect Company: {company}\n"
        f"Contact Name: {contact}\n\n"
        f"Prospect Homepage Content:\n{page_text}\n\n"
        f"Deeper Pages Content:\n{combined_subpage_text}\n\n"
        f"Write creatively how we can cater to them with our services.\n"
        f"Draft a highly personalized cold email to {contact} at {company}."
    )
    curator_result = _run_with_rate_limit(email_curator_agent, curator_prompt)
    draft = curator_result.output

    email_data = {
        "company_name": company,
        "emailid": emailid,
        "subject_line": draft.specific_subject,
        "body": draft.specific_body
    }

    return {"email": email_data, "profile": company_profile_data}


def _load_json_array(filepath):
    """Load a JSON array from file, or return empty list if file doesn't exist."""
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def _save_json_array(filepath, data):
    """Save a list as a JSON array to file."""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    input_file = "sample_raw_excel.xlsx"
    dataset_json_file = "dataset.json"
    state_file = "tracker_state.json"
    expertise_file = "expertise.txt"
    emails_json_file = "emails.json"
    companies_json_file = "scraped_companies.json"
    missed_json_file = "missed_contacts.json"

    # Load resources
    expertise_content = ""
    if os.path.exists(expertise_file):
        with open(expertise_file, 'r') as f:
            expertise_content = f.read()

    last_processed_idx = 0
    if os.path.exists(state_file):
        with open(state_file, 'r') as f:
            try:
                state_data = json.load(f)
                last_processed_idx = state_data.get("last_processed_idx", 0)
            except json.JSONDecodeError:
                pass
            
    df = pd.read_excel(input_file)
    total_rows = len(df)
    
    if last_processed_idx >= total_rows:
        print("All leads have been processed.")
        return
        
    print(f"Starting execution with Pydantic AI. Processing from row {last_processed_idx}...")
    
    new_df = df.iloc[last_processed_idx:]
    filtered_df = new_df.dropna(subset=['Website', 'Email'])
    filtered_df = filtered_df[
        (filtered_df['Website'].astype(str).str.strip() != '') &
        (filtered_df['Email'].astype(str).str.strip() != '')
    ]
    
    # Load existing JSON data for incremental appending
    emails_list = _load_json_array(emails_json_file)
    companies_list = _load_json_array(companies_json_file)
    dataset_list = _load_json_array(dataset_json_file)
    missed_list = _load_json_array(missed_json_file)
    
    # Process leads one-by-one end-to-end
    for index, row in filtered_df.iterrows():
        record = row.to_dict()
        result = process_single_lead(record, expertise_content)
        
        # Save dataset entry
        dataset_entry = {
            "company_name": str(record.get("Company Name", "")),
            "website": str(record.get("Website", "")),
            "email": str(record.get("Email", ""))
        }
        dataset_list.append(dataset_entry)
        _save_json_array(dataset_json_file, dataset_list)
            
        # Save generated email + company profile, or log missed contact
        if result:
            if result.get("status") == "missed":
                missed_entry = {
                    "company_name": str(record.get("Company Name", "")),
                    "website": str(record.get("Website", "")),
                    "email": str(record.get("Email", "")),
                    "contact_name": str(record.get("Contact Name", ""))
                }
                missed_list.append(missed_entry)
                _save_json_array(missed_json_file, missed_list)
            else:
                # Save email to emails.json
                emails_list.append(result["email"])
                _save_json_array(emails_json_file, emails_list)
                
                # Save company profile to scraped_companies.json
                companies_list.append(result["profile"])
                _save_json_array(companies_json_file, companies_list)
        
        # Update state file incrementally
        with open(state_file, 'w') as f:
            json.dump({"last_processed_idx": index + 1}, f)
            
        print(f"Finished processing lead: {record.get('Company Name', 'Unknown')}\n")
        
        # Rate limit: wait 3 seconds before processing next company
        time.sleep(3)

if __name__ == "__main__":
    main()
