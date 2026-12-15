from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_secret, encrypt_secret
from app.db.models import Credential, Workspace
from app.schemas.common import ProviderName


class CredentialService:
    """DB-backed encrypted credential store (workspace-scoped)."""

    async def _ensure_workspace(self, session: AsyncSession, workspace_id: str) -> None:
        ws = await session.get(Workspace, workspace_id)
        if not ws:
            session.add(Workspace(id=workspace_id, name=workspace_id))
            await session.flush()

    async def set_provider_key(self, session: AsyncSession, workspace_id: str, provider: ProviderName, api_key: str, *, validated: bool) -> None:
        await self._ensure_workspace(session, workspace_id)
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == provider)
        rec = (await session.execute(stmt)).scalar_one_or_none()
        encrypted = encrypt_secret(api_key)
        status = "valid" if validated else "unvalidated"
        if rec:
            rec.encrypted_api_key = encrypted
            rec.validation_status = status
        else:
            session.add(
                Credential(
                    workspace_id=workspace_id,
                    provider=provider,
                    encrypted_api_key=encrypted,
                    validation_status=status,
                )
            )
        await session.commit()

    async def get_provider_key(self, session: AsyncSession, workspace_id: str, provider: ProviderName) -> str | None:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == provider)
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if not rec:
            return None
        return decrypt_secret(rec.encrypted_api_key)

    async def get_provider_status(self, session: AsyncSession, workspace_id: str, provider: ProviderName) -> dict[str, bool]:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == provider)
        rec = (await session.execute(stmt)).scalar_one_or_none()
        return {
            "configured": rec is not None,
            "validated": bool(rec and rec.validation_status == "valid"),
        }

    async def delete_provider_key(self, session: AsyncSession, workspace_id: str, provider: ProviderName) -> None:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == provider)
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if rec:
            await session.delete(rec)
            await session.commit()

    async def set_tavily_key(self, session: AsyncSession, workspace_id: str, api_key: str, *, validated: bool) -> None:
        # Store Tavily as provider="tavily" in same table (independent).
        await self._ensure_workspace(session, workspace_id)
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == "tavily")
        rec = (await session.execute(stmt)).scalar_one_or_none()
        encrypted = encrypt_secret(api_key)
        status = "valid" if validated else "unvalidated"
        if rec:
            rec.encrypted_api_key = encrypted
            rec.validation_status = status
        else:
            session.add(
                Credential(
                    workspace_id=workspace_id,
                    provider="tavily",
                    encrypted_api_key=encrypted,
                    validation_status=status,
                )
            )
        await session.commit()

    async def get_tavily_key(self, session: AsyncSession, workspace_id: str) -> str | None:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == "tavily")
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if not rec:
            return None
        return decrypt_secret(rec.encrypted_api_key)

    async def get_tavily_status(self, session: AsyncSession, workspace_id: str) -> dict[str, bool]:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == "tavily")
        rec = (await session.execute(stmt)).scalar_one_or_none()
        return {
            "configured": rec is not None,
            "validated": bool(rec and rec.validation_status == "valid"),
        }

    async def delete_tavily_key(self, session: AsyncSession, workspace_id: str) -> None:
        stmt = select(Credential).where(Credential.workspace_id == workspace_id, Credential.provider == "tavily")
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if rec:
            await session.delete(rec)
            await session.commit()


credential_service = CredentialService()
