const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

class Element {
  constructor(tag = '') { this.tag = tag; this.children = []; this.textContent = ''; this.listeners = {}; this.style = {}; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  setAttribute(name, value) { (this.attributes ||= {})[name] = value; }
  querySelector() { return null; }
  dispatchEvent(event) { this.event = event; }
}
const registry = new Map();
const context = {
  HTMLElement: Element,
  document: {
    createElement: (tag) => new Element(tag),
    createTextNode: (text) => { const el = new Element(); el.textContent = text; return el; },
    querySelector: () => null,
  },
  customElements: { define: (name, value) => registry.set(name, value) },
  window: {},
  CustomEvent: class { constructor(type, options) { this.type = type; this.detail = options.detail; } },
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../../../custom_components/abfallkalender/abfallkalender-card.js'), 'utf8'), context);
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
  assert.ok(elements.some((e) => e.textContent === 'Donnerstag, 03.12.2026' || e.textContent === 'Morgen, 03.12.2026' || e.textContent === 'Heute, 03.12.2026'));
  assert.ok(elements.some((e) => e.textContent === '<Bio>'));
  assert.ok(elements.some((e) => e.textContent === 'Papier'));
  assert.equal(elements.filter((e) => e.tag === 'img').length, 1);
});
test('unknown and unavailable states never display a guessed pickup', () => {
  for (const state of ['unknown', 'unavailable']) {
    const elements = flatten(makeCard({ state, attributes: {} }));
    assert.ok(elements.some((e) => e.textContent.includes('Keine sichere Aussage')));
    assert.equal(elements.filter((e) => e.tag === 'img').length, 0);
    assert.equal(elements.filter((e) => e.tag === 'ha-icon').length, 0);
  }
});

test('highlights today and tomorrow, but not later dates, even with date hidden', () => {
  const card = makeCard({ state: '2026-12-31', attributes: { abholungen: [] } });
  card._today = () => '2026-12-31';
  for (const [state, expected] of [['2026-12-31', true], ['2027-01-01', true], ['2027-01-02', false]]) {
    card.hass = { states: { 'sensor.next': { state, attributes: { abholungen: [] } } } };
    const icon = flatten(card).find((element) => element.tag === 'ha-icon');
    assert.equal(icon.className.includes('soon'), expected);
    assert.equal(icon.attributes.icon, expected ? 'mdi:calendar-alert' : 'mdi:calendar');
  }
  card.setConfig({ entity: 'sensor.next', show_date: false });
  assert.ok(flatten(card).some((element) => element.tag === 'ha-icon'));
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

test('formats today, tomorrow and weekdays across year boundaries', () => {
  const card = new Card();
  card._today = () => '2026-12-31';
  assert.equal(card._dateLabel('2026-12-31'), 'Heute, 31.12.2026');
  assert.equal(card._dateLabel('2027-01-01'), 'Morgen, 01.01.2027');
  assert.equal(card._dateLabel('2027-01-02'), 'Samstag, 02.01.2027');
});

test('switches the card, date and picker labels to the profile language', () => {
  const state = { state: '2027-01-02', attributes: { abholungen: [{ name: 'Bio' }] } };
  const card = makeCard(state);
  const hass = { locale: { language: 'en-GB' }, states: { 'sensor.next': state } };
  card._today = () => '2026-12-31';
  card.hass = hass;
  const elements = flatten(card);
  assert.ok(elements.some((e) => e.textContent === 'Next collection'));
  assert.ok(elements.some((e) => e.textContent === 'Saturday, 02/01/2027'));
  assert.ok(elements.some((e) => e.textContent === 'Bio'));
  assert.equal(elements.find((e) => e.tag === 'button').attributes['aria-label'], 'Mark Bio as ready for collection');
  assert.equal(card._dateLabel('2026-12-31'), 'Today, 31/12/2026');
  assert.equal(card._dateLabel('2027-01-01'), 'Tomorrow, 01/01/2027');

  const querySelector = context.document.querySelector;
  try {
    context.document.querySelector = () => ({ hass });
    assert.equal(context.window.customCards[0].name, 'Abfallkalender – next collection');
  } finally {
    context.document.querySelector = querySelector;
  }
});

test('switches editor labels and retains the configured title', () => {
  const editor = new Editor();
  editor.setConfig({ title: 'Unsere Tonnen' });
  editor.hass = { locale: { language: 'de' }, states: {} };
  editor.hass = { locale: { language: 'en' }, states: {} };
  const elements = flatten(editor);
  assert.ok(elements.some((e) => e.textContent === 'Overall next collection sensor'));
  assert.ok(elements.some((e) => e.textContent.trim() === 'Show date'));
  assert.equal(elements.find((e) => e.type === 'text').value, 'Unsere Tonnen');
});

test('visibility settings hide the selected parts independently', () => {
  const card = makeCard({ state: '2026-12-03', attributes: { abholungen: [
    { name: 'Bio', bild: '/abfallkalender/graphics/small_brown.png' },
  ] } });
  card.setConfig({ entity: 'sensor.next', show_date: false, show_image: false, show_name: false });
  const elements = flatten(card);
  assert.ok(!elements.some((e) => e.className === 'date'));
  assert.ok(!elements.some((e) => e.textContent === 'Bio'));
  assert.equal(elements.filter((e) => e.tag === 'img').length, 0);
  card.setConfig({ entity: 'sensor.next', show_date: true, show_image: true, show_name: true });
  assert.ok(flatten(card).some((e) => e.textContent === 'Bio'));
  assert.equal(flatten(card).filter((e) => e.tag === 'img').length, 1);
});

test('sets and clears the check across open cards when the overall sensor updates', async () => {
  const date = '2026-12-03';
  const stateFor = (state, ready) => ({ state, attributes: { abholungen: [
    { name: 'Bio', bild: '/abfallkalender/graphics/small_brown.png', bereit: ready },
    { name: 'Papier', bild: null, bereit: false },
  ] } });
  const cards = [new Card(), new Card()];
  cards.forEach((card) => card.setConfig({ entity: 'sensor.next' }));
  const publish = (state) => cards.forEach((card, index) => {
    card.hass = {
      locale: { language: ['de', 'en'][index] },
      states: { 'sensor.next': state },
      callWS,
    };
  });
  const commands = [];
  const callWS = (command) => {
    commands.push({ ...command });
    publish(stateFor(command.date, command.ready));
  };
  const buttons = (card) => flatten(card).filter((el) => el.tag === 'button');
  const checks = (card) => flatten(card).filter((el) => el.className === 'bin-check');
  publish(stateFor(date, false));
  const [bio, paper] = buttons(cards[0]);
  assert.ok(bio.children.some((el) => el.tag === 'img'));
  assert.ok(flatten(paper).some((el) => el.textContent === 'Papier'));
  assert.equal(checks(cards[0])[0].style.visibility, 'hidden');
  await bio.listeners.click();
  for (const card of cards) {
    assert.equal(buttons(card)[0].attributes['aria-pressed'], 'true');
    assert.equal(checks(card)[0].textContent.trim(), '✅');
    assert.equal(checks(card)[0].style.visibility, 'visible');
    assert.equal(checks(card)[1].style.visibility, 'hidden');
  }
  assert.equal(checks(makeCard(stateFor(date, true)))[0].style.visibility, 'visible');
  await buttons(cards[1])[0].listeners.click();
  assert.deepEqual(commands, [true, false].map((ready) => ({
    type: 'abfallkalender/set_bin_ready', entity_id: 'sensor.next', date, name: 'Bio', ready,
  })));
  assert.ok(cards.every((card) => checks(card)[0].style.visibility === 'hidden'));
  publish(stateFor('2026-12-10', false));
  assert.ok(cards.every((card) => buttons(card)[0].attributes['aria-pressed'] === 'false'));
});

test('reports a rejected change and keeps the last state from Home Assistant', async () => {
  const card = new Card();
  card.setConfig({ entity: 'sensor.next' });
  card.hass = {
    locale: { language: 'en' },
    states: { 'sensor.next': {
      state: '2026-12-03', attributes: { abholungen: [{ name: 'Bio', bereit: true }] },
    } },
    callWS: async () => { throw new Error('Rejected'); },
  };
  const button = flatten(card).find((el) => el.tag === 'button');
  await button.listeners.click();
  assert.equal(button.attributes['aria-pressed'], 'true');
  assert.equal(flatten(card).find((el) => el.attributes?.role === 'status').textContent, 'The mark could not be saved.');
});

test('editor persists visibility choices without losing entity', () => {
  const editor = new Editor();
  editor.setConfig({ entity: 'sensor.next' });
  editor.hass = { states: {} };
  const checkbox = flatten(editor).filter((e) => e.type === 'checkbox')[1];
  assert.equal(checkbox.checked, true);
  checkbox.checked = false;
  checkbox.listeners.change();
  assert.equal(editor.event.detail.config.show_date, false);
  assert.equal(editor.event.detail.config.entity, 'sensor.next');
});

test('card title is configurable and can be hidden', () => {
  const card = makeCard({ state: '2026-12-03', attributes: { abholungen: [] } });
  assert.ok(flatten(card).some((e) => e.textContent === 'Nächste Abholung'));
  card.setConfig({ entity: 'sensor.next', title: 'Unsere Tonnen' });
  assert.ok(flatten(card).some((e) => e.textContent === 'Unsere Tonnen'));
  card.setConfig({ entity: 'sensor.next', title: 'Unsere Tonnen', show_title: false });
  assert.ok(!flatten(card).some((e) => e.className === 'title'));
});

test('editor changes title and visibility independently', () => {
  const editor = new Editor();
  editor.setConfig({ entity: 'sensor.next' });
  editor.hass = { states: {} };
  const input = flatten(editor).find((e) => e.type === 'text');
  input.value = 'Abfallübersicht';
  input.listeners.input();
  assert.equal(editor.event.detail.config.title, 'Abfallübersicht');
  const checkbox = flatten(editor).find((e) => e.type === 'checkbox');
  checkbox.checked = false;
  checkbox.listeners.change();
  assert.equal(editor.event.detail.config.show_title, false);
  assert.equal(editor.event.detail.config.title, 'Abfallübersicht');
  assert.equal(editor.event.detail.config.entity, 'sensor.next');
});
