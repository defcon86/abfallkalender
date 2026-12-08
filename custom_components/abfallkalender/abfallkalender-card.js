const CARD_TEXT = {
  de: {
    pickerName: 'Abfallkalender – nächste Abholung',
    pickerDescription: 'Zeigt die nächsten Tonnen mit ihren Grafiken.',
    title: 'Nächste Abholung',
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
    pickerName: 'Abfallkalender – next collection',
    pickerDescription: 'Shows the bins due for the next collection.',
    title: 'Next collection',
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
    this._hass = hass;
    if (!this._rendered || previous !== hass.states[this._config?.entity] || previousLocale !== cardLocale(hass)) this._render();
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
      const parts = new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
      const value = (type) => parts.find((part) => part.type === type).value;
      return `${value('year')}-${value('month')}-${value('day')}`;
    } catch (_) {
      return null;
    }
  }

  _dateLabel(value) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (!match) return value;
    const [, year, month, day] = match;
    const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)));
    if (date.toISOString().slice(0, 10) !== value) return value;
    const today = this._today();
    const tomorrow = today ? new Date(`${today}T00:00:00Z`) : null;
    if (tomorrow) tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
    const locale = cardLocale(this._hass);
    const text = cardText(this._hass);
    const prefix = value === today ? text.today : tomorrow && value === tomorrow.toISOString().slice(0, 10)
      ? text.tomorrow : new Intl.DateTimeFormat(locale, { weekday: 'long', timeZone: 'UTC' }).format(date);
    const formattedDate = new Intl.DateTimeFormat(locale, {
      year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'UTC',
    }).format(date);
    return `${prefix}, ${formattedDate}`;
  }

  _isSoon(value) {
    const today = this._today();
    if (!today || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const tomorrow = new Date(`${today}T00:00:00Z`);
    tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
    return value === today || value === tomorrow.toISOString().slice(0, 10);
  }

  getCardSize() { return 3; }
  getGridOptions() { return { columns: 6, min_columns: 3, rows: 'auto' }; }

  _render() {
    if (!this._config || !this._hass) return;
    const text = cardText(this._hass);
    this._rendered = true;
    this._lastToday = this._today();
    const focused = this.querySelector('.bin-button:focus')?.value;
    this.replaceChildren();
    const card = document.createElement('ha-card');
    const style = document.createElement('style');
    style.textContent = `
      .body { padding: 18px; }
      .title { font-size: 1.15em; font-weight: 600; }
      .date { margin: 8px 0 12px; color: var(--secondary-text-color); }
      .date-line { display: flex; align-items: center; gap: 8px; margin: 8px 0 12px; }
      .date-line .date { margin: 0; }
      .pickup-icon { color: var(--secondary-text-color); }
      .pickup-icon.soon { color: #d99a00; }
      .items { display: flex; flex-wrap: wrap; gap: 16px; }
      .item { display: flex; flex-direction: column; align-items: center; gap: 4px; max-width: 130px; text-align: center; overflow-wrap: anywhere; }
      .item img { display: block; width: auto; height: 80px; object-fit: contain; }
      .bin-button { max-width: 100%; padding: 0; border: 0; border-radius: 4px; background: transparent; color: inherit; font: inherit; overflow-wrap: inherit; cursor: pointer; }
      .bin-button:focus-visible { outline: 2px solid var(--primary-color, currentColor); outline-offset: 3px; }
      .bin-check { white-space: nowrap; }
      .message { color: var(--secondary-text-color); margin-top: 12px; }
    `;
    const body = document.createElement('div');
    body.className = 'body';
    if (this._config.show_title !== false) {
      const title = document.createElement('div');
      title.className = 'title';
      title.textContent = this._config.title || text.title;
      body.append(title);
    }
    const state = this._hass.states[this._config.entity];
    if (!state || ['unknown', 'unavailable'].includes(state.state)) {
      const message = document.createElement('div');
      message.className = 'message';
      message.textContent = !this._config.entity ? text.selectSensor : text.unknownSchedule;
      body.append(message);
    } else {
      const dateLine = document.createElement('div');
      dateLine.className = 'date-line';
      const icon = document.createElement('ha-icon');
      const soon = this._isSoon(state.state);
      icon.className = soon ? 'pickup-icon soon' : 'pickup-icon';
      icon.setAttribute('icon', soon ? 'mdi:calendar-alert' : 'mdi:calendar');
      icon.setAttribute('aria-label', soon ? text.pickupSoon : text.pickupDate);
      dateLine.append(icon);
      if (this._config.show_date !== false) {
        const date = document.createElement('div');
        date.className = 'date';
        date.textContent = this._dateLabel(state.state);
        dateLine.append(date);
      }
      body.append(dateLine);
      const items = document.createElement('div');
      items.className = 'items';
      const pickups = Array.isArray(state.attributes.abholungen) ? state.attributes.abholungen : [];
      if (!pickups.length) {
        const message = document.createElement('div');
        message.className = 'message';
        message.textContent = text.noBins;
        body.append(message);
      }
      for (const pickup of pickups) {
        const item = this._renderBin(pickup, state.state, text);
        if (item) items.append(item);
      }
      body.append(items);
    }
    card.append(style, body);
    this.append(card);
    if (focused) {
      requestAnimationFrame(() => {
        Array.from(card.querySelectorAll('.bin-button')).find((button) => button.value === focused)?.focus();
      });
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
      item.append(button, label);
    } else {
      button.append(label);
      item.append(button);
    }

    let pending = false;
    const error = document.createElement('span');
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

  _render() {
    if (!this._hass || !this._config) return;
    const locale = cardLocale(this._hass);
    if (this._picker && this._lastLocale === locale) {
      this._picker.hass = this._hass;
      this._picker.value = this._config.entity || '';
      if (this._titleInput.value !== (this._config.title || '')) this._titleInput.value = this._config.title || '';
      for (const [key, input] of Object.entries(this._switches)) input.checked = this._config[key] !== false;
      return;
    }
    this._lastLocale = locale;
    this.replaceChildren();
    const text = cardText(this._hass);
    const label = document.createElement('label');
    label.textContent = text.sensorLabel;
    const picker = document.createElement('ha-entity-picker');
    picker.hass = this._hass;
    picker.includeDomains = ['sensor'];
    picker.value = this._config.entity || '';
    picker.addEventListener('value-changed', (event) => {
      const value = event.detail.value || '';
      if (value === (this._config.entity || '')) return;
      this._config = { ...this._config, entity: value };
      this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
    });
    this._picker = picker;
    this.append(label, picker);
    const titleLabel = document.createElement('label');
    titleLabel.style.display = 'block';
    titleLabel.textContent = text.titleLabel;
    const titleInput = document.createElement('input');
    titleInput.type = 'text';
    titleInput.placeholder = text.title;
    titleInput.value = this._config.title || '';
    titleInput.addEventListener('input', () => {
      this._config = { ...this._config, title: titleInput.value };
      this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
    });
    this._titleInput = titleInput;
    titleLabel.append(titleInput);
    this.append(titleLabel);
    this._switches = {};
    for (const key of ['show_title', 'show_date', 'show_image', 'show_name']) {
      const option = document.createElement('label');
      option.style.display = 'block';
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.checked = this._config[key] !== false;
      input.addEventListener('change', () => {
        this._config = { ...this._config, [key]: input.checked };
        this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this._switches[key] = input;
      option.append(input, document.createTextNode(` ${text[key]}`));
      this.append(option);
    }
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
