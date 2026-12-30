# Today / Tomorrow

A Home Assistant card that answers one question: what is on today, and what is on tomorrow.

It does not know anything about calendars, bins or working days itself. Providers do that, and
the card draws what they return — grouped by provider, one row per day.

```
Calendar
  Today     Book club        7:00 pm – 9:00 pm
  Tomorrow  —

Bins
  Today     No collection
  Tomorrow  General Waste

Workday
  Today     Workday
  Tomorrow  Workday
```

## Installing

One repository, installed as an integration. The card's JavaScript is served by the integration
itself, so there is no second repository to add and no dashboard resource to register by hand.

1. Add this repository to the Marketplace (or HACS on Home Assistant 2026.10 and older) as an
   **integration**, and install it.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Today / Tomorrow**. There is nothing to
   fill in; the entry exists so the card has something to be served from.
4. Add a **Today / Tomorrow** card to a dashboard.

## Configuring a card

There is a visual editor — add the card to a dashboard and it opens by itself. It lists the
providers the instance actually has and builds each section's form from what that provider says it
accepts, so a provider another integration ships gets a real editor without this card knowing
anything about it.

A few options are deliberately left to YAML, because no form field says them better than the YAML
does: `waste`'s `icons` map, `workday`'s `entities` list, and `hide_icons_for`. The editor keeps
them untouched and lists them under the section that holds them, so switching to the visual editor
never silently drops something you wrote.

Everything a card shows lives on the card, which is where someone editing a dashboard expects to
find it. Nothing is stored in the integration.

```yaml
type: custom:today-tomorrow-card
title: The next two days
days: 2
show_empty: true
plugins:
  - type: calendar
    entity: calendar.family
    limit: 4
  - type: waste
    title: Bins
    entity: calendar.whittlesea_city_council
  - type: workday
    entity: calendar.workday_calendar
  - type: template
    title: Rain
    template: "{{ state_attr('weather.home', 'forecast')[offset].precipitation }} mm"
```

| Option | Default | What it does |
| --- | --- | --- |
| `plugins` | required | The providers to show, in the order they appear |
| `title` | none | Card heading |
| `days` | `2` | How many days from today, up to 7 |
| `offset` | `0` | Where the window starts, in days from today; `-1` starts yesterday |
| `show_empty` | `true` | Keep a day's row when its provider found nothing |
| `show_day_labels` | `true` | Show the left column of day names |
| `show_title` | `true` | Show each section's heading |
| `show_icons` | `true` | Show the icon on each item |
| `layout` | `rows` | `rows` or `inline` |

Every plugin takes `type`, and optionally:

| Option | Default | What it does |
| --- | --- | --- |
| `title` | the provider's own | Section heading |
| `icon` | the provider's own | Section icon |
| `hide_when_empty` | `false` | Drop the whole section when it found nothing |
| `show_empty` | the card's | Keep a day's row when this provider found nothing |
| `show_day_labels` | the card's | Show the left column of day names |
| `show_title` | the card's | Show this section's heading |
| `show_icons` | the card's | Show the icon on each item |
| `layout` | the card's | `rows`, or `inline` to run it together and wrap |
| `variant` | `plain` | `banner` draws it as one centred coloured strip |
| `color` | the theme's | The banner's background; any CSS colour |
| `item_template` | none | Rewrites each item's label |
| `item_detail_template` | none | Rewrites each item's secondary text |
| `item_icon_template` | none | Rewrites each item's icon |
| `hide_icons_for` | none | Drops the icon on items whose label matches |
| `section_template` | none | One template for the whole section, replacing the rows |
| `days` | the card's | Which of the card's days this section shows |
| `key` | positional | A stable id, useful only if you reorder plugins |

`show_empty`, `show_day_labels` and `show_title` are the same options the card takes, and a
plugin setting one wins for that section alone. There are three ways to deal with a day nothing happens on, and they
are different answers rather than degrees of the same one:

```yaml
  - type: waste
    entity: calendar.my_council
    hide_when_empty: true       # nothing all window: no section at all
  - type: calendar
    entity: calendar.family
    show_empty: false           # nothing that day: no row for that day
  - type: workday
    entity: calendar.workday_calendar
    show_day_labels: false      # one row per day, but unlabelled
    show_title: false           # no "Workday" heading above it
```

A section whose rows already say what they are does not need a heading — "Workday" above a row
reading *Workday* is twice the words for one fact. Strip the heading, the day labels and the
empty rows and a section becomes a single line, which is often all it was ever worth.

### Laying a section out

`layout: inline` runs a whole section together on one line and lets it wrap, instead of giving
each day a row. For a section whose answer is a few words, a grid is more structure than the
content deserves.

`variant: banner` goes further and draws the section as one centred strip of white text on a
colour — for the one thing on a card that should read before everything else:

```yaml
plugins:
  - type: workday
    entity: calendar.workday_calendar
    variant: banner
    color: var(--info-color)
    off_label: Day off
```

A banner sets `layout: inline` and turns off the heading and day labels, because a strip with a
heading above it and a column of days beside it is just a section again. Each of those can still
be set back explicitly. Sections draw in the order you list them, so a banner goes at the top by
being the first plugin.

### Wording an item yourself

Every plugin takes templates that rewrite what its provider returned, so no provider has to grow
wording options of its own:

```yaml
  - type: waste
    entity: calendar.my_council
    item_template: "{{ item.label | replace(' Waste', '') }}"
    item_icon_template: "{{ '' }}"
```

In scope: `item` (every field the card receives — `label`, `detail`, `icon`, `start`, `end`,
`all_day`, `state`, `placeholder`, `data`), plus the same `day`, `date`, `offset`, `distance`
and `is_today` the `template` provider gets. Rendering happens once in Python, for the same reason: every viewer
sees the same words at the same moment.

An empty render clears the detail or the icon. A template that fails for *every* item is reported
as the section's error; one that fails for some leaves those items alone and logs it.

### Writing a whole section

The item templates adjust what a provider found. `section_template` replaces the layout outright,
so a section can be written the way a notification message is — one template, everything in scope:

```yaml
  - type: workday
    entities: [calendar.workday_calendar, calendar.school_days_calendar]
    section_template: >-
      {% if today | selectattr('state', 'eq', 'on') | list %}
      **Up today:** {{ today | selectattr('state', 'eq', 'on')
                             | map(attribute='label') | join(', ') }}
      {% else %}Nothing on today.{% endif %}
```

In scope:

| | |
| --- | --- |
| `days` | Every day, each with `date`, `day`, `offset`, `distance`, `is_today` and `items` |
| `items` | Every item across every day, flattened |
| `today` | The first day's items — the first row shown, which is today unless the card has been moved |
| `tomorrow` | The second day's items, or empty |

Each item is the same mapping the card receives — `label`, `detail`, `icon`, `start`, `end`,
`all_day`, `state`, `placeholder`, `data`.

The result is rendered as Markdown where Home Assistant's own element is available, and otherwise
as text that keeps its line breaks. A section template that renders to nothing counts as empty, so
it works with `hide_when_empty`. One that fails is the section's error.

Options that arrange rows — `layout`, `show_day_labels`, `show_empty` — no longer apply, because
there are no rows left to arrange.

Note that Home Assistant's template sandbox blocks mutating methods, so `list.append` raises
rather than building a list. Build strings in the loop, or concatenate with `+`.

#### Worked example: a bin-night message

The wording a phone alert uses, rebuilt from the card's own data. `data.lid` comes from the
`waste` provider, so the template only has to do the sentence:

```yaml
  - type: waste
    entity: calendar.my_council
    show_title: false
    show_day_labels: false
    hide_when_empty: true
    empty_label: ""
    section_template: >-
      {%- macro bins(items) -%}
        {%- for i in items -%}
          {{- i.label | lower }}{{ ' (' ~ i.data.lid ~ ' lid) bin' if i.data.lid }}
          {%- if not loop.last %}{{ ' and ' if loop.revindex0 == 1 else ', ' }}{% endif -%}
        {%- endfor -%}
      {%- endmacro -%}
      {%- set out = today | selectattr('state', 'eq', 'on') | list -%}
      {%- set next = tomorrow | selectattr('state', 'eq', 'on') | list -%}
      {%- set due = out if out else next -%}
      {%- if due -%}
      Bin night – {{ due | map(attribute='label') | map('capitalize') | join(', ') }}
      Put out the {{ bins(due) }}. Collection is {{ 'today' if out else 'tomorrow' }}.
      {%- endif -%}
```

> Bin night – General waste, Recycling, Glass
> Put out the general waste (red lid) bin, recycling (yellow lid) bin and glass (purple lid)
> bin. Collection is tomorrow.

Today wins over tomorrow, being the sooner of the two. `empty_label: ""` keeps the placeholder
row out of `today`, and the template renders to nothing when no bins go out, so
`hide_when_empty` drops the section entirely.

### Icons

Three ways, in order of how much you need to say:

```yaml
  - type: waste
    entity: calendar.my_council
    show_icons: false                        # all of them

  - type: waste
    entity: calendar.my_council
    hide_icons_for: [hard waste, general]    # the ones that match

  - type: waste
    entity: calendar.my_council
    item_icon_template: >-                   # anything else
      {{ item.icon if is_today else '' }}
```

`hide_icons_for` matches a substring of the label, ignoring case, like the waste provider's own
icon overrides — "general" catches "General Waste" without anyone reproducing their council's
exact wording. It matches the label **as it will read**, so a pattern follows what is on screen
even when `item_template` has rewritten it.

`item_icon_template` is handed the icon the provider chose, so returning it unchanged keeps it and
returning nothing drops it. Reach for it when the condition is not about the label.

The icon is stripped from the item before any renderer sees it, so a plugin someone else wrote
obeys `show_icons` without having to know the option exists.

Dropping the day labels only makes sense when the rows say which day they are by themselves, or
when there is one day to show — otherwise two unlabelled rows are a guess. With the column gone
the items take the full width rather than keeping its indent.

A row that only stands in for having found nothing — `waste`'s "No collection" — counts as empty
for `show_empty` too, so `show_empty: false` removes it. Placeholders are never content, whether
the question is about one day's row or a whole section.

### Showing fewer days than the card asked for

The card's `days` says how far ahead to look. A plugin's `days` says how much of that this section
cares about — a count, for the first so many, or the exact offsets:

```yaml
  - type: workday
    entities: [calendar.workday_calendar, calendar.school_days_calendar]
    variant: banner
    days: 1                 # today only
    hide_when_empty: true   # and nothing at all if today is quiet
```

`days: [1]` is tomorrow only, `days: [0, 2]` today and the day after next. A day keeps its own
offset through the filter, so a section showing only tomorrow still labels it *Tomorrow*. Asking
for an offset the card never fetched leaves it out rather than erroring: how far ahead to look is
the card's business.

`hide_when_empty` is applied **after** this, which is what makes the pair above work — a section
showing only today is empty when today is empty, whatever tomorrow holds.

`hide_when_empty` is the difference between "no bins tomorrow" and "no bins this week". The first
is worth a row; the second is usually worth no section at all:

```yaml
  - type: waste
    entity: calendar.my_council
    hide_when_empty: true
```

A row that only stands in for having found nothing — `waste`'s "No collection" — does not count as
something found, so it cannot keep a section alive on its own. A plugin that *failed* is never
hidden: "nothing on" and "I could not tell you" are different answers, and a section that vanished
because its entity was renamed would be the worst of both. If every section hides itself, the card
says "Nothing on" rather than drawing an empty box.

### How days are named

The day column, and the `date` control's own label, use one rule:

| How far from today | Reads as |
| --- | --- |
| yesterday, today, tomorrow | **Yesterday**, **Today**, **Tomorrow** |
| anything else inside a week | the weekday — **Thursday** |
| a week or more away | the date — **13 Dec** |
| …and in a different year from today | the date with the year — **3 Jan 2027** |

A weekday name only says which day it is while there is one of each. Exactly a week out is the
same weekday as today, so that is where it stops and the date takes over — the month being the
thing the weekday failed to say. The year is added only once it is actually news, which is when
the day has fallen into a different calendar year from today, not when it is merely twelve months
off.

A card that never leaves today and tomorrow never sees any of this. It matters once a `date`
control is stepping the card around, or `offset` has set it somewhere else to begin with.

The month and weekday are written in your Home Assistant language, by the browser, and the whole
rule is the card's rather than the backend's — `dayLabel(day)` on the render context gives a
plugin the same answer.

## The providers that ship

### `calendar`

Events from any calendar entity, through the `calendar.get_events` action — so recurrence,
all-day events and every calendar platform work without special cases.

| Option | Default | |
| --- | --- | --- |
| `entity` | required | A `calendar.*` entity |
| `limit` | none | At most this many events per day, then a `+N more` row |
| `all_day` | `true` | Include all-day events |
| `timed` | `true` | Include events with times |
| `show_span` | `true` | Add "Day 2 of 4" to events that run for more than a day |
| `tomorrow_before` | none | Also show the next day's events starting before this time |

An event is shown on **every** day it touches, not only the day it starts, so a shift running
past midnight appears on both. An event's end is exclusive: something finishing at midnight
belongs to the day before it.

`limit` adds a `+N more` row rather than dropping the rest in silence, so a limit of 3 on a busy
day draws four rows. A day that reads "Book club" when four things are on is worse than a day
that is one row taller than you asked for.

#### All-day events

An all-day event is drawn with an **All day** badge where a timed event would show its time.
Without it the row is only distinguishable by the empty space on the right, which reads as a
time that went missing rather than an event that never had one.

What counts as all-day is Home Assistant's own definition, not a guess: an event whose start is
a plain date rather than a date and time. An event booked from midnight to midnight is a timed
event by that reckoning, and is drawn as one.

#### An early start tomorrow

A card showing only today will not mention a 7am flight tomorrow until the morning it leaves.
`tomorrow_before` pulls the next day's early events back onto the card:

```yaml
  - type: calendar
    entity: calendar.family
    tomorrow_before: "09:00"
```

```
Calendar
  Today     Physio – Zehra                4:00 pm
            [Tomorrow] Flight JQ 504      7:20 am
```

They are added to the **last day the section itself draws**, and they arrive after that day's
own events rather than sorted in among them — a 7am flight sorted by time would sit above this
afternoon's appointments. On a section already showing tomorrow, nothing is carried back onto
today, because tomorrow is there in full: its last day gains the morning after's instead. So
nothing is ever drawn twice.

The section's last day, not the card's, and the difference matters whenever a section shows
fewer days than the card around it — a card holding today and tomorrow for the bins, with a
calendar section set to `days: 1`. There the cutoff looks at tomorrow and carries onto today,
which is the only day that section has to put it on.

Only events with times are carried. An all-day event has no start for a cutoff to compare
against, so it would qualify every single day the option was on.

The badge is named by the card, so it says *Tomorrow* on a card showing one day and the weekday
on a longer one. The time shown is the event's own, in the card's timezone — which is also the
clock the cutoff is read on, since that is what decides which day an event is on in the first
place.

#### Events that run for more than a day

A four-day camping trip is one event on four days, and drawn plainly it reads as the same thing
happening again each morning. `show_span` adds which day of how many it is:

```
Calendar
  Today     Conference        Melbourne · Day 3 of 4
            School concert
            Camping           Day 1 of 4
  Tomorrow  Conference        Melbourne · Day 4 of 4
            Camping           Day 2 of 4
            Pupil free day
```

The count is of the **whole** event, not the part on the card: a trip that started last week is
on its fifth day today, not its first. A one-day event is never labelled "Day 1 of 1", and a
location is kept alongside rather than replaced.

A multi-day event shows its **start time on the first day and no time after it**, which is how
Home Assistant's own calendar draws the bar. A row has space for a clock and nothing else, so
printing both times on every day of the span says something untrue: a stay running from the
29th at 8am to the 17th at 6pm would read "8:00 am – 6:00 pm" on the 30th, and read it again on
the 31st, as though it began and ended inside each of those days. Where it really runs between
is in the dialog, which has the room to say so.

Every event carries its span in `data`, whether or not `show_span` is on, so you can word it
yourself:

| | |
| --- | --- |
| `day_number` | Which day of the event this row is, counting from its real first day |
| `day_count` | How many days the event runs in total |
| `first_day`, `last_day` | The event's own first and last dates, as `YYYY-MM-DD` |
| `multi_day` | Whether `day_count` is more than one |
| `all_day` | Whether it is an all-day event |
| `other_timezone` | The offset the calendar stated, when it was not the local one. Absent otherwise |
| `location` | Where the event is. Absent when it has nowhere attached |
| `entity` | The calendar entity it came from, so a section holding several can say which |

```yaml
  - type: calendar
    entity: calendar.family
    show_span: false
    item_template: >-
      {{ item.label }}
      {%- if item.data.multi_day %} (until
      {{ as_timestamp(item.data.last_day) | timestamp_custom('%a %-d %b') }}){% endif %}
```

> Camping (until Mon 7 Dec)

#### Opening an event

Clicking a calendar row opens a dialog with the event in full: its whole span with the dates
written out, where it is, its description, and the calendar it came from with the time that
calendar last changed. Keyboard works too — the row takes focus, and Enter or Space opens it.

It is laid out, worded and dated the way Home Assistant's own event dialog is, down to which
facts share an icon, because the two sit one click apart on the same screen and a difference
in either would read as a difference in the event. A span running over more than one day also
says which day of how many this is, which the built-in dialog has no notion of.

This is the card's own dialog rather than the one the calendar panel opens. That one is loaded
on demand by the panel and is simply not defined on an ordinary dashboard.

Rows from the other providers are not clickable. The waste and workday providers share the
calendar's fetching but build their own rows, and a bin has no description or place to show.

#### Events booked in another timezone

An event your calendar stated in another timezone is drawn with its time marked, because the
time on the card is a converted one and otherwise looks exactly like a local one. A meeting
booked as 9am in Brisbane shows as 10am in Melbourne over summer, which is correct and not
what you booked.

The offset is compared at the event's own moment, not at today, so an event from the other
side of a daylight-saving change is still read as local. UTC is not counted: several
integrations serialise in UTC as a storage convention rather than because the event belongs
there, and counting it would mark ordinary local events.

**Most calendar platforms throw this away before the card sees it.** `caldav` and
`local_calendar` both convert every event to Home Assistant's timezone as they read it, so
nothing on them will ever be marked. `google` passes the event's own offset through, so it
works there. Nothing in a card can recover a zone its calendar has already discarded.

### `workday`

Whether each day is a working day.

| Option | Default | |
| --- | --- | --- |
| `entity` | one of these | The workday integration's `calendar.*` entity |
| `entities` | one of these | Several calendars, for one line that answers about each |
| `working_label` | `Workday` | |
| `off_label` | `Not a workday` | |
| `working_icon` | `mdi:briefcase` | |
| `off_icon` | `mdi:briefcase-off` | |
| `show_off` | `true` | Say so on the days this calendar answers no |

"Is it a workday" and "is it a school day" are the same question asked of different calendars, so
one plugin reads as many as you like. Each entry is an entity id, or a mapping that overrides the
wording for that calendar alone:

```yaml
  - type: workday
    title: The day
    layout: inline
    entities:
      - calendar.workday_calendar
      - entity: calendar.school_days_calendar
        working_label: School day
        off_label: No school
        working_icon: mdi:school
        off_icon: mdi:school-outline
```

With `layout: inline` that is one line reading *Workday · No school*, rather than two sections of
one row each. Anything an entry does not set falls back to the plugin's own setting, so two
calendars that differ only in name need one line each.

`show_off: false` drops a calendar's answer on the days it says no, which is usually what you want
for the second one on a line — *Workday · No school* is noise, *Workday* on its own is the answer,
and the school only needs mentioning on the days it is on:

```yaml
    entities:
      - calendar.workday_calendar
      - entity: calendar.school_days_calendar
        working_label: School day
        show_off: false
```

Every calendar answering no then leaves the section empty, so `hide_when_empty` makes the whole
thing disappear on a quiet day.

Point this at the workday **calendar**, not its binary sensor. The sensor is built with a fixed
`days_offset` and can only ever report on the one day that offset picks, so answering for
tomorrow would need a second config entry. The calendar has no such limit.

Every day gets a row, including days off: a blank row would read as "not known" when the answer
is in fact no.

### `waste`

Which bins go out.

| Option | Default | |
| --- | --- | --- |
| `entity` | required | A collection calendar, e.g. from `waste_collection_schedule` |
| `icons` | `{}` | Map of substring → icon, checked before the built-in guesses |
| `lids` | `{}` | Map of substring → lid colour, checked before the built-in guesses |
| `empty_label` | `No collection` | Set it to `""` to leave quiet days blank |

To show the bins only when there are bins, use `hide_when_empty: true` — the "No collection"
row does not count as a collection. `empty_label: ""` is the different, narrower thing: keep
the section, but leave its quiet days blank.

Icons are guessed from the event summary — general, recycling, green, glass, hard waste and the
usual synonyms. If your council names a stream something else, map it:

```yaml
  - type: waste
    entity: calendar.my_council
    icons:
      yellow lid: mdi:recycle
```

Each item also carries `data.lid` — the bin's lid colour, guessed from the same summary. The
colours are standardised (AS 4123.7), so red, yellow, green and purple are known rather than
configured, and a stream that is not a wheelie bin at all — hard waste — has no lid. Override
the same way as the icons, with `""` to say a stream has no lid:

```yaml
    lids:
      yellow lid: yellow
      bundled branches: ""
```

### `weather`

What the sky is going to do.

| Option | Default | |
| --- | --- | --- |
| `entity` | required | A weather entity |
| `forecast` | `daily` | `daily`, `twice_daily` or `hourly` |
| `show_temperature` | `true` | Put the temperature in the detail line |
| `show_precipitation` | `true` | Put the rain chance or amount in the detail line |

`daily` gives one row per column and is what you want on a two day card. The other two are
grouped onto the day they fall on, in local time, so a day holds several rows — and a
`twice_daily` night half is labelled "overnight", because "Sunny" above "Clear" otherwise reads
as a contradiction.

```yaml
  - type: weather
    entity: weather.forecast_home
```

> ☀️ **Sunny** — 14–31°C, 0% chance of rain
> 🌧️ **Rain** — 12–19°C, 90% chance of 8 mm

Temperatures read low first, since the low is the one people plan around, and a forecast with
only one figure is not dressed up as a range. Units follow the instance, not the provider.

The whole forecast entry is passed through in `data`, under the names Home Assistant gave it, so
a template can reach for anything the forecast carried without an option being added for it:

```yaml
  - type: weather
    entity: weather.forecast_home
    days: [0]
    item_template: >-
      {{ item.label }}, up to {{ item.data.temperature | round }}{{ item.data.temperature_unit }}
      {%- if item.data.wind_speed > 40 %}, windy{% endif %}
```

Conditions are translated rather than echoed — `partlycloudy` becomes "Partly cloudy". One this
does not know keeps its own name, which is more use than "Unknown".

### `group`

Several plugins on one line.

| Option | Default | |
| --- | --- | --- |
| `plugins` | required | A list of plugins, written exactly as they would be on the card |

The card puts each plugin in its own section, which is right when the sections are about
different things and wrong when they are about the same thing. Whether today is a school day and
what the sky is doing are both "what sort of day is it", and two banners say that worse than one
line does.

A group resolves each of its children for the same window and merges what they found onto the
same days, in the order written. To the card it is one section like any other, so the banner,
`days`, `layout` and `section_template` all still apply:

```yaml
  - type: group
    title: The day
    variant: banner
    color: var(--info-color)
    days: [0]
    plugins:
      - type: workday
        entities:
          - calendar.workday
          - entity: calendar.school_days
            working_label: School day
            show_off: false
        off_label: Day off
      - type: weather
        entity: weather.forecast_home
        show_temperature: false
        show_precipitation: false
        item_template: >-
          {{ item.label }} {{ item.data.templow | round }}–{{ item.data.temperature | round }}{{ item.data.temperature_unit }}
```

> **Workday · Partly cloudy 17–26°C**

Each child is worded on its own — `item_template`, `item_detail_template`, `item_icon_template`
and `hide_icons_for` all apply per child — which is how the weather is shortened without
touching the school day. Turn the forecast's own detail off when the template already says the
temperature, or it is printed twice.

For one sentence rather than a row each, put a `section_template` on the group; it sees every
child's items together:

```yaml
    section_template: "{{ today | map(attribute='label') | join(' · ') }}"
```

A child that cannot resolve is named rather than swallowed — *"plugin 2 (weather):
weather.nope does not exist"* — because "it does not exist" on a line holding three plugins does
not say which one meant it. A group cannot contain another group.

### `template`

Anything Home Assistant can answer with a template. Rendered once per day, in Python, so every
viewer sees the same answer at the same moment.

| Option | Default | |
| --- | --- | --- |
| `template` | required | Renders the item's label |
| `detail` | none | Renders secondary text |
| `icon_template` | none | Renders the icon |
| `hide_empty` | `true` | Drop the row when the label renders blank |

In scope: `day` (a date), `date` (ISO string), `offset`, `distance` and `is_today`. Use `offset`
rather than `is_today` if you might ask for more than two days.

`offset` is where the day sits in the window — `0` is the first day shown — which is what you want
for indexing a forecast. `distance` is how far it is from today, which is the same number until a
`date` section moves the card, and `is_today` is `distance == 0`.

A template that fails on **every** day is reported as the section's error, because a typo should
not look like an empty diary. One that fails on only some days keeps the days it managed and logs
the rest: with several days in play, that is usually an entity missing on one of them.

### `date`

The odd one out. Every other provider answers *what is on this day*; this one answers *which day*,
and what it draws is a control rather than information: two arrows that move the whole card
backwards and forwards.

```yaml
type: custom:today-tomorrow-card
days: 2
plugins:
  - type: date
  - type: group
    variant: banner
    plugins:
      - type: weather
        entity: weather.home
      - type: workday
        entity: calendar.school_term
  - type: calendar
    entity: calendar.family
```

| Option | Default | |
| --- | --- | --- |
| `min` | `-365` | Furthest back the arrows will go, in days from today |
| `max` | `365` | Furthest forward |
| `step` | `1` | Days moved per press |
| `show_label` | `true` | Show which day the card is on, centred on the row |
| `show_today` | `false` | Add a **Today** button between the arrows |
| `today_label` | `Today` | What that button says |

The arrows sit hard right, where they are always in the same place; the day name is centred on the
row. An arrow that would pass `min` or `max` is disabled rather than doing nothing.

There are two ways back to today, and you get exactly one of them. By default the day name becomes
a button once the card is off today — no extra furniture, but you have to find it. `show_today`
puts a **Today** button between the arrows instead, which says so out loud; the day name then goes
back to being a label. It is disabled, not hidden, while the card is already on today, so the row
does not change width as you step.

`today_label` is what that button says — `Now`, `Back`, or the word for it in your own language.

With that button there, the day name is dropped while the card is on today: the button has already
said which day it is, and *Now · Today* is the same fact twice. Step away and the name comes back,
because *Tuesday · Now* is two facts rather than one. The room kept for the control is measured
after drawing rather than written into the stylesheet, so a longer word pushes the line over
instead of running underneath it.

It takes one line of its own and draws no heading, no day name beside it and no empty rows for the
other days of the window — a control wants none of that furniture. Each of those is an ordinary
section option, so setting `show_title: true` puts the heading back.

Three things are worth knowing:

**It moves the card, not itself.** Every section is always answering about the same days, so one
`date` section anywhere on the card moves all of them. Two of them on one card is two handles on
the same door.

**Where it is, is not saved.** Stepping to tomorrow is looking at something, not editing the
dashboard, so it lasts as long as the card is on screen and starts again from `offset` on the next
load. A card on a wall tablet that someone nudged is back where it belongs after a refresh.

**`offset` is relative, and stays relative.** A card sitting on tomorrow at midnight rolls over to
the new tomorrow, like every other card, rather than staying on a date that has since gone past.

**In a group it changes shape.** On a line rather than in a column, the arrows leave the flow for
the right-hand edge and the day name becomes an ordinary item, centred along with everything else.
So the banner still reads as the sentence it was, with the control beside it rather than through
it:

```yaml
  - type: group
    variant: banner
    color: var(--info-color)
    plugins:
      - type: date
        show_today: true
        today_label: Back
      - type: workday
        entity: calendar.school_term
      - type: weather
        entity: weather.home
```

which draws as `Today · School day · Partly cloudy 19–24°C` centred in the banner, with
`‹ Back ›` pinned to its right-hand end.

Room is kept clear on both sides, not just the control's own — reserving one side would centre the
sentence on what is left of the banner rather than on the banner. A line too long for what remains
wraps above the control instead of running underneath it.

## Writing your own

Two extension points, and they do not overlap. **Python providers fetch and normalise. JavaScript
plugins draw.** A data source needs no UI code, and a different look needs no Python.

### A provider, in Python

Any integration can add provider types by shipping a `today_tomorrow.py` module. It is picked up
whether it loads before this integration or long after, so installation order does not matter.

```python
# custom_components/my_integration/today_tomorrow.py
import voluptuous as vol
from homeassistant.core import HomeAssistant

from custom_components.today_tomorrow.models import Item, Window
from custom_components.today_tomorrow.provider import Found, Provider, RegisterProvider


class TideProvider(Provider):
    type = "tides"
    default_title = "Tides"
    default_icon = "mdi:waves"
    config_schema = vol.Schema({vol.Required("station"): str})

    async def async_resolve(self, config, window: Window) -> Found:
        return {day: [Item(label="High 1.8 m", all_day=True)] for day in window.dates}

    def tracked_entities(self, config) -> set[str]:
        """Entities whose changes should push a new payload to the card."""
        return {"sensor.tide_height"}


async def async_register_today_tomorrow_providers(
    hass: HomeAssistant, register: RegisterProvider
) -> None:
    register(TideProvider(hass))
```

A provider is never told which day is "today" — it is handed a window and answers for each day in
it. One that special-cased the first day would break as soon as someone asked for three.

Add `options` and your provider gets a form in the visual editor:

```python
    options = (
        {"name": "station", "required": True, "selector": {"text": {}}},
        {"name": "high_only", "selector": {"boolean": {}}},
    )
```

Each entry is a Home Assistant form field, and the editor renders `entity`, `boolean`, `text`,
`number`, `icon`, `template` and `select` selectors. Describing is not validating: `config_schema`
still decides what is accepted, and an option left out of `options` can still be set in YAML.

A provider that raises takes out its own section, with the error shown in place of its rows. The
rest of the card still draws.

Raise `ProviderError` for anything the person editing the card can fix — a renamed entity, a
credential that has expired — and its message is shown as-is. Anything else is treated as a bug:
the section reports the exception class with it, and the traceback goes to the log.

### A renderer, in JavaScript

```js
window.todayTomorrowPlugins.register({
  type: 'tides',
  render: (item, context) => html`
    <div class="item">${item.label} ${item.start ? context.formatTime(item.start) : ''}</div>
  `,
});
```

Registering a `type` that already has a renderer replaces it, which is how you change the way a
built-in draws without forking the card. Registering after the card has drawn triggers a redraw,
so load order does not matter here either.

`context` carries `formatTime` and `formatDate`. Use them rather than formatting yourself: the
backend deliberately sends raw ISO timestamps, because whether a time reads as `19:00` or
`7:00 pm` is the browser's business, not Python's. `dayLabel(day)` is the card's own naming, by
the rule in [How days are named](#how-days-are-named).

It also carries `anchor`, how far the card is from today in days, and `shift(by)`, which moves it
and resubscribes. That is how the built-in `date` control works, and there is nothing privileged
about it: `shift(-context.anchor)` goes back to today, and the card clamps whatever it is given.

`openDetail(item)` opens the card's event dialog on an item. Your rows can use the same dialog
the built-in ones do rather than each growing a popup of its own; it draws whatever of the
calendar keys the item carries, and leaves out the lines it has nothing for.

`layout` is the one in force — `rows` or `inline` — with the card's default and a banner's own
preference already applied, which `section.layout` has not. Check it if your renderer should draw
differently on a line than in a column; the `date` control uses it to decide whether to take the
full width or pin itself to the right-hand edge.

A renderer is chosen by the section's type, except where an item names one itself. That is what a
`group` sets on everything it gathers, so a bin merged onto a line with the weather still draws as
a bin rather than as whatever draws a group.

A Python provider can say how it would rather be presented, for the cases where it is a shape
rather than a list:

```python
class DateProvider(Provider):
    defaults = {"show_day_labels": False, "show_title": False}
```

Only the keys the resolver owns, and only ever a default: a section that sets one explicitly wins,
a card that sets it card-wide does not.

### Restyling with card-mod

[card-mod](https://github.com/thomasloven/lovelace-card-mod) works on this card. A `card_mod:` key
at card level is passed through untouched — the card ignores what it does not recognise, and only
ever sends its `plugins`, `days` and `offset` to the backend.

```yaml
type: custom:today-tomorrow-card
card_mod:
  style: |
    ha-card { --tt-banner: #2d6a4f; }
    .item .label { font-weight: 600; }
    .section.banner { border-radius: 24px !important; }
plugins: [...]
```

**Ties go to the card.** Its own styles live in a constructed stylesheet, which the browser cascades
*after* the `<style>` card-mod adds, so a rule of equal specificity loses even though it was written
later. Anything the card already sets — `border-radius` on a banner, `--mdc-icon-size` on the arrows
— needs `!important` or more specificity. Anything the card does not set, such as `font-weight` or a
custom property like `--tt-banner`, applies as written. The two values the card writes as inline
styles, a banner's `--tt-banner` and the room reserved beside the `date` control, need `!important`
for the same reason.

For a banner's colour prefer setting `--tt-banner` over `background`: it is the supported way in and
needs no `!important`.

The class names above are the hooks: `.content`, `.section` (plus `.banner`), `.section-title`,
`.row` / `.row.no-days`, `.inline`, `.day`, `.items`, `.item` (plus `.muted`, `.empty`, `.bin`,
`.workday.yes`, `.workday.no`) with `.label`, `.icon`, `.when` and `.detail` inside it, the `date`
control's `.date-nav`, `.date-name`, `.date-arrows`, `.date-step` and `.date-today`, and
`.section-error`, `.card-error`, `.loading` and `.nothing` for the cases where there is nothing to
draw.

Restyling the `date` control is safe: the room kept clear beside it is measured from the control
itself, so a bigger button or wider icons move the sentence over rather than ending up underneath
it.

A `card_mod` key written inside a *plugin* is rejected, because each provider validates its own
options strictly. Only the card-level one is passed through — which is the only one card-mod reads
anyway.

## How it fits together

The card holds no logic about what anything means. It opens one subscription with its own
configuration; the integration resolves that into sections and pushes a new payload when
something changes.

A card is refreshed when an entity one of its providers named changes, and at local midnight —
because at midnight every row means a different date whether or not any state moved. Changes are
debounced, so a dozen calendars rolling over together cost one round of provider calls.

## Developing

```bash
npm install
npm run build          # bundles the card into custom_components/today_tomorrow/www/
python -m pytest       # backend tests
ruff check . && ruff format --check .
```

The built bundle is committed. A release has to carry it, and installing from a checkout should
not require Node.
