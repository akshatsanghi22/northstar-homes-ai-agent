from pydantic import BaseModel, Field
from typing import Optional, List, Dict


class ChatMessageRequest(BaseModel):
    session_id: str
    message: str
    simulate_booking_failure: Optional[bool] = False


class ChatMessageResponse(BaseModel):
    reply: str
    session_id: str
    tool_calls: Optional[List[Dict]] = None


class LeadAnalytics(BaseModel):
    customer_name: Optional[str] = Field(None, description="Customer name if shared")
    phone_number: Optional[str] = Field(None, description="Phone number if shared")
    configuration_interested: Optional[str] = Field(None, description="2 BHK, 3 BHK, Both, or Unspecified")
    budget_range: Optional[str] = Field(None, description="Identified budget, if discussed")
    interest_level: str = Field(..., description="High, Medium, Low, or Disqualified/DND")
    site_visit_status: str = Field(..., description="Booked, Failed, Requested, Not Interested, or Not Discussed")
    follow_up_required: bool = Field(..., description="Whether a follow-up call is required")
    summary: str = Field(..., description="2-3 sentence executive summary of the conversation")


class AnalyticsRequest(BaseModel):
    session_id: str
