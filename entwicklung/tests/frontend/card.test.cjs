const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

class Element {
  constructor(tag = '') { this.tag = tag; this.children = []; this.textContent = ''; this.listeners = {}; this.style = {}; this.dataset = {}; }
  append(...children) { this.children.push(...children); }
  get childElementCount() { return this.children.filter((child) => child.tag).length; }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, fn) { this.listeners[name] = fn; }
  setAttribute(name, value) { (this.attributes ||= {})[name] = value; }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  querySelectorAll(selector) {
    return this.children.flatMap(flatten)
      .filter((child) => child.className?.split(' ').includes(selector.slice(1)));
  }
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
  for (const [state, label] of [
    ['2026-12-31', 'Heute, 31.12.2026'],
    ['2027-01-01', 'Morgen, 01.01.2027'],
    ['2027-01-02', 'Samstag, 02.01.2027'],
  ]) {
    card.setConfig({ entity: 'sensor.next' });
    card.hass = { states: { 'sensor.next': { state, attributes: {} } } };
    assert.equal(card.querySelector('.date').textContent, label);
  }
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
    assert.equal(context.window.customCards[0].description, 'Shows collection dates and the bins due for collection.');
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
  assert.equal(elements.find((e) => e.tag === 'ha-entity-picker').attributes['aria-label'], 'Overall next collection sensor');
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

function makePreviewCard(period, state, config = {}, today = '2026-12-31') {
  const card = new Card();
  card._today = () => today;
  card.setConfig({ entity: 'sensor.next', period, ...config });
  card.hass = { states: { 'sensor.next': state } };
  return card;
}

function previewDay(datum, ...names) {
  return { datum, abholungen: names.map((name) => ({ name, bild: null, bereit: false })) };
}

function visiblePickups(card, names) {
  return flatten(card).map((el) => el.textContent).filter((label) => names.includes(label));
}

test('selects pickups by period across the year boundary in every layout', () => {
  const today = previewDay('2026-12-31', 'Bio', 'Papier');
  const tomorrow = previewDay('2027-01-01', 'Rest');
  const weekEnd = previewDay('2027-01-06', 'Gelb');
  const followingWeek = previewDay('2027-01-07', 'Glas');
  const state = {
    state: today.datum,
    attributes: {
      abholungen: today.abholungen,
      vorschau: [today, tomorrow, weekEnd, followingWeek],
      vorschau_unbekannt: [],
    },
  };
  const names = ['Bio', 'Papier', 'Rest', 'Gelb', 'Glas'];
  const expected = {
    next: ['Bio', 'Papier'],
    today: ['Bio', 'Papier'],
    today_tomorrow: ['Bio', 'Papier', 'Rest'],
    today_next: ['Bio', 'Papier', 'Rest'],
    week: ['Bio', 'Papier', 'Rest', 'Gelb'],
  };
  for (const layout of ['auto', 'horizontal', 'vertical', 'compact']) {
    for (const [period, pickups] of Object.entries(expected)) {
      const card = makePreviewCard(period, state, { layout });
      assert.deepEqual(visiblePickups(card, names), pickups, `${layout}/${period}`);
      assert.equal(card.querySelector('.body').dataset.layout, layout);
    }
  }
});

test('today and next includes a later pickup beyond the week, with or without a pickup today', () => {
  const today = previewDay('2026-12-31', 'Bio');
  const later = previewDay('2027-01-08', 'Papier', 'Rest');
  for (const hasToday of [true, false]) {
    const next = hasToday ? today : later;
    const state = {
      state: next.datum,
      attributes: {
        abholungen: next.abholungen,
        vorschau: hasToday ? [today, later] : [later],
        vorschau_unbekannt: [],
      },
    };
    const card = makePreviewCard('today_next', state);
    assert.deepEqual(
      visiblePickups(card, ['Bio', 'Papier', 'Rest']),
      hasToday ? ['Bio', 'Papier', 'Rest'] : ['Papier', 'Rest'],
    );
    assert.ok(flatten(card).some((el) => el.textContent === 'Freitag, 08.01.2027'));
  }
});

test('week fallback is opt-in and applies only to a week without pickups and a valid state', () => {
  const later = previewDay('2027-01-08', 'Papier');
  const state = {
    state: later.datum,
    attributes: { abholungen: later.abholungen, vorschau: [later], vorschau_unbekannt: [] },
  };
  for (const period of ['today', 'today_tomorrow', 'week']) {
    const card = makePreviewCard(period, state);
    assert.deepEqual(visiblePickups(card, ['Papier']), [], period);
    assert.ok(flatten(card).some((el) => /keine abholung/i.test(el.textContent)), period);
    card.setConfig({ entity: 'sensor.next', period, show_next_if_empty: true });
    assert.deepEqual(visiblePickups(card, ['Papier']), period === 'week' ? ['Papier'] : [], period);
  }
  const inWeek = previewDay('2027-01-02', 'Bio');
  const nonempty = makePreviewCard('week', {
    state: inWeek.datum,
    attributes: { abholungen: inWeek.abholungen, vorschau: [inWeek, later], vorschau_unbekannt: [] },
  }, { show_next_if_empty: true });
  assert.deepEqual(visiblePickups(nonempty, ['Bio', 'Papier']), ['Bio']);

  const unknown = makePreviewCard('week', {
    state: 'unknown',
    attributes: { vorschau: [later], vorschau_unbekannt: ['2027-01-02'] },
  }, { show_next_if_empty: true });
  assert.deepEqual(visiblePickups(unknown, ['Papier']), []);
  assert.ok(flatten(unknown).some((el) => /keine sichere aussage/i.test(el.textContent)));
});

test('a known preview pickup remains visible alongside uncertainty inside the selected period', () => {
  const later = previewDay('2027-01-01', 'Papier');
  const state = {
    state: 'unknown',
    attributes: { vorschau: [later], vorschau_unbekannt: ['2026-12-31'] },
  };
  const card = makePreviewCard('today_tomorrow', state);
  assert.deepEqual(visiblePickups(card, ['Papier']), ['Papier']);
  assert.ok(flatten(card).some((el) => /keine sichere aussage/i.test(el.textContent)));
  card.setConfig({ entity: 'sensor.next', period: 'today' });
  assert.deepEqual(visiblePickups(card, ['Papier']), []);
  assert.ok(flatten(card).some((el) => /keine sichere aussage/i.test(el.textContent)));

  const outsidePeriod = makePreviewCard('today', {
    state: 'unknown',
    attributes: { vorschau: [], vorschau_unbekannt: ['2027-01-01'] },
  });
  assert.ok(flatten(outsidePeriod).some((el) => /keine abholung/i.test(el.textContent)));
  assert.ok(!flatten(outsidePeriod).some((el) => /keine sichere aussage/i.test(el.textContent)));
});

test('today and next preserves a known pickup today when an unknown day could be next', () => {
  const today = previewDay('2026-12-31', 'Bio');
  const later = previewDay('2027-01-02', 'Papier');
  const card = makePreviewCard('today_next', {
    state: today.datum,
    attributes: {
      abholungen: today.abholungen,
      vorschau: [today, later],
      vorschau_unbekannt: ['2027-01-01'],
    },
  });
  assert.deepEqual(visiblePickups(card, ['Bio', 'Papier']), ['Bio']);
  assert.ok(card.querySelector('.uncertain').textContent.includes('Morgen, 01.01.2027'));
});

test('sends independent ready changes for each bin and date shown in a preview', async () => {
  const today = previewDay('2026-12-31', 'Bio', 'Papier');
  const tomorrow = previewDay('2027-01-01', 'Bio');
  tomorrow.abholungen[0].bereit = true;
  const state = {
    state: today.datum,
    attributes: { abholungen: today.abholungen, vorschau: [today, tomorrow], vorschau_unbekannt: [] },
  };
  const card = makePreviewCard('today_tomorrow', state, { layout: 'compact' });
  const commands = [];
  card.hass = { states: { 'sensor.next': state }, callWS: (command) => commands.push({ ...command }) };
  const buttons = flatten(card).filter((el) => el.tag === 'button');
  assert.deepEqual(buttons.map((el) => el.attributes['aria-pressed']), ['false', 'false', 'true']);
  for (const button of buttons) await button.listeners.click();
  const expected = [
    { date: today.datum, name: 'Bio', ready: true },
    { date: today.datum, name: 'Papier', ready: true },
    { date: tomorrow.datum, name: 'Bio', ready: false },
  ];
  assert.deepEqual(commands, expected.map((command) => ({
    type: 'abfallkalender/set_bin_ready', entity_id: 'sensor.next', ...command,
  })));
});

test('re-evaluates the preview period after midnight without a sensor update', () => {
  const today = previewDay('2026-12-31', 'Bio');
  const tomorrow = previewDay('2027-01-01', 'Papier');
  const state = {
    state: today.datum,
    attributes: { abholungen: today.abholungen, vorschau: [today, tomorrow], vorschau_unbekannt: [] },
  };
  const card = makePreviewCard('today', state);
  assert.deepEqual(visiblePickups(card, ['Bio', 'Papier']), ['Bio']);
  let tick;
  const timer = Symbol('timer');
  context.setInterval = (callback) => {
    tick = callback;
    return timer;
  };
  context.clearInterval = (id) => assert.equal(id, timer);
  try {
    card.connectedCallback();
    card._today = () => tomorrow.datum;
    tick();
    card.disconnectedCallback();
  } finally {
    delete context.setInterval;
    delete context.clearInterval;
  }
  assert.deepEqual(visiblePickups(card, ['Bio', 'Papier']), ['Papier']);
  assert.ok(flatten(card).some((el) => el.textContent === 'Heute, 01.01.2027'));
});

test('existing sensor attributes still supply the next date when no preview is present', () => {
  const state = { state: '2027-01-01', attributes: { abholungen: [{ name: 'Bio', bereit: true }] } };
  const card = makePreviewCard(undefined, state);
  assert.deepEqual(visiblePickups(card, ['Bio']), ['Bio']);
  assert.ok(flatten(card).some((el) => el.textContent === 'Morgen, 01.01.2027'));
  assert.equal(flatten(card).find((el) => el.tag === 'button').attributes['aria-pressed'], 'true');
});

test('editor persists the period, layout and optional week fallback per card', () => {
  const editor = new Editor();
  editor.setConfig({ entity: 'sensor.next', title: 'Unsere Tonnen', show_image: false });
  editor.hass = { states: {} };
  const control = (name) => flatten(editor).find((el) => (el.name || el.attributes?.name) === name);
  const period = control('period');
  const layout = control('layout');
  assert.equal(period.value, 'next');
  assert.equal(layout.value, 'auto');
  period.value = 'week';
  period.listeners.change();
  assert.equal(editor.event.detail.config.period, 'week');
  const fallback = control('show_next_if_empty');
  assert.equal(fallback.checked, false);
  fallback.checked = true;
  fallback.listeners.change();
  assert.equal(editor.event.detail.config.show_next_if_empty, true);
  const currentLayout = control('layout');
  currentLayout.value = 'compact';
  currentLayout.listeners.change();
  assert.deepEqual({ ...editor.event.detail.config }, {
    entity: 'sensor.next',
    title: 'Unsere Tonnen',
    show_image: false,
    period: 'week',
    layout: 'compact',
    show_next_if_empty: true,
  });
  editor.setConfig(editor.event.detail.config);
  assert.equal(control('period').value, 'week');
  assert.equal(control('layout').value, 'compact');
  assert.equal(control('show_next_if_empty').checked, true);
});
