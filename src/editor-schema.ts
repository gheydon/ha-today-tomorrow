/**
 * The options the card and every section share, as Home Assistant form fields.
 *
 * A provider describes its own options and ships them down the websocket; the
 * ones here belong to the card rather than to any provider, so they live with
 * the editor that draws them.
 */

import type { FormField, ProviderDescription } from "./types";

/** Options on the card itself. */
export const CARD_FIELDS: FormField[] = [
  { name: "title", selector: { text: {} } },
  { name: "days", selector: { number: { min: 1, max: 7, mode: "box" } } },
  // Where the card starts, not where it is: a `date` section moves it from
  // here, and that movement is never written back to the configuration.
  {
    name: "offset",
    selector: { number: { min: -365, max: 365, mode: "box" } },
  },
];

/** Presentation, which the card sets for everything and a section can override. */
export const APPEARANCE_FIELDS: FormField[] = [
  { name: "show_empty", selector: { boolean: {} } },
  { name: "show_day_labels", selector: { boolean: {} } },
  { name: "show_title", selector: { boolean: {} } },
  { name: "show_icons", selector: { boolean: {} } },
  {
    name: "layout",
    selector: { select: { mode: "dropdown", options: ["rows", "inline"] } },
  },
];

/** The same, plus the parts that only make sense on one section. */
export const SECTION_APPEARANCE_FIELDS: FormField[] = [
  { name: "title", selector: { text: {} } },
  { name: "icon", selector: { icon: {} } },
  ...APPEARANCE_FIELDS,
  {
    name: "variant",
    selector: { select: { mode: "dropdown", options: ["plain", "banner"] } },
  },
  { name: "color", selector: { text: {} } },
  { name: "hide_when_empty", selector: { boolean: {} } },
  { name: "days", selector: { number: { min: 1, max: 7, mode: "box" } } },
];

/** Templates, kept apart because they are long and most cards use none. */
export const TEMPLATE_FIELDS: FormField[] = [
  { name: "item_template", selector: { template: {} } },
  { name: "item_detail_template", selector: { template: {} } },
  { name: "item_icon_template", selector: { template: {} } },
  { name: "section_template", selector: { template: {} } },
];

/** Labels for everything above; a provider's own options fall back to the key. */
const LABELS: Record<string, string> = {
  title: "Title",
  icon: "Icon",
  days: "Days to show",
  offset: "Start this many days from today",
  min: "Furthest back it will go",
  max: "Furthest forward it will go",
  step: "Days moved per press",
  show_label: "Show which day it is on",
  show_today: "Add a Today button",
  today_label: "What that button says",
  show_empty: "Show days with nothing on",
  show_day_labels: "Show the day column",
  show_title: "Show the heading",
  show_icons: "Show icons",
  layout: "Layout",
  variant: "Style",
  color: "Banner colour",
  hide_when_empty: "Hide when nothing is on",
  entity: "Calendar",
  limit: "Most events per day",
  all_day: "Include all-day events",
  timed: "Include events with times",
  tomorrow_before: "Also show the next day's events starting before",
  empty_label: "Text when nothing is collected",
  working_label: "Text when it is on",
  off_label: "Text when it is not",
  working_icon: "Icon when it is on",
  off_icon: "Icon when it is not",
  show_off: "Say so on the days it is not",
  template: "Template",
  detail: "Secondary text",
  icon_template: "Icon template",
  hide_empty: "Hide when it renders blank",
  item_template: "Reword each item",
  item_detail_template: "Reword the secondary text",
  item_icon_template: "Replace each icon",
  section_template: "Write the whole section",
};

/** Turn a key into something readable: a label if there is one, else the key. */
export function labelFor(name: string): string {
  return (
    LABELS[name] ??
    name.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase())
  );
}

/** `ha-form` asks for labels through a callback rather than on the schema. */
export const computeLabel = (field: { name: string }): string =>
  labelFor(field.name);

/**
 * The fields for one section: what its provider offers, then the card's own.
 *
 * A provider that describes nothing still gets the appearance fields, so the
 * editor is useful for it even before anyone writes its descriptions.
 */
export function fieldsFor(
  provider: ProviderDescription | undefined,
): FormField[] {
  return provider?.options ?? [];
}
