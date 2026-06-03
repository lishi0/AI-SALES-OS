from __future__ import annotations

from models import Company
from repositories import CompanyRepository
from schemas.company import CompanyCreate, CompanyUpdate

from core.exceptions import BadRequestError, NotFoundError


class CompanyService:
    def __init__(self, repo: CompanyRepository) -> None:
        self._repo = repo

    async def get_by_id(self, company_id: int) -> Company:
        company = await self._repo.get_by_id(company_id)
        if company is None:
            raise NotFoundError("company not found")
        return company

    async def get_all(self) -> list[Company]:
        return await self._repo.get_all()

    async def create(self, payload: CompanyCreate) -> Company:
        return await self._repo.create(payload)

    async def update(self, company_id: int, payload: CompanyUpdate) -> Company:
        company = await self._repo.get_by_id(company_id)
        if company is None:
            raise NotFoundError("company not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        return await self._repo.update(company, payload)

    async def delete(self, company_id: int) -> None:
        company = await self._repo.get_by_id(company_id)
        if company is None:
            raise NotFoundError("company not found")
        await self._repo.delete(company)
