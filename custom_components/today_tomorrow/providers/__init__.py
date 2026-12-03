"""The providers this integration ships with."""

from __future__ import annotations

from ..provider import Provider
from .calendar import CalendarProvider
from .template import TemplateProvider
from .waste import WasteProvider
from .workday import WorkdayProvider

BUILT_IN: tuple[type[Provider], ...] = (
    CalendarProvider,
    TemplateProvider,
    WorkdayProvider,
    WasteProvider,
)

__all__ = [
    "BUILT_IN",
    "CalendarProvider",
    "TemplateProvider",
    "WasteProvider",
    "WorkdayProvider",
]
