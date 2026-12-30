/**
 * The card.
 *
 * It holds no logic about what anything means. The backend resolves the card's
 * configuration into sections of days of items and pushes them whenever they
 * change; this draws them, grouped by plugin, with one row per day.
 */

import { LitElement, css, html, nothing, type PropertyValues, type TemplateResult } from 'lit';
import { onRegister, registry } from './registry';
import './today-tomorrow-editor';
import { registerBuiltIns, renderItem } from './renderers';
import type { CardConfig, Day, Item, Payload, RenderContext, Section } from './types';

const CARD_TYPE = 'today-tomorrow-card';

/**
 * How far from today the card will go, matching `MAX_ANCHOR` in `const.py`.
 *
 * The backend refuses anything further, so holding the same number here is
 * what makes a stuck arrow stop rather than resubscribe into an error.
 */
const MAX_ANCHOR = 365;

registerBuiltIns(registry());

interface HomeAssistant {
  locale: { language: string; time_format?: string; date_format?: string };
  config: { time_zone: string };
  // For the calendar an event came from: its name, the icon its state asks
  // for, and when it last changed, which is the block Home Assistant's own
  // event dialog closes with.
  states: Record<
    string,
    | { state?: string; last_changed?: string; attributes: Record<string, unknown> }
    | undefined
  >;
  connection: {
    subscribeMessage: <T>(
      callback: (message: T) => void,
      subscription: Record<string, unknown>,
    ) => Promise<() => Promise<void>>;
  };
}

class TodayTomorrowCard extends LitElement {
  static override properties = {
    hass: { attribute: false },
    _payload: { state: true },
    _error: { state: true },
    _anchor: { state: true },
    _detail: { state: true },
  };

  hass?: HomeAssistant;

  private _config?: CardConfig;
  /**
   * Where the card is pointing, in days from today.
   *
   * Runtime state rather than configuration: stepping to tomorrow is looking
   * at something, not changing the card, so it lasts as long as the card is
   * on screen and starts again from `offset` on the next load. Writing it
   * back to the configuration would edit the dashboard for everyone in the
   * house because one person pressed an arrow.
   */
  private _anchor = 0;
  private _payload?: Payload;
  private _error?: string;
  /** The event whose dialog is open, if one is. */
  private _detail?: Item;
  private _unsubscribe?: () => Promise<void>;
  private _subscribedTo?: string;
  private _unwatchRegistry?: () => void;

  /** The dashboard asks for this when someone opens the card's editor. */
  static getConfigElement(): HTMLElement {
    return document.createElement('today-tomorrow-card-editor');
  }

  /**
   * What the card looks like the moment it is picked out of the card list.
   *
   * A calendar if the instance has one, because an empty card in the picker
   * preview looks broken and tells nobody what this is for.
   */
  static getStubConfig(hass: { states?: Record<string, unknown> }): CardConfig {
    const calendar = Object.keys(hass?.states ?? {}).find((id) => id.startsWith('calendar.'));
    return {
      type: `custom:${CARD_TYPE}`,
      plugins: calendar ? [{ type: 'calendar', entity: calendar }] : [],
    };
  }

  setConfig(config: CardConfig): void {
    if (!config || !Array.isArray(config.plugins)) {
      throw new Error('today-tomorrow-card needs a "plugins" list');
    }
    for (const [index, plugin] of config.plugins.entries()) {
      if (!plugin || typeof plugin.type !== 'string' || !plugin.type) {
        throw new Error(`Plugin ${index + 1} needs a "type"`);
      }
    }
    this._config = config;
    // Back to where the configuration says the card starts. The card has
    // genuinely changed, and carrying a step taken against the old one over
    // to the new one would be remembering the wrong thing.
    this._anchor = this._clamp(config.offset ?? 0);
    // The subscription is keyed on the configuration, so editing the card in
    // place resubscribes instead of showing yesterday's answer.
    this._subscribe();
  }

  /** Watches the date control, so the room kept for it follows its width. */
  private _sizes?: ResizeObserver;

  override connectedCallback(): void {
    super.connectedCallback();
    this._unwatchRegistry = onRegister(() => this.requestUpdate());
    this._subscribe();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unwatchRegistry?.();
    this._unwatchRegistry = undefined;
    this._sizes?.disconnect();
    void this._teardown();
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (changed.has('hass')) {
      this._subscribe();
    }
  }

  getCardSize(): number {
    const sections = this._payload?.sections.length ?? this._config?.plugins.length ?? 1;
    const days = this._payload?.dates.length ?? this._config?.days ?? 2;
    return 1 + sections * days * 0.5;
  }

  private async _teardown(): Promise<void> {
    const unsubscribe = this._unsubscribe;
    this._unsubscribe = undefined;
    this._subscribedTo = undefined;
    if (unsubscribe) {
      try {
        await unsubscribe();
      } catch {
        // The connection going away takes the subscription with it.
      }
    }
  }

  private _subscribe(): void {
    if (!this.hass || !this._config || !this.isConnected) {
      return;
    }
    const request = {
      type: 'today_tomorrow/subscribe',
      plugins: this._config.plugins,
      days: this._config.days ?? 2,
      offset: this._anchor,
    };
    const fingerprint = JSON.stringify(request);
    if (fingerprint === this._subscribedTo) {
      return;
    }
    this._subscribedTo = fingerprint;

    void (async () => {
      const previous = this._unsubscribe;
      this._unsubscribe = undefined;
      try {
        await previous?.();
      } catch {
        // Nothing to do; it is going away either way.
      }
      try {
        this._unsubscribe = await this.hass!.connection.subscribeMessage<Payload>(
          (payload) => {
            this._payload = payload;
            this._error = undefined;
            this.requestUpdate();
          },
          request,
        );
      } catch (err) {
        this._subscribedTo = undefined;
        this._error =
          err instanceof Error
            ? err.message
            : 'Could not reach the Today / Tomorrow integration. Is it set up?';
        this.requestUpdate();
      }
    })();
  }

  /** Keep an anchor inside what the backend will accept. */
  private _clamp(offset: number): number {
    return Math.max(-MAX_ANCHOR, Math.min(MAX_ANCHOR, Math.trunc(offset) || 0));
  }

  /**
   * Move the card this many days, and resubscribe at the new anchor.
   *
   * Clamped here as well as on the way in, so a renderer offering a step is
   * never the thing that decides how far the card will go.
   */
  private _shift(by: number): void {
    const next = this._clamp(this._anchor + by);
    if (next === this._anchor) {
      return;
    }
    this._anchor = next;
    this._subscribe();
  }

  /**
   * How far a day is from today, which is not where it sits in the window.
   *
   * Taken from the payload rather than from `_anchor`: between pressing an
   * arrow and the answer arriving they disagree, and the days on screen
   * belong to the payload, so naming them from anything else would relabel
   * yesterday as today for as long as the round trip takes.
   */
  private _distance(day: Day): number {
    return day.offset + (this._payload?.anchor ?? this._anchor);
  }

  /** Day headings: named where a name reads better than a weekday does. */
  /**
   * The card's own name for a day.
   *
   * A word where there is one, then the weekday — which only says which day
   * it is while there is one of each. A week out they start repeating, and
   * "Tuesday" is either of two. So from a week away it becomes the date,
   * written as the day and a short month, the month being exactly what the
   * weekday failed to say. The year joins it only once the day has fallen
   * into a different one from today, which is the only time it is news.
   */
  private _dayLabel(iso: string, distance: number): string {
    if (distance === -1) return 'Yesterday';
    if (distance === 0) return 'Today';
    if (distance === 1) return 'Tomorrow';

    const language = this.hass?.locale.language;
    const timeZone = this.hass?.config.time_zone;
    const day = new Date(`${iso}T12:00:00`);

    // Seven, not eight: a week out is the same weekday as today, which is
    // the first one the name cannot tell apart.
    if (Math.abs(distance) < 7) {
      return new Intl.DateTimeFormat(language, { weekday: 'long', timeZone }).format(day);
    }

    // Today worked back from the day on show rather than read off the
    // browser's clock, which can be in another timezone and on another date.
    const today = new Date(day);
    today.setDate(today.getDate() - distance);

    return this._shortDate(day, today.getFullYear() !== day.getFullYear());
  }

  /**
   * A day and a short month, in the order the person asked for.
   *
   * Home Assistant lets someone choose the order of a date separately from
   * their language — the same corner of the profile the card already obeys
   * for the clock. The parts are formatted in the language and then put in
   * that order, rather than borrowing a locale that happens to arrange them
   * the right way and taking its month names along with it.
   */
  private _shortDate(day: Date, withYear: boolean, month: 'short' | 'long' = 'short'): string {
    const format = new Intl.DateTimeFormat(this.hass?.locale.language, {
      day: 'numeric',
      month,
      year: withYear ? 'numeric' : undefined,
      timeZone: this.hass?.config.time_zone,
    });

    const order = this.hass?.locale.date_format;
    if (order !== 'DMY' && order !== 'MDY' && order !== 'YMD') {
      // "language" and "system" both mean "however this language writes it",
      // which is the one arrangement Intl already knows.
      return format.format(day);
    }

    const part: Record<string, string> = {};
    for (const piece of format.formatToParts(day)) {
      if (piece.type !== 'literal') part[piece.type] = piece.value;
    }
    const year = withYear ? part.year : undefined;
    if (order === 'YMD') {
      return [year, part.month, part.day].filter(Boolean).join(' ');
    }
    if (order === 'MDY') {
      return `${part.month} ${part.day}${year ? `, ${year}` : ''}`;
    }
    return [part.day, part.month, year].filter(Boolean).join(' ');
  }

  /**
   * A time of day, on the person's clock.
   *
   * The backend sends Home Assistant's own dates and times. Formatting them
   * in the instance's timezone keeps a phone in another country reading the
   * same card as the tablet on the wall.
   */
  private _time(iso: string): string {
    return new Intl.DateTimeFormat(this.hass?.locale.language, {
      hour: 'numeric',
      minute: '2-digit',
      hour12:
        this.hass?.locale.time_format === 'language'
          ? undefined
          : this.hass?.locale.time_format === '12',
      timeZone: this.hass?.config.time_zone,
    }).format(new Date(iso));
  }

  /** A date with its month written out, for where there is room for it. */
  private _longDate(iso: string): string {
    return this._shortDate(new Date(`${iso}T12:00:00`), true, 'long');
  }

  /**
   * An event's span, dates and all.
   *
   * A row has space for a clock and nothing else, which is what let a stay
   * running to the seventeenth read as finishing this evening. Here there is
   * room to say which days it runs between, so it does.
   */
  private _whenInFull(item: Item): string {
    const data = item.data ?? {};
    const first = typeof data.first_day === 'string' ? data.first_day : null;
    const last = typeof data.last_day === 'string' ? data.last_day : null;
    if (!first || !last) {
      return '';
    }
    const from = this._longDate(first);
    const to = this._longDate(last);
    // Word for word the rule Home Assistant's own event dialog follows: a
    // date on its own for an all-day event, a date and a range of times when
    // it starts and finishes the same day, and both dates in full when it
    // does not. The two dialogs sit one click apart on the same screen, so a
    // difference in wording here reads as a difference in the event.
    if (item.all_day) {
      return first === last ? from : `${from} - ${to}`;
    }
    const started = item.start ? this._time(item.start) : '';
    const ended = item.end ? this._time(item.end) : '';
    if (first !== last) {
      return `${from} at ${started} - ${to} at ${ended}`;
    }
    // An event ending at the minute it starts reads oddly as a range.
    return ended && ended !== started ? `${from} ${started} - ${ended}` : `${from} ${started}`;
  }

  /**
   * How long ago, in words.
   *
   * Home Assistant puts the calendar's last change under its name, drawn by
   * `ha-relative-time`. That element is defined by the dialogs that import
   * it rather than being there for the asking, so the phrase is built here;
   * `Intl` says it in the same language the rest of the card is read in.
   */
  private _relative(iso: string): string | null {
    const at = Date.parse(iso);
    if (Number.isNaN(at)) {
      return null;
    }
    const seconds = (at - Date.now()) / 1000;
    const words = new Intl.RelativeTimeFormat(this.hass?.locale.language, { numeric: 'auto' });
    const steps: [Intl.RelativeTimeFormatUnit, number][] = [
      ['year', 31536000],
      ['month', 2592000],
      ['week', 604800],
      ['day', 86400],
      ['hour', 3600],
      ['minute', 60],
    ];
    for (const [unit, size] of steps) {
      if (Math.abs(seconds) >= size) {
        // Truncated rather than rounded: four and a half hours ago is four
        // hours ago, not five, which is how Home Assistant counts it too.
        return words.format(Math.trunc(seconds / size), unit);
      }
    }
    return words.format(Math.trunc(seconds), 'second');
  }

  private _context(section: Section, day: Day, layout: 'rows' | 'inline'): RenderContext {
    return {
      section,
      // The day itself, not `section.days[offset]`: a section can be showing
      // a subset of the window, so its days are not indexed by their offsets
      // and looking one up that way finds the wrong day or none at all.
      day,
      offset: day.offset,
      anchor: this._payload?.anchor ?? this._anchor,
      // The resolved one, not `section.layout`: a banner asks for nothing and
      // gets `inline`, and a renderer told only what was asked would draw a
      // column inside a line.
      layout,
      dayLabel: (which) => this._dayLabel(which.date, this._distance(which)),
      shift: (by) => this._shift(by),
      openDetail: (item) => {
        this._detail = item;
      },
      formatTime: (iso) => this._time(iso),
      // The same arrangement the day names use, so a plugin writing a date
      // and the column beside it do not disagree about which comes first.
      formatDate: (iso) => this._shortDate(new Date(`${iso}T12:00:00`), false),
    };
  }

  private _renderSection(section: Section): TemplateResult | typeof nothing {
    const plugins = registry();
    const renderer = plugins.get(section.type);
    // A plugin's own setting wins over the card's, and the card's over the
    // default. `??` and not `||` throughout: `false` is an answer.
    const banner = section.variant === 'banner';
    const showEmpty = section.show_empty ?? this._config?.show_empty ?? true;
    // A banner is one strip of text. A heading above it and a column of day
    // names beside it would make it a section again, so those defaults flip —
    // and can still be turned back on explicitly.
    const showDays =
      section.show_day_labels ?? (banner ? false : this._config?.show_day_labels) ?? true;
    const showTitle = section.show_title ?? (banner ? false : this._config?.show_title) ?? true;
    const showIcons = section.show_icons ?? this._config?.show_icons ?? true;
    const layout = section.layout ?? (banner ? 'inline' : this._config?.layout) ?? 'rows';

    // A placeholder is not content. "No collection" standing in for an empty
    // day should not keep a row that `show_empty: false` asked to be rid of,
    // which is the same rule `hide_when_empty` applies to a whole section.
    // The offset is carried along because the day label and the time
    // formatting both need to know where in the window a day sits, and
    // filtering would otherwise renumber them.
    // The offset comes from the day itself, not its position: a section can
    // be showing a subset of the window, and counting what it was sent would
    // label tomorrow as today.
    const days = section.days.filter(
      (day) => showEmpty || day.items.some((item) => !item.placeholder),
    );

    // Nothing survived, so there is nothing to draw. A section with no rows
    // is not a shorter section: a banner would still paint its coloured strip
    // and a plain one would leave a heading above a gap, and an empty bar in
    // the card's own colours reads as a fault rather than as "nothing on".
    // `hide_when_empty` asks the server the same question, but it cannot know
    // this one — `show_empty` is applied here, after the section was sent.
    const blank =
      section.text !== null ? section.text.trim() === '' : days.length === 0;
    if (!section.error && blank) {
      return nothing;
    }

    const items = (day: Day) => {
      const context = this._context(section, day, layout);
      // The icon is stripped from the item rather than left to each renderer
      // to suppress. Every renderer already draws `item.icon` or nothing, so
      // doing it here means a third-party one obeys `show_icons` without
      // having to know the option exists.
      const drawn = showIcons ? day.items : day.items.map((item) => ({ ...item, icon: null }));
      return drawn.length
        ? drawn.map((item) => {
            // An item may name its own renderer, which is how the things a
            // group gathered still draw as themselves instead of as whatever
            // draws a group.
            const own = item.renderer ? plugins.get(item.renderer) : undefined;
            return ((own ?? renderer)?.render ?? renderItem)(item, context);
          })
        : html`<div class="item empty">—</div>`;
    };

    const label = (day: Day) =>
      showDays ? html`<div class="day">${this._dayLabel(day.date, this._distance(day))}</div>` : nothing;

    let body;
    if (section.error) {
      body = html`<div class="section-error">
        <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
        <span>${section.error}</span>
      </div>`;
    } else if (section.text !== null) {
      // A section_template replaced the rows outright. Rendered as Markdown
      // where Home Assistant's own element is available, which is what makes
      // a template written like a notification read like one; otherwise as
      // text that keeps its line breaks, which is the part that matters.
      body = customElements.get('ha-markdown')
        ? html`<ha-markdown class="text" .content=${section.text}></ha-markdown>`
        : html`<div class="text plain">${section.text}</div>`;
    } else if (layout === 'inline') {
      // Everything on one line that wraps where it runs out of room, rather
      // than a row per day. For a section whose answer is a few words, a grid
      // is more structure than the content deserves.
      body = html`<div class="inline">
        ${days.map((day) => [label(day), items(day)])}
      </div>`;
    } else {
      body = days.map(
        (day) => html`
          <div class="row ${showDays ? '' : 'no-days'}">
            ${label(day)}
            <div class="items">${items(day)}</div>
          </div>
        `,
      );
    }

    return html`
      <div
        class="section ${banner ? 'banner' : ''}"
        style=${banner && section.color ? `--tt-banner: ${section.color}` : nothing}
      >
        ${showTitle
          ? html`<div class="section-title">
              ${section.icon ? html`<ha-icon .icon=${section.icon}></ha-icon>` : nothing}
              <span>${section.title}</span>
            </div>`
          : nothing}
        ${body}
      </div>
    `;
  }

  /**
   * Give back the room the arrows take out of the flow.
   *
   * On a line the arrows are positioned rather than laid out, which is what
   * keeps the sentence beside them centred on the card instead of on what is
   * left of it. The space they occupy has to be reserved all the same, and on
   * both sides — reserving only their own would centre the sentence on the
   * remainder — or a long line runs underneath them instead of wrapping above.
   *
   * Measured rather than written into the stylesheet because only the browser
   * knows how wide a word is, and the Today button's word is configurable.
   */
  private _reserve = (): void => {
    for (const line of this.renderRoot.querySelectorAll<HTMLElement>('.inline')) {
      const arrows = line.querySelector<HTMLElement>(':scope > .date-arrows');
      line.style.paddingInline = arrows ? `${arrows.offsetWidth + 12}px` : '';
    }
  };

  /**
   * Watch the arrows rather than measuring them once.
   *
   * A card is built before it is placed, so at the end of its first draw it
   * has no size yet and measuring then reserves nothing. Watching catches the
   * moment it gains one, and afterwards catches a relabelled button, a theme
   * with a different font, and the icons finishing loading.
   */
  protected override updated(): void {
    this._sizes?.disconnect();
    const arrows = this.renderRoot.querySelectorAll<HTMLElement>('.inline > .date-arrows');
    if (arrows.length) {
      this._sizes ??= new ResizeObserver(this._reserve);
      for (const element of arrows) {
        this._sizes.observe(element);
      }
    }
    this._reserve();
  }

  protected override render(): TemplateResult {
    if (!this._config) {
      return html`<ha-card></ha-card>`;
    }
    if (this._error) {
      return html`<ha-card .header=${this._config.title}>
        <div class="card-error">
          <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
          <span>${this._error}</span>
        </div>
      </ha-card>`;
    }
    if (!this._payload) {
      return html`<ha-card .header=${this._config.title}>
        <div class="loading">Loading…</div>
      </ha-card>`;
    }
    // Every section can ask to be hidden when it found nothing, so a card
    // configured entirely out of hide_when_empty plugins can legitimately
    // have nothing in it. Saying so is better than drawing an empty box.
    if (this._payload.sections.length === 0) {
      return html`<ha-card .header=${this._config.title}>
        <div class="nothing">Nothing on</div>
      </ha-card>`;
    }
    return html`
      <ha-card .header=${this._config.title}>
        <div class="content">
          ${this._payload.sections.map((section) => this._renderSection(section))}
        </div>
      </ha-card>
      ${this._detail ? this._renderDetail(this._detail) : nothing}
    `;
  }

  /**
   * The event dialog, modelled on the one Home Assistant's own calendar opens.
   *
   * Drawn here rather than borrowed. `dialog-calendar-event-detail` is loaded
   * on demand by the calendar panel and is simply not defined on an ordinary
   * dashboard, and the import that would define it names an internal chunk a
   * custom card cannot ask for. `ha-dialog` is always there, so the card
   * brings its own — which also lets it say the things the built-in one has
   * no notion of, like which day of a span this is.
   */
  private _renderDetail(item: Item): TemplateResult {
    const data = item.data ?? {};
    const close = () => {
      this._detail = undefined;
    };
    const entity = typeof data.entity === 'string' ? data.entity : null;
    const calendar = entity ? this.hass?.states[entity] : undefined;
    const source = entity
      ? typeof calendar?.attributes.friendly_name === 'string'
        ? calendar.attributes.friendly_name
        : entity
      : null;
    // The icon the calendar would be drawn with anywhere else in Home
    // Assistant: its own if it has been given one, and otherwise the one its
    // state asks for, which is a ticked calendar while an event is running.
    const chosen = calendar?.attributes.icon;
    const running = calendar?.state === 'on';
    const sourceIcon =
      typeof chosen === 'string' ? chosen : running ? 'mdi:calendar-check' : 'mdi:calendar-blank';
    const changed =
      typeof calendar?.last_changed === 'string' ? this._relative(calendar.last_changed) : null;
    const location = typeof data.location === 'string' ? data.location : null;
    const description = typeof data.description === 'string' ? data.description : null;
    const zone = typeof data.other_timezone === 'string' ? data.other_timezone : null;
    const count = typeof data.day_count === 'number' ? data.day_count : 1;
    const number = typeof data.day_number === 'number' ? data.day_number : 1;

    // The header is drawn below rather than handed to the dialog. Which
    // property carries the title has moved between Home Assistant versions
    // and a card in the wild meets several of them, so the dialog's own
    // header is suppressed and there is never a second close button beside
    // the card's. `hideActions` is for the older generation, which has no
    // `withoutHeader`; each ignores the one it does not know.
    return html`
      <ha-dialog open hideActions .withoutHeader=${true} @closed=${close} @cancel=${close}>
        <div class="event">
          <div class="event-head">
            <button class="event-close" title="Close" @click=${close}>
              <ha-icon icon="mdi:close"></ha-icon>
            </button>
            <h2>${item.label}</h2>
          </div>
          <div class="event-field">
            <ha-icon icon="mdi:calendar-clock"></ha-icon>
            <div class="event-value">
              <div>${this._whenInFull(item)}</div>
              ${count > 1 ? html`<div class="event-note">Day ${number} of ${count}</div>` : nothing}
              ${zone
                ? html`<div class="event-note">
                    Booked at UTC${zone}, shown in local time
                  </div>`
                : nothing}
              ${location ? html`<div>${location}</div>` : nothing}
              ${description
                ? html`<div class="event-description">
                    <ha-markdown .content=${description} breaks></ha-markdown>
                  </div>`
                : nothing}
            </div>
          </div>
          ${source
            ? html`<div class="event-field event-source">
                <ha-icon class=${running ? 'running' : nothing} icon=${sourceIcon}></ha-icon>
                <div class="event-value">
                  <div>${source}</div>
                  ${changed ? html`<div class="event-note">${changed}</div>` : nothing}
                </div>
              </div>`
            : nothing}
        </div>
      </ha-dialog>
    `;
  }

  static override styles = css`
    .nothing {
      padding: 16px;
      color: var(--secondary-text-color);
    }

    .content {
      display: flex;
      flex-direction: column;
      gap: 16px;
      padding: 12px 16px 16px;
    }
    .section-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 500;
      color: var(--primary-text-color);
      padding-bottom: 4px;
      border-bottom: 1px solid var(--divider-color);
      margin-bottom: 6px;
    }
    .section-title ha-icon {
      --mdc-icon-size: 20px;
      color: var(--state-icon-color, var(--paper-item-icon-color));
    }
    .row {
      display: grid;
      /* The day column is fixed so every section's items line up down the
         card, which is the whole point of grouping by plugin. */
      grid-template-columns: 5.5rem 1fr;
      gap: 8px;
      align-items: baseline;
      padding: 2px 0;
    }
    /* With the day column hidden the items take the full width rather than
       sitting in an indent where the labels used to be. */
    .row.no-days {
      grid-template-columns: 1fr;
    }
    /* layout: inline — one flow that wraps, with no column to line up to.
       The day label becomes a prefix in the flow rather than a column. */
    .inline {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      column-gap: 14px;
      row-gap: 2px;
    }
    .inline .day {
      flex: 0 0 auto;
    }
    /* variant: banner — one strip that reads before anything else on the
       card. White on colour, so it is legible whatever the theme is doing,
       and centred because it is a statement rather than a list. */
    .section.banner {
      background: var(--tt-banner, var(--primary-color));
      color: #fff;
      border-radius: 8px;
      padding: 8px 12px;
    }
    .section.banner .inline,
    .section.banner .text {
      justify-content: center;
      text-align: center;
    }
    /* A section_template's output. pre-wrap so the line breaks someone wrote
       survive, which they would not in ordinary HTML. */
    .text.plain {
      white-space: pre-wrap;
    }
    .text p:first-child {
      margin-top: 0;
    }
    .text p:last-child {
      margin-bottom: 0;
    }
    .section.banner .day,
    .section.banner .item,
    .section.banner .item .when,
    .section.banner .item .detail,
    .section.banner .item.muted,
    .section.banner .item.empty {
      color: #fff;
    }
    .section.banner .item .icon,
    .section.banner .section-title ha-icon {
      color: #fff;
    }
    .section.banner .item .badge {
      color: #fff;
      background: rgba(255, 255, 255, 0.22);
    }
    .section.banner .section-title {
      border-bottom-color: rgba(255, 255, 255, 0.35);
      justify-content: center;
    }
    .day {
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    .items {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .item {
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
    }
    .item .label {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .item .icon {
      --mdc-icon-size: 18px;
      flex: 0 0 auto;
      color: var(--state-icon-color, var(--paper-item-icon-color));
    }
    .item .when,
    .item .detail {
      color: var(--secondary-text-color);
      font-size: 0.9em;
      white-space: nowrap;
    }
    /* An event opens a dialog; nothing else on the card does. Said with the
       pointer and a hover rather than anything drawn, so a day of events does
       not turn into a column of buttons. */
    .item.clickable {
      cursor: pointer;
      border-radius: 6px;
      margin: 0 -4px;
      padding: 0 4px;
    }
    .item.clickable:hover {
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-text-color) 7%, transparent);
    }
    .item.clickable:focus-visible {
      outline: 2px solid var(--primary-color);
      outline-offset: 0;
    }

    .event {
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-width: min(380px, 70vw);
    }
    .event-head {
      display: flex;
      align-items: flex-start;
      gap: 8px;
    }
    .event-head h2 {
      margin: 0;
      padding-top: 2px;
      font-size: 1.35em;
      font-weight: 400;
      line-height: 1.3;
      color: var(--primary-text-color);
    }
    .event-close {
      flex: 0 0 auto;
      background: none;
      border: 0;
      padding: 4px;
      cursor: pointer;
      color: var(--primary-text-color);
      border-radius: 50%;
      line-height: 0;
    }
    .event-close:hover {
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-text-color) 10%, transparent);
    }
    /* An icon in a column of its own with everything it introduces stacked
       beside it, rather than a row per fact. Where the event is and what it
       says about itself belong to the time, and Home Assistant's own dialog
       keeps them under the one clock for that reason. */
    .event-field {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      color: var(--primary-text-color);
    }
    /* Full size and held well clear of the words, the way the icons in Home
       Assistant's own dialogs are: smaller and closer makes this look like a
       list of settings rather than one thing being described. */
    .event-field ha-icon {
      --mdc-icon-size: 24px;
      flex: 0 0 auto;
      color: var(--secondary-text-color);
    }
    .event-source {
      margin-top: 12px;
    }
    .event-source ha-icon.running {
      color: var(--state-calendar-on-color, var(--state-active-color));
    }
    /* The one place on the card where a long line wraps rather than being
       cut: a dialog opened to read the description has the room for it. */
    .event-value {
      min-width: 0;
      overflow-wrap: anywhere;
    }
    .event-note {
      color: var(--secondary-text-color);
    }
    .event-description {
      margin-top: 12px;
      color: var(--secondary-text-color);
    }

    .item.muted,
    .item.empty {
      color: var(--disabled-text-color);
    }
    /* type: calendar — an all-day event.

       The row has nothing in its time slot, which on its own reads as a time
       that went missing rather than an event that never had one. The badge
       says which, and sits before the label so the row is read in the order
       the fact matters: what kind of thing this is, then what it is.

       Tinted from the accent rather than filled with it: a day can hold
       several of these, and a row of solid chips would outshout the events
       themselves. color-mix follows a flat fallback, so a browser without it
       still gets a legible chip. */
    .item .badge {
      flex: 0 0 auto;
      font-size: 0.75em;
      line-height: 1.6;
      padding: 0 6px;
      border-radius: 999px;
      white-space: nowrap;
      color: var(--primary-color);
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-color) 14%, transparent);
    }
    /* Carried in from the day after the card by tomorrow_before. Said in the
       quieter colour: it is borrowed rather than one of this day's own, and
       the accent is already spoken for by the all-day chip beside it. */
    .item .badge.next {
      color: var(--secondary-text-color);
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent);
    }
    /* An event its calendar stated in another timezone. The time drawn here is
       a converted one, which looks exactly like a local time and is the one
       thing on the row that cannot be taken at face value — so the time is
       what carries the mark, not the label. */
    .item.elsewhere .when {
      color: var(--warning-color);
      border-bottom: 1px dotted currentColor;
      cursor: help;
    }
    .item.muted .icon {
      color: var(--disabled-text-color);
    }
    .item.bin .icon {
      --mdc-icon-size: 22px;
    }
    .item.workday.no .icon {
      color: var(--disabled-text-color);
    }
    /* type: date — the control for moving the card off today.

       In a column it is a line of its own: three columns with equal outer
       ones, so the arrows sit hard right where they are always in the same
       place and the day name is still centred on the row rather than pushed
       off by their width. */
    .date-nav {
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 8px;
      width: 100%;
    }
    .date-nav .date-name {
      grid-column: 2;
      justify-self: center;
    }
    .date-nav .date-arrows {
      grid-column: 3;
      justify-self: end;
    }
    /* On a line — a banner, or anything else grouped — it has company. The
       day name becomes an ordinary item and centres along with the rest of
       the sentence, while the arrows leave the flow for the right edge, so
       adding the control does not shove what it sits beside off centre. The
       padding is the room kept clear for them: a long line wraps rather than
       running underneath. Both rules are inside the same :has(), so a browser
       without it leaves the arrows in the flow instead of adrift. */
    .inline:has(> .date-arrows) {
      position: relative;
    }
    .inline:has(> .date-arrows) > .date-arrows {
      white-space: nowrap;
      position: absolute;
      inset-inline-end: 0;
      top: 50%;
      transform: translateY(-50%);
    }
    .date-name {
      font-size: 0.9em;
      color: var(--secondary-text-color);
      white-space: nowrap;
    }
    .date-arrows {
      display: flex;
      align-items: center;
      gap: 2px;
    }
    .date-nav button,
    .date-arrows button {
      font: inherit;
      color: inherit;
      background: none;
      border: 0;
      margin: 0;
      padding: 0;
      display: inline-flex;
      align-items: center;
      cursor: pointer;
      border-radius: 50%;
    }
    /* Underlined rather than given a border: it only becomes a button once
       the card is off today, and a box appearing around the day name would be
       a bigger change than the thing it is announcing. */
    button.date-name {
      text-decoration: underline dotted;
      text-underline-offset: 3px;
    }
    .date-arrows .date-step {
      --mdc-icon-size: 20px;
      padding: 2px;
    }
    /* A word, so it says what it does without being discovered. Padded into a
       pill rather than left as bare text, which is what stops it reading as
       the label for the arrow beside it. */
    .date-arrows .date-today {
      font-size: 0.9em;
      color: var(--secondary-text-color);
      border-radius: 12px;
      padding: 1px 8px;
      white-space: nowrap;
    }
    .date-nav button:hover:not(:disabled),
    .date-arrows button:hover:not(:disabled) {
      color: var(--primary-text-color);
    }
    .date-arrows .date-today:hover:not(:disabled) {
      background: var(--divider-color);
    }
    .date-nav button:disabled,
    .date-arrows button:disabled {
      color: var(--disabled-text-color);
      cursor: default;
    }
    .section.banner .date-name,
    .section.banner .date-nav button,
    .section.banner .date-arrows button {
      color: #fff;
    }
    .section.banner .date-arrows .date-today:hover:not(:disabled) {
      background: rgba(255, 255, 255, 0.2);
    }
    .section.banner .date-nav button:disabled,
    .section.banner .date-arrows button:disabled {
      color: rgba(255, 255, 255, 0.5);
    }
    .section-error,
    .card-error {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      color: var(--error-color);
      font-size: 0.9em;
    }
    .card-error {
      padding: 16px;
    }
    .loading {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    @media (max-width: 420px) {
      .row {
        grid-template-columns: 1fr;
        gap: 0;
      }
      .day {
        font-size: 0.8em;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
    }
  `;
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, TodayTomorrowCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: 'Today / Tomorrow',
    description: 'What is on today and tomorrow, from calendars, bins, workdays and templates.',
    // There is a stub configuration now, so the picker can draw a real card
    // rather than an empty box.
    preview: true,
    documentationURL: 'https://github.com/gheydon/ha-today-tomorrow',
  });
}

export { TodayTomorrowCard };
