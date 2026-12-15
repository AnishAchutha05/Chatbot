from pydantic import BaseModel, Field

from app.schemas.common import ProviderName


class ProviderInfo(BaseModel):
    id: ProviderName
    name: str
    configured: bool
    validated: bool = False
    selected_model_default: str | None = None


class ProvidersListResponse(BaseModel):
    providers: list[ProviderInfo]


class ProviderCredentialRequest(BaseModel):
    api_key: str = Field(..., min_length=1, description="Provider API key")


class ProviderValidationResponse(BaseModel):
    provider: ProviderName
    valid: bool
    message: str


class ProviderConfigureResponse(BaseModel):
    provider: ProviderName
    configured: bool
    validated: bool
    message: str


class ModelInfo(BaseModel):
    id: str
    name: str


class ModelsResponse(BaseModel):
    provider: ProviderName
    models: list[ModelInfo]
