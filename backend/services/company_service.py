from __future__ import annotations

from agents import AgentContext
from agents.registry import agent_registry
from models import Company
from repositories import CompanyRepository
from schemas.common import BatchItemResult, BatchOperationResponse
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
        company = await self._repo.create(payload)
        return await self._populate_research(company)

    async def update(self, company_id: int, payload: CompanyUpdate) -> Company:
        company = await self._repo.get_by_id(company_id)
        if company is None:
            raise NotFoundError("company not found")

        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        updated_company = await self._repo.update(company, payload)
        if payload.name is not None:
            return await self._populate_research(updated_company)
        return updated_company

    async def delete(self, company_id: int) -> None:
        company = await self._repo.get_by_id(company_id)
        if company is None:
            raise NotFoundError("company not found")
        await self._repo.delete(company)

    async def batch_delete(self, company_ids: list[int]) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for company_id in company_ids:
            try:
                await self.delete(company_id)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(company_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(company_id), success=True, message="company deleted"))
        return BatchOperationResponse.from_results(items)

    async def _populate_research(self, company: Company) -> Company:
        if not company.name.strip():
            return company
        try:
            result = await agent_registry.run(
                "research_agent",
                AgentContext(request_params={"company_name": company.name}),
            )
        except Exception:  # noqa: BLE001
            return company
        if not result.success:
            return company
        company.research_summary = str(result.data.get("summary", "")).strip()[:1000]
        report = result.data.get("report")
        company.research_result = report if isinstance(report, dict) else {}
        return await self._repo.save(company)
