from pydantic import BaseModel, Field


class TavilyCredentialRequest(BaseModel):
    api_key: str = Field(..., min_length=1, description="Tavily API key")


class TavilyStatusResponse(BaseModel):
    configured: bool
    validated: bool
    message: str | None = None


class TavilyValidationResponse(BaseModel):
    valid: bool
    message: str
