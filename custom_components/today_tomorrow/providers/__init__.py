"""The providers this integration ships with."""

from __future__ import annotations

from ..provider import Provider
from .calendar import CalendarProvider
from .date import DateProvider
from .group import GroupProvider
from .template import TemplateProvider
from .waste import WasteProvider
from .weather import WeatherProvider
from .workday import WorkdayProvider

BUILT_IN: tuple[type[Provider], ...] = (
    CalendarProvider,
    DateProvider,
    GroupProvider,
    TemplateProvider,
    WorkdayProvider,
    WasteProvider,
    WeatherProvider,
)

__all__ = [
    "BUILT_IN",
    "CalendarProvider",
    "DateProvider",
    "GroupProvider",
    "TemplateProvider",
    "WasteProvider",
    "WeatherProvider",
    "WorkdayProvider",
]
