from typing import List, Optional
from pydantic import BaseModel, Field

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

class LeadRequest(BaseModel):
    company_name: str = Field(description="Name of the company")
    website: str = Field(description="Company website URL")
    email: Optional[str] = Field(default=None, description="Contact email address")
    contact_name: Optional[str] = Field(default=None, description="Name of the contact person")

class LeadResponse(BaseModel):
    status: str = Field(description="Status of the lead processing (e.g., success, missed, error)")
    message: Optional[str] = Field(default=None, description="Any error or status message")
    company_profile: Optional[CompanyProfile] = Field(default=None, description="Extracted company profile")
    email_draft: Optional[EmailDraft] = Field(default=None, description="Drafted personalized email")
