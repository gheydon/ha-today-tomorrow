/**
 * The contract between the backend, the card and anyone else's renderer.
 *
 * These mirror `models.py` field for field. The websocket is the only place
 * they meet, so a change on one side without the other is a silent breakage
 * rather than a compile error — keep them together.
 */

import type { TemplateResult } from 'lit';

export interface Item {
  label: string;
  detail: string | null;
  icon: string | null;
  /** ISO 8601, or null for something with no time of its own. */
  start: string | null;
  end: string | null;
  all_day: boolean;
  /** A yes/no answer, for the providers that have one. */
  state: string | null;
  /** True on a row standing in for having found nothing, like "No collection". */
  placeholder: boolean;
  /** Which renderer draws this, where it is not the section's own. */
  renderer: string | null;
  /** Whatever the provider wanted to pass its own renderer. */
  data: Record<string, unknown>;
}

export interface Day {
  /** Where this day sits in the card's window; 0 is today. */
  offset: number;
  /** ISO date, in Home Assistant's timezone, not the browser's. */
  date: string;
  items: Item[];
}

export interface Section {
  key: string;
  type: string;
  title: string;
  icon: string | null;
  days: Day[];
  /** Set when this one provider failed; the rest of the card is still good. */
  error: string | null;
  /** Per-plugin overrides of the card's own presentation; null defers to it. */
  show_empty: boolean | null;
  show_day_labels: boolean | null;
  show_title: boolean | null;
  show_icons: boolean | null;
  /** Set when a `section_template` rendered: draw this instead of the days. */
  text: string | null;
  layout: 'rows' | 'inline' | null;
  variant: 'plain' | 'banner' | null;
  color: string | null;
}

export interface Payload {
  dates: string[];
  /**
   * Where the window starts, in days from today.
   *
   * A day's `offset` is its place in the window, which is only the same thing
   * when the card is sitting on today. Adding this to it gives the distance
   * from today, which is what decides whether a day is called Yesterday.
   */
  anchor: number;
  sections: Section[];
}

/** One field in a Home Assistant form, as `ha-form` wants it. */
export interface FormField {
  name: string;
  required?: boolean;
  selector: Record<string, unknown>;
}

/** What `today_tomorrow/providers` says about one provider. */
export interface ProviderDescription {
  type: string;
  title: string;
  icon: string | null;
  /** The provider's own options, for the editor to build a form from. */
  options: FormField[];
}

export interface PluginConfig {
  type: string;
  key?: string;
  title?: string;
  icon?: string;
  /** Drop this section entirely when it found nothing. */
  hide_when_empty?: boolean;
  /** Overrides the card's `show_empty` for this section alone. */
  show_empty?: boolean;
  /** Overrides the card's `show_day_labels` for this section alone. */
  show_day_labels?: boolean;
  /** Overrides the card's `show_title` for this section alone. */
  show_title?: boolean;
  /** Overrides the card's `show_icons` for this section alone. */
  show_icons?: boolean;
  /** `rows` gives each day its own row; `inline` runs them together and wraps. */
  layout?: 'rows' | 'inline';
  /** `banner` draws the section as one centred coloured strip. */
  variant?: 'plain' | 'banner';
  /** The banner's background; any CSS colour, so a theme variable works. */
  color?: string;
  /** Drops the icon on items whose label contains any of these. */
  hide_icons_for?: string[];
  /** One template for the whole section, replacing the rows. */
  section_template?: string;
  /** Templates applied to whatever this provider returned. */
  item_template?: string;
  item_detail_template?: string;
  item_icon_template?: string;
  /** Whatever the provider's own schema accepts. */
  [option: string]: unknown;
}

export interface CardConfig {
  type: string;
  title?: string;
  days?: number;
  /** Show a row for a day a provider found nothing on. */
  show_empty?: boolean;
  /** Show the left column of day names. */
  show_day_labels?: boolean;
  /** Show each section's own heading. */
  show_title?: boolean;
  /** Show the icon on each item. */
  show_icons?: boolean;
  /** Default layout for every section. */
  layout?: 'rows' | 'inline';
  /**
   * Where the card starts, in days from today: 0 is today, -1 is yesterday.
   *
   * A starting point rather than a fixed date, so a card left on a wall is
   * still showing the same thing relative to today next week. A `date`
   * section moves it from here; this is only where it begins.
   */
  offset?: number;
  plugins: PluginConfig[];
}

/**
 * What a renderer is given.
 *
 * `formatTime` and `formatDate` are handed over rather than left to the
 * renderer so every plugin on a card agrees about clocks and locales, which
 * the backend deliberately does not decide.
 */
export interface RenderContext {
  section: Section;
  day: Day;
  /** Where this day sits in the window; 0 is the first day shown. */
  offset: number;
  /** Where the window starts, in days from today. */
  anchor: number;
  /**
   * The layout actually in force, with the card's default and a banner's
   * own preference already applied.
   *
   * `section.layout` is only what the section asked for, which is usually
   * nothing. A renderer that draws differently in a line than in a column
   * needs the answer rather than the request.
   */
  layout: 'rows' | 'inline';
  formatTime: (iso: string) => string;
  formatDate: (iso: string) => string;
  /** The card's own name for a day: Yesterday, Today, Tomorrow, or a weekday. */
  dayLabel: (day: Day) => string;
  /**
   * Move the card this many days, or back to today with `shift(-anchor)`.
   *
   * The card clamps what it is given and resubscribes, so a renderer can
   * offer a step without knowing how far the card is willing to go.
   */
  shift: (by: number) => void;
  /**
   * Open the detail dialog on an item.
   *
   * Handed over rather than left to the renderer so a plugin's own rows can
   * open the dialog the built-in ones do, instead of each growing a popup of
   * its own that looks almost but not quite like the card's.
   */
  openDetail: (item: Item) => void;
}

export interface ItemRenderer {
  /** The provider `type` this draws for. */
  type: string;
  render: (item: Item, context: RenderContext) => TemplateResult;
}

export interface PluginRegistry {
  register: (renderer: ItemRenderer) => void;
  get: (type: string) => ItemRenderer | undefined;
  all: () => ItemRenderer[];
}

declare global {
  interface Window {
    todayTomorrowPlugins?: PluginRegistry;
    customCards?: Array<Record<string, unknown>>;
  }
}
