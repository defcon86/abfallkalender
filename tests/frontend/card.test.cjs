const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

class Element {
  constructor(tag = '') { this.tag = tag; this.children = []; this.textContent = ''; this.listeners = {}; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  dispatchEvent(event) { this.event = event; }
}
const registry = new Map();
const context = {
  HTMLElement: Element,
  document: { createElement: (tag) => new Element(tag) },
  customElements: { define: (name, value) => registry.set(name, value) },
  window: {},
  CustomEvent: class { constructor(type, options) { this.type = type; this.detail = options.detail; } },
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../../custom_components/abfallkalender/abfallkalender-card.js'), 'utf8'), context);
const Card = registry.get('abfallkalender-card');
const Editor = registry.get('abfallkalender-card-editor');
function flatten(element) { return [element, ...element.children.flatMap(flatten)]; }
function makeCard(state) {
  const card = new Card();
  card.setConfig({ entity: 'sensor.next' });
  card.hass = { states: { 'sensor.next': state } };
  return card;
}
test('shows every next pickup, associated image and German date safely', () => {
  const card = makeCard({ state: '2026-12-03', attributes: { abholungen: [
    { name: '<Bio>', bild: '/abfallkalender/graphics/small_brown.png' },
    { name: 'Papier', bild: null },
  ] } });
  const elements = flatten(card);
  assert.ok(elements.some((e) => e.textContent === '03.12.2026'));
  assert.ok(elements.some((e) => e.textContent === '<Bio>'));
  assert.ok(elements.some((e) => e.textContent === 'Papier'));
  assert.equal(elements.filter((e) => e.tag === 'img').length, 1);
});
test('unknown and unavailable states never display a guessed pickup', () => {
  for (const state of ['unknown', 'unavailable']) {
    const elements = flatten(makeCard({ state, attributes: {} }));
    assert.ok(elements.some((e) => e.textContent.includes('Keine sichere Aussage')));
    assert.equal(elements.filter((e) => e.tag === 'img').length, 0);
  }
});
test('editor emits entity selection and preserves other options', () => {
  const editor = new Editor();
  editor.setConfig({ title: 'Test' });
  editor.hass = { states: {} };
  const picker = flatten(editor).find((e) => e.tag === 'ha-entity-picker');
  picker.listeners['value-changed']({ detail: { value: 'sensor.next' } });
  assert.equal(editor.event.type, 'config-changed');
  assert.equal(editor.event.detail.config.entity, 'sensor.next');
  assert.equal(editor.event.detail.config.title, 'Test');
});
