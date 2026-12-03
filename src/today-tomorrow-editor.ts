/**
 * The card's visual editor.
 *
 * It knows the card's own options and nothing about any provider: the fields
 * for a section come from what the integration says that provider accepts, so
 * a provider somebody else ships gets a real editor without this file
 * changing. Anything a selector cannot express stays in YAML, and the editor
 * says so rather than pretending the option is not there.
 */

import {
  LitElement,
  css,
  html,
  nothing,
  type PropertyValues,
  type TemplateResult,
} from 'lit';
import {
  APPEARANCE_FIELDS,
  CARD_FIELDS,
  SECTION_APPEARANCE_FIELDS,
  TEMPLATE_FIELDS,
  computeLabel,
  fieldsFor,
  labelFor,
} from './editor-schema';
import type { CardConfig, FormField, PluginConfig, ProviderDescription } from './types';

/** Options the editor sets through a form, per section. */
const SECTION_HANDLED = new Set([
  ...SECTION_APPEARANCE_FIELDS.map((field) => field.name),
  ...TEMPLATE_FIELDS.map((field) => field.name),
  'type',
  'key',
]);

export class TodayTomorrowEditor extends LitElement {
  static override properties = {
    hass: { attribute: false },
    _config: { state: true },
    _providers: { state: true },
    _open: { state: true },
  };

  declare hass?: { connection?: { subscribeMessage?: unknown }; callWS?: CallWS };
  declare _config?: CardConfig;
  declare _providers: ProviderDescription[];
  declare _open: number;
  /** Whether the provider list has been asked for yet. */
  private _asked = false;

  constructor() {
    super();
    this._providers = [];
    // Which section is expanded. One at a time: a card with six sections all
    // open is a wall of fields nobody can find anything in.
    this._open = -1;
  }

  setConfig(config: CardConfig): void {
    this._config = { ...config, plugins: [...(config.plugins ?? [])] };
  }

  /**
   * Ask for the providers once there is a connection to ask over.
   *
   * Not in connectedCallback: the dashboard creates the editor and sets
   * `hass` on it afterwards, so at connect time there is nothing to call and
   * the list would stay empty for the life of the dialog.
   */
  override willUpdate(changed: PropertyValues): void {
    if (!this._asked && changed.has('hass') && this.hass?.callWS) {
      this._asked = true;
      void this._loadProviders();
    }
  }

  /** Ask the integration what providers exist and what each one takes. */
  private async _loadProviders(): Promise<void> {
    const callWS = this.hass?.callWS;
    if (!callWS) {
      return;
    }
    try {
      const result = await callWS({ type: 'today_tomorrow/providers' });
      this._providers = (result as { providers: ProviderDescription[] }).providers ?? [];
    } catch (error) {
      // An editor that cannot list providers still edits what is there, so
      // this is worth a line in the console rather than a broken dialog.
      console.warn('today-tomorrow-card: could not list providers', error);
    }
  }

  private get _plugins(): PluginConfig[] {
    return this._config?.plugins ?? [];
  }

  private _describe(type: string): ProviderDescription | undefined {
    return this._providers.find((provider) => provider.type === type);
  }

  /** Tell the dashboard the configuration changed. */
  private _emit(config: CardConfig): void {
    this._config = config;
    this.dispatchEvent(
      new CustomEvent('config-changed', {
        detail: { config },
        bubbles: true,
        composed: true,
      }),
    );
  }

  /**
   * Fold a form's values back into a configuration.
   *
   * A field cleared in the form comes back as undefined or an empty string,
   * and is dropped rather than written as a blank: `title: ""` would be a
   * section with an empty heading, not a section using its default.
   */
  private _merged<T extends Record<string, unknown>>(
    base: T,
    values: Record<string, unknown>,
  ): T {
    const next: Record<string, unknown> = { ...base };
    for (const [key, value] of Object.entries(values)) {
      if (value === undefined || value === null || value === '') {
        delete next[key];
      } else {
        next[key] = value;
      }
    }
    return next as T;
  }

  private _cardChanged(event: CustomEvent): void {
    if (!this._config) {
      return;
    }
    event.stopPropagation();
    this._emit(
      this._merged(this._config as unknown as Record<string, unknown>, event.detail.value) as
        unknown as CardConfig,
    );
  }

  private _pluginChanged(index: number, event: CustomEvent): void {
    if (!this._config) {
      return;
    }
    event.stopPropagation();
    const plugins = [...this._plugins];
    plugins[index] = this._merged(
      plugins[index] as unknown as Record<string, unknown>,
      event.detail.value,
    ) as unknown as PluginConfig;
    this._emit({ ...this._config, plugins });
  }

  private _typeChanged(index: number, event: Event): void {
    if (!this._config) {
      return;
    }
    const type = (event.target as HTMLSelectElement).value;
    const plugins = [...this._plugins];
    // Only the shared options survive a type change: the old provider's
    // options would fail the new one's schema and take the section down.
    const kept: PluginConfig = { type };
    for (const name of SECTION_HANDLED) {
      if (name !== 'type' && name in plugins[index]) {
        (kept as Record<string, unknown>)[name] = (plugins[index] as Record<string, unknown>)[name];
      }
    }
    plugins[index] = kept;
    this._emit({ ...this._config, plugins });
  }

  private _move(index: number, by: number): void {
    if (!this._config) {
      return;
    }
    const plugins = [...this._plugins];
    const target = index + by;
    if (target < 0 || target >= plugins.length) {
      return;
    }
    [plugins[index], plugins[target]] = [plugins[target], plugins[index]];
    this._open = target;
    this._emit({ ...this._config, plugins });
  }

  private _remove(index: number): void {
    if (!this._config) {
      return;
    }
    const plugins = this._plugins.filter((_plugin, at) => at !== index);
    this._open = -1;
    this._emit({ ...this._config, plugins });
  }

  private _add(): void {
    if (!this._config) {
      return;
    }
    const type = this._providers[0]?.type ?? 'calendar';
    const plugins = [...this._plugins, { type } as PluginConfig];
    this._open = plugins.length - 1;
    this._emit({ ...this._config, plugins });
  }

  /** Options set in YAML that no form field here covers. */
  private _extras(plugin: PluginConfig, fields: FormField[]): string[] {
    const handled = new Set([...SECTION_HANDLED, ...fields.map((field) => field.name)]);
    return Object.keys(plugin).filter((key) => !handled.has(key));
  }

  private _form(
    fields: FormField[],
    data: object,
    onChange: (event: CustomEvent) => void,
  ): TemplateResult {
    return html`<ha-form
      .hass=${this.hass}
      .data=${data}
      .schema=${fields}
      .computeLabel=${computeLabel}
      @value-changed=${onChange}
    ></ha-form>`;
  }

  private _renderPlugin(plugin: PluginConfig, index: number): TemplateResult {
    const described = this._describe(plugin.type);
    const own = fieldsFor(described);
    const extras = this._extras(plugin, own);
    const open = this._open === index;

    return html`
      <div class="plugin ${open ? 'open' : ''}">
        <div class="plugin-head">
          <button
            class="disclose"
            @click=${() => {
              this._open = open ? -1 : index;
            }}
          >
            <ha-icon icon=${open ? 'mdi:chevron-down' : 'mdi:chevron-right'}></ha-icon>
            <span class="plugin-name">
              ${plugin.title ?? described?.title ?? plugin.type}
              <span class="plugin-type">${plugin.type}</span>
            </span>
          </button>
          <button
            class="icon"
            title="Move up"
            ?disabled=${index === 0}
            @click=${() => this._move(index, -1)}
          >
            <ha-icon icon="mdi:arrow-up"></ha-icon>
          </button>
          <button
            class="icon"
            title="Move down"
            ?disabled=${index === this._plugins.length - 1}
            @click=${() => this._move(index, 1)}
          >
            <ha-icon icon="mdi:arrow-down"></ha-icon>
          </button>
          <button class="icon danger" title="Remove" @click=${() => this._remove(index)}>
            <ha-icon icon="mdi:delete"></ha-icon>
          </button>
        </div>

        ${open
          ? html`
              <div class="plugin-body">
                <label class="type">
                  <span>Type</span>
                  <select .value=${plugin.type} @change=${(e: Event) => this._typeChanged(index, e)}>
                    ${this._providers.map(
                      (provider) => html`
                        <option value=${provider.type} ?selected=${provider.type === plugin.type}>
                          ${provider.title} (${provider.type})
                        </option>
                      `,
                    )}
                    ${this._describe(plugin.type)
                      ? nothing
                      : html`<option value=${plugin.type} selected>
                          ${plugin.type} — not installed
                        </option>`}
                  </select>
                </label>

                ${own.length
                  ? this._form(own, plugin, (e) => this._pluginChanged(index, e))
                  : html`<p class="hint">
                      This provider describes no options, so set them in YAML.
                    </p>`}

                <details>
                  <summary>Appearance</summary>
                  ${this._form(SECTION_APPEARANCE_FIELDS, plugin, (e) =>
                    this._pluginChanged(index, e),
                  )}
                </details>

                <details>
                  <summary>Templates</summary>
                  ${this._form(TEMPLATE_FIELDS, plugin, (e) => this._pluginChanged(index, e))}
                </details>

                ${extras.length
                  ? html`<p class="hint">
                      Set in YAML and kept as it is:
                      ${extras.map((key) => html`<code>${key}</code> `)}
                    </p>`
                  : nothing}
              </div>
            `
          : nothing}
      </div>
    `;
  }

  override render(): TemplateResult {
    if (!this._config) {
      return html``;
    }
    return html`
      <div class="editor">
        ${this._form(CARD_FIELDS, this._config, (e) => this._cardChanged(e))}

        <details>
          <summary>Appearance for every section</summary>
          ${this._form(APPEARANCE_FIELDS, this._config, (e) => this._cardChanged(e))}
        </details>

        <h4>Sections <span class="count">${this._plugins.length}</span></h4>
        ${this._plugins.length
          ? this._plugins.map((plugin, index) => this._renderPlugin(plugin, index))
          : html`<p class="hint">No sections yet. Add one to see anything on the card.</p>`}

        <button class="add" @click=${() => this._add()}>
          <ha-icon icon="mdi:plus"></ha-icon> Add a section
        </button>
      </div>
    `;
  }

  static override styles = css`
    .editor {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h4 {
      margin: 8px 0 0;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .count {
      font-weight: 400;
      color: var(--secondary-text-color);
    }
    .plugin {
      border: 1px solid var(--divider-color);
      border-radius: 8px;
      overflow: hidden;
    }
    .plugin-head {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 4px 4px 4px 0;
      background: var(--secondary-background-color);
    }
    .disclose {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
      text-align: left;
      background: none;
      border: 0;
      padding: 6px 8px;
      cursor: pointer;
      color: var(--primary-text-color);
      font: inherit;
    }
    .plugin-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .plugin-type {
      color: var(--secondary-text-color);
      font-size: 0.85em;
      margin-left: 6px;
    }
    .plugin-body {
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .type {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .type span {
      font-size: 0.85em;
      color: var(--secondary-text-color);
    }
    select {
      padding: 8px;
      border-radius: 4px;
      border: 1px solid var(--divider-color);
      background: var(--card-background-color);
      color: var(--primary-text-color);
      font: inherit;
    }
    button.icon {
      background: none;
      border: 0;
      cursor: pointer;
      color: var(--secondary-text-color);
      padding: 4px;
      border-radius: 4px;
    }
    button.icon:hover:not([disabled]) {
      color: var(--primary-text-color);
    }
    button.icon[disabled] {
      opacity: 0.3;
      cursor: default;
    }
    button.icon.danger:hover {
      color: var(--error-color);
    }
    button.add {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 10px;
      border: 1px dashed var(--divider-color);
      border-radius: 8px;
      background: none;
      color: var(--primary-color);
      cursor: pointer;
      font: inherit;
    }
    details summary {
      cursor: pointer;
      padding: 6px 0;
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    .hint {
      margin: 0;
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    code {
      background: var(--secondary-background-color);
      padding: 1px 4px;
      border-radius: 3px;
    }
  `;
}

/** What `hass.callWS` looks like from here. */
type CallWS = (message: { type: string }) => Promise<unknown>;

if (!customElements.get('today-tomorrow-card-editor')) {
  customElements.define('today-tomorrow-card-editor', TodayTomorrowEditor);
}

export { labelFor };
