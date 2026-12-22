const CARD_TEXT = {
  de: {
    pickerName: 'Abfallkalender',
    pickerDescription: 'Zeigt Abholtermine und die zugehörigen Tonnen.',
    periods: { next: 'Nächste Abholung', today: 'Heute', today_tomorrow: 'Heute und morgen', today_next: 'Heute und nächste Abholung', week: 'Nächste 7 Tage' },
    layouts: { auto: 'Automatisch', horizontal: 'Nebeneinander', vertical: 'Untereinander', compact: 'Kompakte Liste' },
    periodLabel: 'Zeitraum',
    layoutLabel: 'Anordnung',
    show_next_if_empty: 'Bei leerer Woche nächste Abholung anzeigen',
    emptyPeriod: 'Keine Abholung in diesem Zeitraum.',
    outsideWeek: 'Nächste Abholung nach diesem Zeitraum',
    uncertainDays: (dates) => `Keine sichere Aussage für: ${dates}`,
    today: 'Heute',
    tomorrow: 'Morgen',
    selectSensor: 'Bitte den Gesamtsensor auswählen.',
    unknownSchedule: 'Keine sichere Aussage möglich. Bitte Kalenderdaten prüfen.',
    pickupSoon: 'Abholung heute oder morgen',
    pickupDate: 'Abholtermin',
    noBins: 'Keine Tonneninformationen verfügbar.',
    bin: 'Tonne',
    markReady: (name) => `${name} als bereitgestellt markieren`,
    clearReady: (name) => `Markierung für ${name} entfernen`,
    toggleReady: 'Bereitstellung umschalten',
    readyError: 'Die Markierung konnte nicht gespeichert werden.',
    sensorLabel: 'Gesamtsensor für die nächste Abholung',
    titleLabel: 'Kartentitel',
    show_title: 'Titel anzeigen',
    show_date: 'Datum anzeigen',
    show_image: 'Grafik anzeigen',
    show_name: 'Name anzeigen',
  },
  en: {
    pickerName: 'Abfallkalender',
    pickerDescription: 'Shows collection dates and the bins due for collection.',
    periods: { next: 'Next collection', today: 'Today', today_tomorrow: 'Today and tomorrow', today_next: 'Today and next collection', week: 'Next 7 days' },
    layouts: { auto: 'Automatic', horizontal: 'Side by side', vertical: 'Stacked', compact: 'Compact list' },
    periodLabel: 'Period',
    layoutLabel: 'Layout',
    show_next_if_empty: 'Show next collection if the week is empty',
    emptyPeriod: 'No collections in this period.',
    outsideWeek: 'Next collection after this period',
    uncertainDays: (dates) => `The collection schedule is unclear for: ${dates}`,
    today: 'Today',
    tomorrow: 'Tomorrow',
    selectSensor: 'Select the overall collection sensor.',
    unknownSchedule: 'The collection schedule is unclear. Check the calendar data.',
    pickupSoon: 'Collection today or tomorrow',
    pickupDate: 'Collection date',
    noBins: 'No bin information available.',
    bin: 'Bin',
    markReady: (name) => `Mark ${name} as ready for collection`,
    clearReady: (name) => `Clear the mark for ${name}`,
    toggleReady: 'Toggle readiness for collection',
    readyError: 'The mark could not be saved.',
    sensorLabel: 'Overall next collection sensor',
    titleLabel: 'Card title',
    show_title: 'Show title',
    show_date: 'Show date',
    show_image: 'Show graphic',
    show_name: 'Show name',
  },
};

function cardLocale(hass) {
  const language = hass?.locale?.language || hass?.language || 'de';
  const locale = language.replaceAll('_', '-');
  return /^(de|en)(-|$)/i.test(locale) ? locale : 'en';
}

function cardText(hass) {
  return CARD_TEXT[cardLocale(hass).split('-')[0].toLowerCase()];
}

function optionValue(config, key, choices, fallback) {
  return Object.hasOwn(choices, config?.[key]) ? config[key] : fallback;
}

function isDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function addDays(value, days) {
  const date = new Date(`${value}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

class AbfallkalenderCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement('abfallkalender-card-editor');
  }

  static getStubConfig(hass) {
    const entity = Object.values(hass.states).find(
      (state) => state.entity_id.startsWith('sensor.') && Array.isArray(state.attributes.abholungen)
    );
    return { entity: entity?.entity_id || '' };
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    const previous = this._hass?.states[this._config?.entity];
    const previousLocale = cardLocale(this._hass);
    const previousZone = this._hass?.config?.time_zone;
    this._hass = hass;
    if (!this._rendered || previous !== hass.states[this._config?.entity]
      || previousLocale !== cardLocale(hass) || previousZone !== hass.config?.time_zone
      || this._today() !== this._lastToday) this._render();
  }

  connectedCallback() {
    this._clock = setInterval(() => {
      const today = this._today();
      if (today !== this._lastToday) this._render();
    }, 60000);
  }

  disconnectedCallback() {
    clearInterval(this._clock);
  }

  _today() {
    const timeZone = this._hass?.config?.time_zone;
    try {
      if (!this._dateFormatter || this._formatterZone !== timeZone) {
        this._dateFormatter = new Intl.DateTimeFormat('en-CA', {
          timeZone, year: 'numeric', month: '2-digit', day: '2-digit',
        });
        this._formatterZone = timeZone;
      }
      const parts = this._dateFormatter.formatToParts(new Date());
      const value = (type) => parts.find((part) => part.type === type).value;
      return `${value('year')}-${value('month')}-${value('day')}`;
    } catch (_) {
      return null;
    }
  }

  _dateLabel(value, today = this._today()) {
    if (!isDate(value)) return value;
    const date = new Date(`${value}T00:00:00Z`);
    const locale = cardLocale(this._hass);
    const text = cardText(this._hass);
    const prefix = value === today ? text.today : today && value === addDays(today, 1)
      ? text.tomorrow : new Intl.DateTimeFormat(locale, { weekday: 'long', timeZone: 'UTC' }).format(date);
    const formattedDate = new Intl.DateTimeFormat(locale, {
      year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'UTC',
    }).format(date);
    return `${prefix}, ${formattedDate}`;
  }

  _schedule(state, period, today) {
    const attributes = state?.attributes;
    const next = isDate(state?.state) ? { datum: state.state, abholungen: attributes.abholungen } : null;
    if (period === 'next') return { days: next ? [next] : [], uncertain: [], unknown: !next };
    if (!today || !state || state.state === 'unavailable') return { days: [], uncertain: [], unknown: true };

    const hasPreview = Array.isArray(attributes.vorschau);
    const preview = hasPreview ? attributes.vorschau : next ? [next] : [];
    const pickups = preview.filter((day) => isDate(day?.datum)
      && day.datum >= today && Array.isArray(day.abholungen) && day.abholungen.length > 0)
      .sort((left, right) => left.datum.localeCompare(right.datum));
    const later = pickups.find((day) => day.datum > today);
    const weekEnd = addDays(today, 6);
    const end = {
      today,
      today_tomorrow: addDays(today, 1),
      today_next: later?.datum || weekEnd,
      week: weekEnd,
    }[period];
    const uncertain = Array.isArray(attributes.vorschau_unbekannt)
      ? [...new Set(attributes.vorschau_unbekannt.filter((day) => isDate(day) && day >= today && day <= end))].sort()
      : [];
    const laterIsCertain = !uncertain.some((day) => day > today);
    const days = period === 'today_next'
      ? pickups.filter((day) => day.datum === today || (day === later && laterIsCertain))
      : pickups.filter((day) => day.datum <= end);
    // The legacy sensor's first collection proves only the dates through that collection.
    const unknown = (!hasPreview && (!next || next.datum < end))
      || (period === 'today_next' && !later);
    const fallback = period === 'week' && this._config.show_next_if_empty === true
      && days.length === 0 && uncertain.length === 0 && next && next.datum > end ? next : null;
    return { days, uncertain, unknown, fallback };
  }

  getCardSize() {
    const height = this.firstElementChild?.offsetHeight;
    return height > 0 ? Math.ceil(height / 50) : this._cardSize || 1;
  }

  getGridOptions() { return { columns: 6, min_columns: 3, rows: 'auto' }; }

  _message(text, className = '') {
    const message = document.createElement('div');
    message.className = className ? `message ${className}` : 'message';
    message.textContent = text;
    return message;
  }

  _renderDay(day, text) {
    const section = document.createElement('section');
    section.className = 'pickup-day';
    section.dataset.date = day.datum;
    section.setAttribute('aria-label', this._dateLabel(day.datum, this._lastToday));
    const dateLine = document.createElement('div');
    dateLine.className = 'date-line';
    const icon = document.createElement('ha-icon');
    const today = this._lastToday;
    const soon = today && (day.datum === today || day.datum === addDays(today, 1));
    icon.className = soon ? 'pickup-icon soon' : 'pickup-icon';
    icon.setAttribute('icon', soon ? 'mdi:calendar-alert' : 'mdi:calendar');
    icon.setAttribute('aria-label', soon ? text.pickupSoon : text.pickupDate);
    dateLine.append(icon);
    if (this._config.show_date !== false) {
      const date = document.createElement('time');
      date.className = 'date';
      date.dateTime = day.datum;
      date.textContent = this._dateLabel(day.datum, today);
      dateLine.append(date);
    }
    section.append(dateLine);
    const items = document.createElement('div');
    items.className = 'items';
    const pickups = Array.isArray(day.abholungen) ? day.abholungen.filter((pickup) => pickup && typeof pickup === 'object') : [];
    if (!pickups.length) section.append(this._message(text.noBins));
    const bins = pickups.map((pickup) => this._renderBin(pickup, day.datum, text)).filter(Boolean);
    if (bins.length) {
      items.append(...bins);
      section.append(items);
    }
    return section;
  }

  _render() {
    if (!this._config || !this._hass) return;
    const text = cardText(this._hass);
    const period = optionValue(this._config, 'period', text.periods, 'next');
    const layout = optionValue(this._config, 'layout', text.layouts, 'auto');
    this._rendered = true;
    this._lastToday = this._today();
    const focused = this.querySelector('.bin-button:focus')?.value;
    const card = document.createElement('ha-card');
    const style = document.createElement('style');
    style.textContent = `
      abfallkalender-card { display: block; }
      abfallkalender-card .body { padding: 18px; container-type: inline-size; }
      abfallkalender-card .title { margin: 0 0 12px; font-size: 1.15em; font-weight: 600; }
      abfallkalender-card .title:last-child { margin-bottom: 0; }
      abfallkalender-card .pickup-days { display: grid; gap: 12px; }
      abfallkalender-card .pickup-day { min-width: 0; }
      abfallkalender-card .pickup-day + .pickup-day { padding-top: 12px; border-top: 1px solid var(--divider-color, #8885); }
      abfallkalender-card [data-layout="horizontal"] .pickup-days { grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); overflow-x: auto; }
      abfallkalender-card [data-layout="horizontal"] .pickup-days:has(.pickup-day + .pickup-day) { grid-auto-columns: minmax(130px, 1fr); }
      abfallkalender-card [data-layout="horizontal"] .pickup-day + .pickup-day { padding: 0 0 0 12px; border-width: 0 0 0 1px; border-style: solid; border-color: var(--divider-color, #8885); }
      @container (min-width: 300px) {
        abfallkalender-card [data-layout="auto"] .pickup-days { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
        abfallkalender-card [data-layout="auto"] .pickup-day + .pickup-day { padding-top: 0; border-top: 0; }
      }
      abfallkalender-card [data-layout="compact"] .pickup-day { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); gap: 8px; align-items: start; }
      abfallkalender-card [data-layout="compact"] .date-line { align-self: start; min-height: 44px; }
      abfallkalender-card [data-layout="compact"] .items { flex-direction: column; margin-top: 0; gap: 0; }
      abfallkalender-card [data-layout="compact"] .bin-button { flex-direction: row; justify-content: start; text-align: start; width: 100%; gap: 8px; }
      abfallkalender-card .date-line { display: flex; align-items: center; gap: 8px; color: var(--secondary-text-color); }
      abfallkalender-card .date { overflow-wrap: anywhere; }
      @container (max-width: 280px) {
        abfallkalender-card [data-layout="compact"] .pickup-day { grid-template-columns: minmax(0, 1fr); gap: 0; }
        abfallkalender-card [data-layout="compact"] .date-line { min-height: 28px; }
      }
      abfallkalender-card .pickup-icon { --mdc-icon-size: 20px; flex: none; }
      abfallkalender-card .pickup-icon.soon { color: var(--warning-color, #d99a00); }
      abfallkalender-card .items { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
      abfallkalender-card .item { max-width: 100%; }
      abfallkalender-card .item img { display: block; width: auto; height: 80px; object-fit: contain; }
      abfallkalender-card [data-layout="compact"] .item img { height: 27px; }
      abfallkalender-card .bin-button { display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 44px; min-height: 44px; max-width: 100%; justify-content: center; padding: 5px 8px; border: 0; border-radius: 8px; background: transparent; color: inherit; font: inherit; overflow-wrap: anywhere; cursor: pointer; }
      abfallkalender-card .bin-button:hover { background: var(--secondary-background-color, #8881); }
      abfallkalender-card .bin-button:focus-visible { outline: 2px solid var(--primary-color, currentColor); outline-offset: 2px; }
      abfallkalender-card .bin-check { white-space: nowrap; }
      abfallkalender-card .message, abfallkalender-card .ready-error { color: var(--secondary-text-color); }
      abfallkalender-card .message + .pickup-days { margin-top: 10px; }
    `;
    const body = document.createElement('div');
    body.className = 'body';
    body.dataset.layout = layout;
    if (this._config.show_title !== false) {
      const title = document.createElement('h2');
      title.className = 'title';
      title.textContent = this._config.title || text.periods[period];
      body.append(title);
    }

    const state = this._hass.states[this._config.entity];
    const { days, uncertain, unknown, fallback } = this._schedule(state, period, this._lastToday);
    if (!this._config.entity) body.append(this._message(text.selectSensor));
    else if (uncertain.length) {
      const formatter = new Intl.DateTimeFormat(cardLocale(this._hass), { day: 'numeric', month: 'numeric', timeZone: 'UTC' });
      const dates = uncertain.length === 1
        ? this._dateLabel(uncertain[0], this._lastToday)
        : new Intl.ListFormat(cardLocale(this._hass)).format(
          uncertain.map((date) => formatter.format(new Date(`${date}T00:00:00Z`))),
        );
      body.append(this._message(text.uncertainDays(dates), 'uncertain'));
    } else if (unknown) body.append(this._message(text.unknownSchedule, 'uncertain'));
    else if (fallback) body.append(this._message(text.outsideWeek, 'outside-week'));
    else if (!days.length) body.append(this._message(text.emptyPeriod, 'empty'));

    const visibleDays = fallback ? [...days, fallback] : days;
    const compact = layout === 'compact';
    const dayHeights = visibleDays.map((day) => {
      const count = this._config.show_name === false && this._config.show_image === false ? 0 : day.abholungen?.length || 0;
      if (compact) return Math.max(44, count * 44);
      const rowHeight = this._config.show_image === false ? 52 : 112;
      return 32 + Math.ceil(count / (layout === 'horizontal' && visibleDays.length > 1 ? 1 : 3)) * rowHeight;
    });
    if (visibleDays.length) {
      const groups = document.createElement('div');
      groups.className = 'pickup-days';
      groups.append(...visibleDays.map((day) => this._renderDay(day, text)));
      body.append(groups);
    }
    const pickupsHeight = layout === 'horizontal'
      ? Math.max(0, ...dayHeights)
      : dayHeights.reduce((height, day) => height + day + 12, 0);
    this._cardSize = Math.ceil((36 + pickupsHeight + (this._config.show_title !== false ? 32 : 0)
      + (body.querySelector('.message') ? 30 : 0)) / 50);
    card.append(style, body);
    this.replaceChildren(card);
    if (focused) {
      Array.from(card.querySelectorAll('.bin-button')).find((button) => button.value === focused)?.focus();
    }
  }

  _renderBin(pickup, date, text) {
    const showName = this._config.show_name !== false;
    const showImage = this._config.show_image !== false && typeof pickup.bild === 'string'
      && /^\/abfallkalender\/graphics\/small_[a-z_]+\.png$/.test(pickup.bild);
    if (!showName && !showImage) return null;

    const name = pickup.name || text.bin;
    const ready = pickup.bereit === true;
    const entityId = this._config.entity;
    const item = document.createElement('div');
    item.className = 'item';
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'bin-button';
    button.value = JSON.stringify([entityId, date, name]);
    button.setAttribute('aria-label', ready ? text.clearReady(name) : text.markReady(name));
    button.setAttribute('aria-pressed', String(ready));
    button.title = text.toggleReady;
    const label = document.createElement('span');
    if (showName) label.append(document.createTextNode(name));
    const check = document.createElement('span');
    check.className = 'bin-check';
    check.textContent = showName ? '\u00a0✅' : '✅';
    check.setAttribute('aria-hidden', 'true');
    check.style.visibility = ready ? 'visible' : 'hidden';
    label.append(check);

    if (showImage) {
      const image = document.createElement('img');
      image.src = pickup.bild;
      image.alt = '';
      button.append(image);
    }
    button.append(label);
    item.append(button);

    let pending = false;
    const error = document.createElement('span');
    error.className = 'ready-error';
    error.setAttribute('role', 'status');
    error.hidden = true;
    item.append(error);
    button.addEventListener('click', async () => {
      if (pending) return;
      error.hidden = true;
      pending = true;
      button.setAttribute('aria-busy', 'true');
      try {
        await this._hass.callWS({
          type: 'abfallkalender/set_bin_ready',
          entity_id: entityId,
          date,
          name: pickup.name,
          ready: !ready,
        });
      } catch (_) {
        error.hidden = false;
        error.textContent = text.readyError;
      } finally {
        pending = false;
        button.setAttribute('aria-busy', 'false');
      }
    });
    return item;
  }
}

class AbfallkalenderCardEditor extends HTMLElement {
  setConfig(config) { this._config = { ...config }; this._render(); }
  set hass(hass) { this._hass = hass; this._render(); }

  _update(key, value) {
    if (this._config[key] === value) return;
    this._config = { ...this._config, [key]: value };
    this._sync();
    this.dispatchEvent(new CustomEvent('config-changed', {
      detail: { config: this._config }, bubbles: true, composed: true,
    }));
  }

  _sync() {
    const text = cardText(this._hass);
    this._picker.hass = this._hass;
    this._picker.value = this._config.entity || '';
    if (this._titleInput.value !== (this._config.title || '')) this._titleInput.value = this._config.title || '';
    const period = optionValue(this._config, 'period', text.periods, 'next');
    this._selects.period.value = period;
    this._selects.layout.value = optionValue(this._config, 'layout', text.layouts, 'auto');
    this._titleInput.placeholder = text.periods[period];
    for (const [key, input] of Object.entries(this._switches)) input.checked = this._config[key] !== false;
    this._fallbackInput.checked = this._config.show_next_if_empty === true;
    this._fallbackLabel.hidden = period !== 'week';
    this._fallbackInput.disabled = period !== 'week';
  }

  _select(key, caption, choices) {
    const label = document.createElement('label');
    label.className = 'card-editor-field';
    const select = document.createElement('select');
    select.name = key;
    for (const [value, name] of Object.entries(choices)) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = name;
      select.append(option);
    }
    select.addEventListener('change', () => this._update(key, select.value));
    this._selects[key] = select;
    label.append(document.createTextNode(caption), select);
    return label;
  }

  _checkbox(key, caption) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.name = key;
    input.addEventListener('change', () => this._update(key, input.checked));
    label.append(input, document.createTextNode(` ${caption}`));
    return { label, input };
  }

  _render() {
    if (!this._hass || !this._config) return;
    const locale = cardLocale(this._hass);
    if (this._picker && this._lastLocale === locale) {
      this._sync();
      return;
    }
    this._lastLocale = locale;
    const text = cardText(this._hass);
    const style = document.createElement('style');
    style.textContent = `
      abfallkalender-card-editor { display: grid; gap: 12px; }
      abfallkalender-card-editor .card-editor-field { display: grid; gap: 4px; min-width: 0; }
      abfallkalender-card-editor .card-editor-controls { display: grid; gap: 8px; }
      abfallkalender-card-editor input[type="text"], abfallkalender-card-editor select {
        box-sizing: border-box; width: 100%; min-height: 36px; border: 1px solid var(--divider-color);
        border-radius: 6px; padding: 6px 8px; font: inherit; color: var(--primary-text-color);
        background: var(--secondary-background-color, var(--card-background-color));
      }
      abfallkalender-card-editor input[type="checkbox"] { accent-color: var(--primary-color); }
    `;
    const picker = document.createElement('ha-entity-picker');
    picker.includeDomains = ['sensor'];
    picker.setAttribute('aria-label', text.sensorLabel);
    const pickerLabel = document.createElement('label');
    pickerLabel.className = 'card-editor-field';
    pickerLabel.append(document.createTextNode(text.sensorLabel), picker);
    picker.addEventListener('value-changed', (event) => {
      const value = event.detail.value || '';
      if (value !== (this._config.entity || '')) this._update('entity', value);
    });
    this._picker = picker;

    const titleLabel = document.createElement('label');
    titleLabel.className = 'card-editor-field';
    const titleInput = document.createElement('input');
    titleInput.type = 'text';
    titleInput.addEventListener('input', () => this._update('title', titleInput.value));
    this._titleInput = titleInput;
    titleLabel.append(document.createTextNode(text.titleLabel), titleInput);

    this._selects = {};
    const period = this._select('period', text.periodLabel, text.periods);
    const layout = this._select('layout', text.layoutLabel, text.layouts);
    const controls = document.createElement('div');
    controls.className = 'card-editor-controls';
    this._switches = {};
    for (const key of ['show_title', 'show_date', 'show_image', 'show_name']) {
      const { label, input } = this._checkbox(key, text[key]);
      this._switches[key] = input;
      controls.append(label);
    }
    const fallback = this._checkbox('show_next_if_empty', text.show_next_if_empty);
    this._fallbackLabel = fallback.label;
    this._fallbackInput = fallback.input;
    controls.append(fallback.label);

    this._sync();
    this.replaceChildren(style, pickerLabel, titleLabel, period, layout, controls);
  }
}

customElements.define('abfallkalender-card-editor', AbfallkalenderCardEditor);
customElements.define('abfallkalender-card', AbfallkalenderCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: 'abfallkalender-card',
  get name() { return cardText(document.querySelector('home-assistant')?.hass).pickerName; },
  get description() { return cardText(document.querySelector('home-assistant')?.hass).pickerDescription; },
  preview: true,
});
