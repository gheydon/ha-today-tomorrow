"""Constants for the Today / Tomorrow card."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "today_tomorrow"

# The integration ships the card rather than asking people to install a second
# repository: the Marketplace catalogue lists a repository under one category,
# so a repository cannot be offered as both an integration and a dashboard
# plugin. These are where the bundle is served from and what it is called.
CARD_FILENAME: Final = "today-tomorrow-card.js"
CARD_URL_PATH: Final = f"/{DOMAIN}/{CARD_FILENAME}"

# The platform other integrations put a module at to add their own providers.
# A custom integration shipping ``today_tomorrow.py`` is picked up whether it
# loads before this one or long after.
PROVIDER_PLATFORM: Final = DOMAIN

# How many days a card may ask for at once. Two is the point of the thing, but
# asking for a few more is harmless and someone will want a week.
MAX_DAYS: Final = 7
DEFAULT_DAYS: Final = 2

# How far from today a card's window may be anchored, in either direction. A
# year is far more than anyone will step to by hand and still small enough
# that a stuck button cannot walk the card into the next century.
MAX_ANCHOR: Final = 365

# Where the card's window starts, in days from today: 0 is today, -1 starts
# yesterday. On the card rather than on a section, because every section has
# to be answering about the same days — a card whose sections disagreed about
# what the first column meant would be unreadable. It is the starting point
# rather than a fixed date, so a card left on a wall still begins at today
# tomorrow morning, and a `date` section moves it from here.
CONF_OFFSET: Final = "offset"

# Config keys shared by every provider, handled by the resolver rather than
# the providers themselves so they behave the same everywhere.
CONF_TYPE: Final = "type"
CONF_TITLE: Final = "title"
CONF_ICON: Final = "icon"
CONF_KEY: Final = "key"

# Drop the whole section when the provider found nothing real to show. The
# answer "no bins tomorrow" is worth a row; "no bins all week" is usually worth
# no card at all, and only the person configuring it knows which they meant.
CONF_HIDE_WHEN_EMPTY: Final = "hide_when_empty"

# Presentation, so the card decides what they mean — but settable per plugin as
# well as per card, which is why they are stripped here and passed through on
# the section rather than being left for the card to match up by position.
# Sections can be hidden, so position is not something the card can rely on.
CONF_SHOW_EMPTY: Final = "show_empty"
CONF_SHOW_DAY_LABELS: Final = "show_day_labels"
CONF_SHOW_TITLE: Final = "show_title"
CONF_SHOW_ICONS: Final = "show_icons"

# "rows" gives each day its own row; "inline" runs the whole section together
# and lets it wrap, for a section whose answer is a few words rather than a
# list.
CONF_LAYOUT: Final = "layout"
LAYOUT_ROWS: Final = "rows"
LAYOUT_INLINE: Final = "inline"
LAYOUTS: Final = (LAYOUT_ROWS, LAYOUT_INLINE)

# Templates the card applies to whatever a provider returned, so wording is
# not something each provider has to offer separately.
CONF_ITEM_TEMPLATE: Final = "item_template"
CONF_ITEM_DETAIL_TEMPLATE: Final = "item_detail_template"
CONF_ITEM_ICON_TEMPLATE: Final = "item_icon_template"

# Drop the icon on items whose label contains any of these. The blunt
# switch is show_icons; this is for the common middle case of wanting most
# of them, which a template can also express but at more typing.
CONF_HIDE_ICONS_FOR: Final = "hide_icons_for"

# One template for the whole section, handed everything that was found, the
# way a notification message is written. Replaces the rows rather than
# adjusting them, for when the layout options are not the shape you want.
CONF_SECTION_TEMPLATE: Final = "section_template"

# Which of the card's days this section shows. The card decides how far ahead
# to look; a section can care about less of it than the card asked for.
CONF_DAYS: Final = "days"

# "plain" is a section like any other; "banner" is a single coloured strip,
# for the one answer on a card that should read before everything else.
CONF_VARIANT: Final = "variant"
VARIANT_PLAIN: Final = "plain"
VARIANT_BANNER: Final = "banner"
VARIANTS: Final = (VARIANT_PLAIN, VARIANT_BANNER)

# The banner's background. Any CSS colour, so a theme variable works too.
CONF_COLOR: Final = "color"
