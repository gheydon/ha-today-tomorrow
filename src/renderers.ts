/**
 * How the built-in provider types draw.
 *
 * Registered through the same public registry anyone else uses, so the
 * built-ins are not privileged: a plugin can replace any of them, and the
 * contract they rely on is the one third parties get.
 */

import { html, nothing } from 'lit';
import type { Item, PluginRegistry, RenderContext } from './types';

/**
 * The offset a calendar stated, where it was not the local one.
 *
 * Set by the calendar provider, and only when the two differ, so its presence
 * is the whole answer: there is nothing here to compare.
 */
function elsewhere(item: Item): string | null {
  const stated = item.data?.other_timezone;
  return typeof stated === 'string' && stated ? stated : null;
}

/**
 * Whether this is an all-day calendar event.
 *
 * Read out of `data` rather than from `item.all_day`. That flag means "there
 * is no time to draw here", and every provider without a clock sets it: bins,
 * workday, templates, the date control, and the "+n more" counter a limit
 * leaves behind. Styling on it would dress all of those as events. The
 * calendar provider is the only one that reports `all_day` in `data`, so this
 * marks events and nothing else.
 */
function isAllDay(item: Item): boolean {
  return item.data?.all_day === true;
}

/**
 * Whether this row came from the calendar provider.
 *
 * The same asymmetry the badge rests on, read one step wider: `data.all_day`
 * is reported by that provider and no other, so its presence — true or false
 * — marks an event, where its being true marks an all-day one. The waste and
 * workday providers share the fetching but build their own rows, and those
 * carry no summary, place or description for a dialog to put on screen.
 */
function isEvent(item: Item): boolean {
  return typeof item.data?.all_day === 'boolean';
}

/** How many days the event runs, and which of them this row is. */
function span(item: Item): { number: number; count: number } {
  const count = item.data?.day_count;
  const number = item.data?.day_number;
  return {
    count: typeof count === 'number' ? count : 1,
    number: typeof number === 'number' ? number : 1,
  };
}

/**
 * The day a carried-in event actually belongs to, named the card's way.
 *
 * Set by the calendar provider when `tomorrow_before` pulled an early start
 * back onto the card's last day. The name is asked of the card rather than
 * written here: the day after a card showing only today is "Tomorrow", and
 * the day after a longer one is a weekday, and only the card knows which.
 */
function carriedFrom(item: Item, context: RenderContext): string | null {
  if (item.data?.tomorrow !== true) {
    return null;
  }
  const day = item.data?.first_day;
  if (typeof day !== 'string' || !day) {
    return null;
  }
  return context.dayLabel({
    ...context.day,
    date: day,
    offset: context.day.offset + 1,
    items: [],
  });
}

/**
 * The badges that say what kind of row this is.
 *
 * Before the label, where a calendar app puts them, and in the order the facts
 * matter: which day it belongs to, then whether it has a time. A mark at the
 * far right would be explaining the empty time slot from the other side of it.
 */
function badges(item: Item, context: RenderContext) {
  const carried = carriedFrom(item, context);
  return html`${carried ? html`<span class="badge next">${carried}</span>` : nothing}${isAllDay(item)
    ? html`<span class="badge all-day">All day</span>`
    : nothing}`;
}

/**
 * Times for a timed item, nothing for an all-day one.
 *
 * A multi-day event says its start on the first day and nothing on the days
 * after it, which is how Home Assistant's own calendar draws the bar. Both
 * times on every day would be a fiction: the clock is all that is kept here
 * and the date is dropped, so a stay running to the seventeenth reads as
 * finishing this evening, and reads the same way again tomorrow. Where it
 * really runs between is in the dialog, which has the room to say so.
 */
function when(item: Item, context: RenderContext) {
  if (item.all_day || !item.start) {
    return nothing;
  }
  const { number, count } = span(item);
  if (count > 1 && number > 1) {
    return nothing;
  }
  const start = context.formatTime(item.start);
  // Across days there is no range to draw: the end falls on another date,
  // and the clock by itself would not say which. An item ending at the same
  // minute it starts reads oddly as a range too.
  const end = count > 1 || !item.end ? null : context.formatTime(item.end);
  const times = end && end !== start ? `${start} – ${end}` : start;
  const zone = elsewhere(item);
  // Titled rather than written out: the row is usually narrow, and the offset
  // matters to whoever stops to ask why the time is marked at all.
  return zone
    ? html`<span class="when elsewhere" title="Booked at UTC${zone}, shown in local time"
        >${times}</span
      >`
    : html`<span class="when">${times}</span>`;
}

function icon(item: Item) {
  return item.icon ? html`<ha-icon class="icon" .icon=${item.icon}></ha-icon>` : nothing;
}

/** The fallback, and what most providers want. */
export function renderItem(item: Item, context: RenderContext) {
  const event = isEvent(item);
  const classes = [
    'item',
    item.state === 'off' || item.placeholder ? 'muted' : '',
    elsewhere(item) ? 'elsewhere' : '',
    event ? 'clickable' : '',
  ]
    .filter(Boolean)
    .join(' ');
  // The gaps between these are load-bearing: they are what separates a time
  // from the detail beside it, and closing them up runs the two together.
  const body = html`
    ${icon(item)}
    ${badges(item, context)}
    <span class="label">${item.label}</span>
    ${when(item, context)}
    ${item.detail ? html`<span class="detail">${item.detail}</span>` : nothing}
  `;

  if (!event) {
    return html`<div class="${classes}">${body}</div>`;
  }

  // A div given the part rather than a button element: a row is a line of
  // several pieces, and a button brings styling of its own to argue with on
  // every theme the card has to live under. What a button would have come
  // with for the keyboard is written out instead.
  const open = () => context.openDetail(item);
  return html`
    <div
      class="${classes}"
      role="button"
      tabindex="0"
      @click=${open}
      @keydown=${(pressed: KeyboardEvent) => {
        if (pressed.key === 'Enter' || pressed.key === ' ') {
          // Space scrolls the page otherwise, which on a card near the fold
          // moves the row out from under whoever just chose it.
          pressed.preventDefault();
          open();
        }
      }}
    >
      ${body}
    </div>
  `;
}

/**
 * The date control: arrows that move the card, and where it is pointing.
 *
 * Two shapes, because the two layouts want different things of it. In a
 * column it is a line of its own, so it takes the whole width: day name
 * centred, arrows hard right. On a line — which is what a banner or a group
 * is — it has company, so the day name joins the flow and centres with
 * everything else, and only the arrows are pinned to the right edge. Adding
 * the control to a group therefore leaves the sentence where it was.
 */
function renderDate(item: Item, context: RenderContext) {
  const data = item.data as {
    min?: number;
    max?: number;
    step?: number;
    show_label?: boolean;
    show_today?: boolean;
    today_label?: string;
  };
  const step = Math.max(1, Math.trunc(data.step ?? 1));
  const min = data.min ?? -365;
  const max = data.max ?? 365;
  const away = context.anchor !== 0;
  const today = data.show_today === true;
  // Blank falls back rather than drawing an empty button: a control with
  // nothing on it is a gap the card has no way to explain.
  const todayLabel = (data.today_label ?? '').trim() || 'Today';
  const name = context.dayLabel(context.day);
  const describe = (word: string) => (step === 1 ? `${word} day` : `${word} ${step} days`);
  const home = () => context.shift(-context.anchor);

  // Between the arrows rather than beside them: it is the middle of the three
  // places the card can be sent, and the group reads as one control instead
  // of a pair with something tacked on. Disabled rather than dropped when
  // there is nowhere to go back to, so the row does not change width as the
  // card moves.
  const arrows = html`
    <div class="date-arrows">
      <button
        class="date-step"
        title=${describe('Previous')}
        aria-label=${describe('Previous')}
        ?disabled=${context.anchor - step < min}
        @click=${() => context.shift(-step)}
      >
        <ha-icon icon="mdi:chevron-left"></ha-icon>
      </button>
      ${today
        ? html`<button
            class="date-today"
            title="Back to today"
            ?disabled=${!away}
            @click=${home}
          >
            ${todayLabel}
          </button>`
        : nothing}
      <button
        class="date-step"
        title=${describe('Next')}
        aria-label=${describe('Next')}
        ?disabled=${context.anchor + step > max}
        @click=${() => context.shift(step)}
      >
        <ha-icon icon="mdi:chevron-right"></ha-icon>
      </button>
    </div>
  `;

  // The day name says which day the card is on, which on today is the one
  // thing the Today button has already said. So with that button there it
  // appears only once the card has moved: "Now" beside "Today" is the same
  // fact twice, while "Tuesday" beside it is the pair of facts worth having.
  //
  // It carries the way back only when nothing else does — never while the
  // card is already on today, since a control that does nothing is worse
  // than no control, and never alongside the Today button, since two things
  // offering the same press is a guess about which one did it.
  const label =
    data.show_label === false || (today && !away)
      ? nothing
      : away && !today
        ? html`<button class="date-name" title="Back to today" @click=${home}>${name}</button>`
        : html`<span class="date-name">${name}</span>`;

  return context.layout === 'inline'
    ? html`${label}${arrows}`
    : html`<div class="date-nav">${label}${arrows}</div>`;
}

export function registerBuiltIns(target: PluginRegistry): void {
  for (const type of ['calendar', 'template']) {
    target.register({ type, render: renderItem });
  }

  // A bin is worth more than a line of text: the icon carries the stream, so
  // it leads and is sized up, and a day with no collection is dimmed rather
  // than hidden so the row still answers the question.
  target.register({
    type: 'waste',
    render: (item, context) => html`
      <div class="item bin ${item.state === 'off' ? 'muted' : ''}">
        ${icon(item)}
        <span class="label">${item.label}</span>
        ${when(item, context)}
      </div>
    `,
  });

  target.register({ type: 'date', render: renderDate });

  // Yes or no, so the state does the talking and the label follows it.
  target.register({
    type: 'workday',
    render: (item) => html`
      <div class="item workday ${item.state === 'on' ? 'yes' : 'no'}">
        ${icon(item)}
        <span class="label">${item.label}</span>
      </div>
    `,
  });
}
