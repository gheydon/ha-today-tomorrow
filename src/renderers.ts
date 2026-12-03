/**
 * How the built-in provider types draw.
 *
 * Registered through the same public registry anyone else uses, so the
 * built-ins are not privileged: a plugin can replace any of them, and the
 * contract they rely on is the one third parties get.
 */

import { html, nothing } from 'lit';
import type { Item, PluginRegistry, RenderContext } from './types';

/** Times for a timed item, nothing for an all-day one. */
function when(item: Item, context: RenderContext) {
  if (item.all_day || !item.start) {
    return nothing;
  }
  const start = context.formatTime(item.start);
  // An item ending at the same minute it starts reads oddly as a range.
  const end = item.end ? context.formatTime(item.end) : null;
  return html`<span class="when">${end && end !== start ? `${start} – ${end}` : start}</span>`;
}

function icon(item: Item) {
  return item.icon ? html`<ha-icon class="icon" .icon=${item.icon}></ha-icon>` : nothing;
}

/** The fallback, and what most providers want. */
export function renderItem(item: Item, context: RenderContext) {
  return html`
    <div class="item ${item.state === 'off' || item.placeholder ? 'muted' : ''}">
      ${icon(item)}
      <span class="label">${item.label}</span>
      ${when(item, context)}
      ${item.detail ? html`<span class="detail">${item.detail}</span>` : nothing}
    </div>
  `;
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
