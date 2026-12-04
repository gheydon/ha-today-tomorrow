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
import type { CardConfig, Day, Payload, RenderContext, Section } from './types';

const CARD_TYPE = 'today-tomorrow-card';

registerBuiltIns(registry());

interface HomeAssistant {
  locale: { language: string; time_format?: string };
  config: { time_zone: string };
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
  };

  hass?: HomeAssistant;

  private _config?: CardConfig;
  private _payload?: Payload;
  private _error?: string;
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
    // The subscription is keyed on the configuration, so editing the card in
    // place resubscribes instead of showing yesterday's answer.
    this._subscribe();
  }

  override connectedCallback(): void {
    super.connectedCallback();
    this._unwatchRegistry = onRegister(() => this.requestUpdate());
    this._subscribe();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unwatchRegistry?.();
    this._unwatchRegistry = undefined;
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

  /** Day headings: named for the first two, then the weekday. */
  private _dayLabel(iso: string, offset: number): string {
    if (offset === 0) return 'Today';
    if (offset === 1) return 'Tomorrow';
    return new Intl.DateTimeFormat(this.hass?.locale.language, {
      weekday: 'long',
      timeZone: this.hass?.config.time_zone,
    }).format(new Date(`${iso}T12:00:00`));
  }

  private _context(section: Section, offset: number): RenderContext {
    const language = this.hass?.locale.language;
    const timeZone = this.hass?.config.time_zone;
    // The backend sends Home Assistant's own dates and times. Formatting them
    // in the instance's timezone keeps a phone in another country reading the
    // same card as the tablet on the wall.
    const hour12 = this.hass?.locale.time_format === '12';
    return {
      section,
      day: section.days[offset],
      offset,
      formatTime: (iso) =>
        new Intl.DateTimeFormat(language, {
          hour: 'numeric',
          minute: '2-digit',
          hour12: this.hass?.locale.time_format === 'language' ? undefined : hour12,
          timeZone,
        }).format(new Date(iso)),
      formatDate: (iso) =>
        new Intl.DateTimeFormat(language, {
          day: 'numeric',
          month: 'short',
          timeZone,
        }).format(new Date(`${iso}T12:00:00`)),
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

    const items = (day: Day, offset: number) => {
      const context = this._context(section, offset);
      // The icon is stripped from the item rather than left to each renderer
      // to suppress. Every renderer already draws `item.icon` or nothing, so
      // doing it here means a third-party one obeys `show_icons` without
      // having to know the option exists.
      const drawn = showIcons ? day.items : day.items.map((item) => ({ ...item, icon: null }));
      return drawn.length
        ? drawn.map((item) => (renderer?.render ?? renderItem)(item, context))
        : html`<div class="item empty">—</div>`;
    };

    const label = (day: Day, offset: number) =>
      showDays ? html`<div class="day">${this._dayLabel(day.date, offset)}</div>` : nothing;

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
        ${days.map((day) => [label(day, day.offset), items(day, day.offset)])}
      </div>`;
    } else {
      body = days.map(
        (day) => html`
          <div class="row ${showDays ? '' : 'no-days'}">
            ${label(day, day.offset)}
            <div class="items">${items(day, day.offset)}</div>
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
    .item.muted,
    .item.empty {
      color: var(--disabled-text-color);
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
