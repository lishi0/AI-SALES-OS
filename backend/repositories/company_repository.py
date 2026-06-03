from __future__ import annotations

from sqlalchemy import select

from models import Company
from repositories.base_repository import BaseRepository
from schemas.company import CompanyCreate, CompanyUpdate


class CompanyRepository(BaseRepository[Company]):
    async def get_by_id(self, company_id: int) -> Company | None:
        result = await self._session.execute(select(Company).where(Company.id == company_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Company]:
        result = await self._session.execute(select(Company).order_by(Company.id.desc()))
        return list(result.scalars().all())

    async def create(self, payload: CompanyCreate) -> Company:
        company = Company(**payload.model_dump())
        return await self.save(company)

    async def update(self, company: Company, payload: CompanyUpdate) -> Company:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(company, field, value)
        return await self.save(company)

    async def delete(self, company: Company) -> None:
        await self.delete_instance(company)
