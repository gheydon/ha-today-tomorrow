/**
 * The public renderer registry.
 *
 * Put on `window` and created by whoever gets there first, so a plugin that
 * loads before the card still has somewhere to register. The card only ever
 * reads from it, which means load order stops mattering: a plugin registered
 * after the card has drawn triggers a redraw rather than being missed.
 */

import type { ItemRenderer, PluginRegistry } from './types';

const LISTENERS = new Set<() => void>();

function create(): PluginRegistry {
  const renderers = new Map<string, ItemRenderer>();

  return {
    register(renderer: ItemRenderer) {
      if (!renderer?.type || typeof renderer.render !== 'function') {
        throw new TypeError('A today/tomorrow renderer needs a type and a render function');
      }
      if (renderers.has(renderer.type)) {
        // Replacing is allowed on purpose: overriding how the built-in waste
        // renderer draws is a reasonable thing to want, and refusing would
        // mean forking the card to do it.
        console.info(`today-tomorrow: replacing the renderer for "${renderer.type}"`);
      }
      renderers.set(renderer.type, renderer);
      LISTENERS.forEach((listener) => listener());
    },
    get(type: string) {
      return renderers.get(type);
    },
    all() {
      return [...renderers.values()];
    },
  };
}

export function registry(): PluginRegistry {
  if (!window.todayTomorrowPlugins) {
    window.todayTomorrowPlugins = create();
  }
  return window.todayTomorrowPlugins;
}

/** Redraw when someone registers a renderer, whenever that happens. */
export function onRegister(listener: () => void): () => void {
  LISTENERS.add(listener);
  return () => LISTENERS.delete(listener);
}
