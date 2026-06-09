from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

import agents.email_agent  # noqa: F401
import agents.lead_scoring  # noqa: F401
import agents.need_analysis  # noqa: F401
from pydantic import BaseModel, Field

from core.config import settings
from core.database import AsyncSessionLocal
from events import LeadCreatedEvent, LeadScoredEvent, event_bus
from repositories import CompanyRepository, ContactRepository, LeadRepository
from services.agent_service import AgentService
from tasks.email_tasks import send_email_task


logger = logging.getLogger(__name__)

StepStatus = Literal["pending", "running", "succeeded", "skipped", "queued", "failed"]
WorkflowStatus = Literal["pending", "running", "completed", "failed", "skipped"]


class WorkflowStepRecord(BaseModel):
    step: str
    status: StepStatus = "pending"
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str = ""
    output: dict[str, Any] = Field(default_factory=dict)


class LeadWorkflowExecutionRecord(BaseModel):
    workflow_id: str
    lead_id: int
    event_id: str
    status: WorkflowStatus = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    steps: dict[str, WorkflowStepRecord] = Field(default_factory=dict)


class LeadWorkflowConfig(BaseModel):
    enabled: bool = settings.lead_workflow_enabled
    score_threshold: int = settings.lead_workflow_score_threshold
    auto_need_analysis: bool = settings.lead_workflow_auto_need_analysis
    auto_send_email: bool = settings.lead_workflow_auto_send_email
    email_scene: str = settings.lead_workflow_email_scene.strip()


class LeadAutomationWorkflow:
    """基于事件总线的线索自动化工作流。"""

    _instance: "LeadAutomationWorkflow | None" = None

    def __new__(cls) -> "LeadAutomationWorkflow":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._executions = {}
            cls._instance._lead_index = {}
            cls._instance._tasks = set()
            cls._instance._registered = False
            cls._instance._lock = asyncio.Lock()
            cls._instance._agent_service = AgentService()
        return cls._instance

    async def register(self) -> None:
        async with self._lock:
            if self._registered:
                return
            await event_bus.subscribe(LeadCreatedEvent, self.handle_lead_created)
            self._registered = True

    async def handle_lead_created(self, event: LeadCreatedEvent) -> None:
        config = self._build_config()
        record = await self._create_execution_record(event, config)
        if not config.enabled:
            await self._set_workflow_status(record.workflow_id, "skipped")
            await self._mark_all_steps_skipped(record.workflow_id, "workflow disabled")
            return

        task = asyncio.create_task(self._run_workflow(record.workflow_id, event, config))
        self._tasks.add(task)
        task.add_done_callback(lambda finished_task, workflow_id=record.workflow_id: self._on_task_done(workflow_id, finished_task))

    async def get_execution(self, workflow_id: str) -> LeadWorkflowExecutionRecord | None:
        async with self._lock:
            record = self._executions.get(workflow_id)
            return record.model_copy(deep=True) if record is not None else None

    async def list_executions(self, lead_id: int | None = None) -> list[LeadWorkflowExecutionRecord]:
        async with self._lock:
            if lead_id is None:
                records = self._executions.values()
            else:
                workflow_ids = self._lead_index.get(lead_id, [])
                records = [self._executions[workflow_id] for workflow_id in workflow_ids if workflow_id in self._executions]
            return [record.model_copy(deep=True) for record in records]

    async def _run_workflow(
        self,
        workflow_id: str,
        event: LeadCreatedEvent,
        config: LeadWorkflowConfig,
    ) -> None:
        lead_payload = await self._build_lead_payload(event)

        try:
            await self._set_workflow_status(workflow_id, "running")

            score_result = await self._run_agent_step(
                workflow_id=workflow_id,
                step_name="lead_scoring",
                agent_name="lead_scoring",
                payload={"lead": lead_payload},
                output_projection=self._project_lead_scoring_output,
            )

            score = int(score_result.get("score", 0))
            grade = str(score_result.get("grade", ""))
            reasons = [str(item) for item in score_result.get("reasons", []) if str(item).strip()]
            await self._persist_lead_scoring_result(event.lead_id, score)
            lead_payload["score"] = score
            await self._publish_lead_scored_event(event.lead_id, score, grade, reasons)

            if score < config.score_threshold:
                await self._skip_step(workflow_id, "need_analysis", f"score below threshold {config.score_threshold}")
                await self._skip_step(workflow_id, "email_generation", "need analysis was not triggered")
                await self._skip_step(workflow_id, "email_send", "email generation was not triggered")
                await self._set_workflow_status(workflow_id, "completed")
                return

            if not config.auto_need_analysis:
                await self._skip_step(workflow_id, "need_analysis", "need analysis disabled")
                await self._skip_step(workflow_id, "email_generation", "need analysis disabled")
                await self._skip_step(workflow_id, "email_send", "email generation was not triggered")
                await self._set_workflow_status(workflow_id, "completed")
                return

            analysis_result = await self._run_agent_step(
                workflow_id=workflow_id,
                step_name="need_analysis",
                agent_name="need_analysis",
                payload={"conversation": self._build_conversation_context(event, lead_payload)},
                output_projection=self._project_need_analysis_output,
            )
            await self._persist_need_analysis_result(event.lead_id, analysis_result)

            email_payload: dict[str, Any] = {
                "lead": lead_payload,
                "need_analysis": analysis_result,
            }
            if config.email_scene:
                email_payload["scene"] = config.email_scene

            email_result = await self._run_agent_step(
                workflow_id=workflow_id,
                step_name="email_generation",
                agent_name="email_agent",
                payload=email_payload,
                output_projection=self._project_email_output,
            )

            if not config.auto_send_email:
                await self._skip_step(workflow_id, "email_send", "email sending disabled")
                await self._set_workflow_status(workflow_id, "completed")
                return

            recipient = str(lead_payload.get("email", "")).strip()
            if not recipient:
                await self._skip_step(workflow_id, "email_send", "lead email is empty")
                await self._set_workflow_status(workflow_id, "completed")
                return

            await self._dispatch_email_task(workflow_id, recipient, email_result)
            await self._set_workflow_status(workflow_id, "completed")
        except Exception as exc:  # noqa: BLE001
            logger.exception("lead workflow failed", extra={"workflow_id": workflow_id, "lead_id": event.lead_id})
            await self._fail_running_step(workflow_id, str(exc))
            await self._set_workflow_status(workflow_id, "failed")

    async def _run_agent_step(
        self,
        *,
        workflow_id: str,
        step_name: str,
        agent_name: str,
        payload: dict[str, Any],
        output_projection: Any,
    ) -> dict[str, Any]:
        await self._start_step(workflow_id, step_name)
        result = await self._agent_service.run_agent(agent_name, payload)
        if not result.success:
            raise RuntimeError(result.message or f"{agent_name} returned unsuccessful result")
        projected = output_projection(result.data)
        await self._complete_step(workflow_id, step_name, projected)
        return result.data

    async def _dispatch_email_task(self, workflow_id: str, recipient: str, email_result: dict[str, Any]) -> None:
        await self._start_step(workflow_id, "email_send")
        async_result = send_email_task.delay(
            to_email=recipient,
            subject=str(email_result.get("subject", "")),
            body=str(email_result.get("body", "")),
        )
        await self._queue_step(
            workflow_id,
            "email_send",
            {
                "task_id": async_result.id,
                "to_email": recipient,
                "subject": str(email_result.get("subject", "")),
            },
        )

    async def _publish_lead_scored_event(self, lead_id: int, score: int, grade: str, reasons: list[str]) -> None:
        try:
            await event_bus.publish(
                LeadScoredEvent(
                    lead_id=lead_id,
                    score=score,
                    grade=grade,
                    reasons=reasons,
                ),
            )
        except Exception:  # noqa: BLE001
            logger.exception("publish LeadScoredEvent failed", extra={"lead_id": lead_id, "score": score})

    def _build_config(self) -> LeadWorkflowConfig:
        return LeadWorkflowConfig()

    async def _create_execution_record(
        self,
        event: LeadCreatedEvent,
        config: LeadWorkflowConfig,
    ) -> LeadWorkflowExecutionRecord:
        workflow_id = str(uuid4())
        now = datetime.now(UTC)
        record = LeadWorkflowExecutionRecord(
            workflow_id=workflow_id,
            lead_id=event.lead_id,
            event_id=event.event_id,
            created_at=now,
            updated_at=now,
            config=config.model_dump(),
            steps={
                "lead_scoring": WorkflowStepRecord(step="lead_scoring"),
                "need_analysis": WorkflowStepRecord(step="need_analysis"),
                "email_generation": WorkflowStepRecord(step="email_generation"),
                "email_send": WorkflowStepRecord(step="email_send"),
            },
        )
        async with self._lock:
            self._executions[workflow_id] = record
            self._lead_index.setdefault(event.lead_id, []).append(workflow_id)
        return record.model_copy(deep=True)

    async def _build_lead_payload(self, event: LeadCreatedEvent) -> dict[str, Any]:
        payload = dict(event.lead_payload)
        if not payload:
            payload = {
                "id": event.lead_id,
                "name": event.name,
                "email": event.email,
                "phone": event.phone,
                "source": event.source,
                "status": event.status,
                "customer_type": "",
                "application_scenario": "",
                "interested_equipment": "",
                "interested_consumables": "",
                "target_market": "",
                "purchase_cycle": "",
                "sample_required": False,
                "owner_id": event.owner_id,
                "owner_name": event.owner_name,
                "score": event.score,
                "company_id": event.company_id,
                "contact_id": event.contact_id,
            }
        await self._attach_related_entities(payload)
        return payload

    async def _attach_related_entities(self, payload: dict[str, Any]) -> None:
        company_id = self._normalize_relation_id(payload.get("company_id"))
        contact_id = self._normalize_relation_id(payload.get("contact_id"))

        if (not company_id or isinstance(payload.get("company"), dict)) and (
            not contact_id or isinstance(payload.get("contact"), dict)
        ):
            return

        async with AsyncSessionLocal() as session:
            company_repo = CompanyRepository(session)
            contact_repo = ContactRepository(session)

            if company_id and not isinstance(payload.get("company"), dict):
                company = await company_repo.get_by_id(company_id)
                if company is not None:
                    payload["company"] = {
                        "id": company.id,
                        "name": company.name,
                        "industry": company.industry,
                        "size": company.size,
                        "customer_type": company.customer_type,
                        "application_scenario": company.application_scenario,
                        "target_market": company.target_market,
                        "equipment_interest": company.equipment_interest,
                        "consumables_interest": company.consumables_interest,
                        "website": company.website,
                        "address": company.address,
                    }

            if contact_id and not isinstance(payload.get("contact"), dict):
                contact = await contact_repo.get_by_id(contact_id)
                if contact is not None:
                    payload["contact"] = {
                        "id": contact.id,
                        "name": contact.name,
                        "email": contact.email,
                        "phone": contact.phone,
                        "position": contact.position,
                        "decision_role": contact.decision_role,
                        "responsibility_area": contact.responsibility_area,
                        "preferred_language": contact.preferred_language,
                        "company_id": contact.company_id,
                    }

    async def _persist_lead_scoring_result(self, lead_id: int, score: int) -> None:
        async with AsyncSessionLocal() as session:
            lead_repo = LeadRepository(session)
            lead = await lead_repo.get_by_id(lead_id)
            if lead is None:
                logger.warning("lead not found when persisting score", extra={"lead_id": lead_id})
                return
            await lead_repo.update_automation_fields(lead, score=score)

    async def _persist_need_analysis_result(self, lead_id: int, analysis_result: dict[str, Any]) -> None:
        projected_result = self._project_need_analysis_output(analysis_result)
        async with AsyncSessionLocal() as session:
            lead_repo = LeadRepository(session)
            lead = await lead_repo.get_by_id(lead_id)
            if lead is None:
                logger.warning("lead not found when persisting need analysis", extra={"lead_id": lead_id})
                return
            await lead_repo.update_automation_fields(
                lead,
                need_analysis_summary=str(projected_result.get("summary", "")),
                need_analysis_result=projected_result,
            )

    def _normalize_relation_id(self, value: Any) -> int | None:
        if value in (None, ""):
            return None
        try:
            relation_id = int(value)
        except (TypeError, ValueError):
            return None
        return relation_id if relation_id > 0 else None

    def _build_conversation_context(self, event: LeadCreatedEvent, lead_payload: dict[str, Any]) -> str:
        company = lead_payload.get("company") if isinstance(lead_payload.get("company"), dict) else {}
        contact = lead_payload.get("contact") if isinstance(lead_payload.get("contact"), dict) else {}
        segments = [
            f"客户名称：{event.name}" if event.name else "",
            f"客户邮箱：{event.email}" if event.email else "",
            f"客户电话：{event.phone}" if event.phone else "",
            f"线索来源：{event.source}" if event.source else "",
            f"线索状态：{event.status}" if event.status else "",
            f"客户类型：{lead_payload.get('customer_type')}" if lead_payload.get("customer_type") else "",
            f"应用场景：{lead_payload.get('application_scenario')}" if lead_payload.get("application_scenario") else "",
            f"意向设备：{lead_payload.get('interested_equipment')}" if lead_payload.get("interested_equipment") else "",
            f"意向耗材：{lead_payload.get('interested_consumables')}" if lead_payload.get("interested_consumables") else "",
            f"目标市场：{lead_payload.get('target_market')}" if lead_payload.get("target_market") else "",
            f"采购周期：{lead_payload.get('purchase_cycle')}" if lead_payload.get("purchase_cycle") else "",
            "需要样机打样：是" if lead_payload.get("sample_required") else "",
            f"公司名称：{company.get('name')}" if company.get("name") else "",
            f"所属行业：{company.get('industry')}" if company.get("industry") else "",
            f"公司规模：{company.get('size')}" if company.get("size") else "",
            f"公司客户类型：{company.get('customer_type')}" if company.get("customer_type") else "",
            f"公司应用场景：{company.get('application_scenario')}" if company.get("application_scenario") else "",
            f"公司目标市场：{company.get('target_market')}" if company.get("target_market") else "",
            f"关注设备：{company.get('equipment_interest')}" if company.get("equipment_interest") else "",
            f"关注耗材：{company.get('consumables_interest')}" if company.get("consumables_interest") else "",
            f"联系人姓名：{contact.get('name')}" if contact.get("name") else "",
            f"联系人职位：{contact.get('position')}" if contact.get("position") else "",
            f"联系人决策角色：{contact.get('decision_role')}" if contact.get("decision_role") else "",
            f"联系人负责领域：{contact.get('responsibility_area')}" if contact.get("responsibility_area") else "",
            f"关联公司ID：{event.company_id}" if event.company_id else "",
            f"关联联系人ID：{event.contact_id}" if event.contact_id else "",
        ]
        content = "；".join(segment for segment in segments if segment)
        return content or f"客户名称：{event.name}"

    def _project_lead_scoring_output(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "lead_id": data.get("lead_id"),
            "score": data.get("score"),
            "grade": data.get("grade"),
            "summary": data.get("summary"),
            "reasons": data.get("reasons", []),
        }

    def _project_need_analysis_output(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "summary": data.get("summary"),
            "confidence": data.get("confidence"),
            "turn_count": data.get("turn_count"),
            "customer_turn_count": data.get("customer_turn_count"),
            "structured_report": data.get("structured_report", {}),
        }

    def _project_email_output(self, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "scene": data.get("scene"),
            "template_name": data.get("template_name"),
            "subject": data.get("subject"),
            "body": data.get("body"),
        }

    def _on_task_done(self, workflow_id: str, task: asyncio.Task[None]) -> None:
        self._tasks.discard(task)
        try:
            task.result()
        except Exception:  # noqa: BLE001
            logger.exception("workflow background task crashed", extra={"workflow_id": workflow_id})

    async def _set_workflow_status(self, workflow_id: str, status: WorkflowStatus) -> None:
        async with self._lock:
            record = self._executions[workflow_id]
            record.status = status
            record.updated_at = datetime.now(UTC)
            if status in {"completed", "failed", "skipped"}:
                record.completed_at = datetime.now(UTC)

    async def _start_step(self, workflow_id: str, step_name: str) -> None:
        async with self._lock:
            step = self._executions[workflow_id].steps[step_name]
            step.status = "running"
            step.started_at = datetime.now(UTC)
            step.finished_at = None
            step.error = ""
            step.output = {}
            self._executions[workflow_id].updated_at = datetime.now(UTC)

    async def _complete_step(self, workflow_id: str, step_name: str, output: dict[str, Any]) -> None:
        async with self._lock:
            step = self._executions[workflow_id].steps[step_name]
            step.status = "succeeded"
            step.finished_at = datetime.now(UTC)
            step.error = ""
            step.output = output
            self._executions[workflow_id].updated_at = datetime.now(UTC)

    async def _queue_step(self, workflow_id: str, step_name: str, output: dict[str, Any]) -> None:
        async with self._lock:
            step = self._executions[workflow_id].steps[step_name]
            step.status = "queued"
            step.finished_at = datetime.now(UTC)
            step.error = ""
            step.output = output
            self._executions[workflow_id].updated_at = datetime.now(UTC)

    async def _skip_step(self, workflow_id: str, step_name: str, reason: str) -> None:
        async with self._lock:
            step = self._executions[workflow_id].steps[step_name]
            if step.status not in {"pending", "running"}:
                return
            now = datetime.now(UTC)
            step.status = "skipped"
            step.started_at = step.started_at or now
            step.finished_at = now
            step.error = ""
            step.output = {"reason": reason}
            self._executions[workflow_id].updated_at = now

    async def _mark_all_steps_skipped(self, workflow_id: str, reason: str) -> None:
        for step_name in ("lead_scoring", "need_analysis", "email_generation", "email_send"):
            await self._skip_step(workflow_id, step_name, reason)

    async def _fail_running_step(self, workflow_id: str, error: str) -> None:
        async with self._lock:
            record = self._executions[workflow_id]
            now = datetime.now(UTC)
            for step in record.steps.values():
                if step.status == "running":
                    step.status = "failed"
                    step.finished_at = now
                    step.error = error
                    record.updated_at = now
                    return


lead_workflow = LeadAutomationWorkflow()
