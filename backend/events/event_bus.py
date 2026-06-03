from __future__ import annotations

import asyncio
import inspect
import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import TypeVar

from core.config import settings
from events.base_event import BaseEvent


logger = logging.getLogger(__name__)

EventType = TypeVar("EventType", bound=BaseEvent)
EventHandler = Callable[[EventType], Awaitable[None] | None]


class EventHandlingError(RuntimeError):
    """事件处理在多次重试后仍失败。"""


class EventBus:
    """异步事件总线单例。"""

    _instance: EventBus | None = None

    def __new__(cls) -> EventBus:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._subscribers = defaultdict(list)
            cls._instance._lock = asyncio.Lock()
        return cls._instance

    async def subscribe(self, event_type: type[EventType], handler: EventHandler[EventType]) -> None:
        """订阅指定事件。"""

        async with self._lock:
            handlers = self._subscribers[event_type]
            if handler not in handlers:
                handlers.append(handler)

    async def publish(self, event: BaseEvent) -> None:
        """发布事件并等待所有处理器执行完成。"""

        handlers = await self._get_handlers(type(event))
        if not handlers:
            return

        results = await asyncio.gather(
            *(self._run_handler(handler, event) for handler in handlers),
            return_exceptions=True,
        )

        failures = [result for result in results if isinstance(result, Exception)]
        if failures:
            failure_names = ", ".join(type(error).__name__ for error in failures)
            raise EventHandlingError(f"event handlers failed for {event.topic}: {failure_names}")

    async def _get_handlers(self, event_type: type[BaseEvent]) -> list[EventHandler[BaseEvent]]:
        async with self._lock:
            matched_handlers: list[EventHandler[BaseEvent]] = []
            for subscribed_event, handlers in self._subscribers.items():
                if issubclass(event_type, subscribed_event):
                    matched_handlers.extend(handlers)
            return matched_handlers

    async def _run_handler(self, handler: EventHandler[BaseEvent], event: BaseEvent) -> None:
        attempts = settings.event_bus_max_retries + 1
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    await result
                return
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning(
                    "event handler failed",
                    extra={
                        "event_name": event.topic,
                        "handler": getattr(handler, "__name__", handler.__class__.__name__),
                        "attempt": attempt,
                        "max_attempts": attempts,
                    },
                    exc_info=exc,
                )
                if attempt >= attempts:
                    break
                await asyncio.sleep(settings.event_bus_retry_delay_seconds * attempt)

        if last_error is None:
            return
        raise last_error


event_bus = EventBus()
