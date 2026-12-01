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
    this._hass = hass;
    if (!this._rendered || previous !== hass.states[this._config?.entity]) this._render();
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
    const prefix = value === today ? 'Heute' : tomorrow && value === tomorrow.toISOString().slice(0, 10)
      ? 'Morgen' : new Intl.DateTimeFormat('de-DE', { weekday: 'long', timeZone: 'UTC' }).format(date);
    return `${prefix}, ${day}.${month}.${year}`;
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
    this._rendered = true;
    this._lastToday = this._today();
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
      .item img { width: auto; height: 80px; object-fit: contain; }
      .message { color: var(--secondary-text-color); margin-top: 12px; }
    `;
    const body = document.createElement('div');
    body.className = 'body';
    if (this._config.show_title !== false) {
      const title = document.createElement('div');
      title.className = 'title';
      title.textContent = this._config.title || 'Nächste Abholung';
      body.append(title);
    }
    const state = this._hass.states[this._config.entity];
    if (!state || ['unknown', 'unavailable'].includes(state.state)) {
      const message = document.createElement('div');
      message.className = 'message';
      message.textContent = !this._config.entity ? 'Bitte den Gesamtsensor auswählen.' : 'Keine sichere Aussage möglich. Bitte Kalenderdaten prüfen.';
      body.append(message);
    } else {
      const dateLine = document.createElement('div');
      dateLine.className = 'date-line';
      const icon = document.createElement('ha-icon');
      const soon = this._isSoon(state.state);
      icon.className = soon ? 'pickup-icon soon' : 'pickup-icon';
      icon.setAttribute('icon', soon ? 'mdi:calendar-alert' : 'mdi:calendar');
      icon.setAttribute('aria-label', soon ? 'Abholung heute oder morgen' : 'Abholtermin');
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
        message.textContent = 'Keine Tonneninformationen verfügbar.';
        body.append(message);
      }
      for (const pickup of pickups) {
        if (this._config.show_image === false && this._config.show_name === false) break;
        const item = document.createElement('div');
        item.className = 'item';
        if (this._config.show_image !== false && typeof pickup.bild === 'string' && /^\/abfallkalender\/graphics\/small_[a-z_]+\.png$/.test(pickup.bild)) {
          const image = document.createElement('img');
          image.src = pickup.bild;
          image.alt = '';
          item.append(image);
        }
        if (this._config.show_name !== false) {
          const name = document.createElement('span');
          name.textContent = pickup.name || 'Tonne';
          item.append(name);
        }
        items.append(item);
      }
      body.append(items);
    }
    card.append(style, body);
    this.append(card);
  }
}

class AbfallkalenderCardEditor extends HTMLElement {
  setConfig(config) { this._config = { ...config }; this._render(); }
  set hass(hass) { this._hass = hass; this._render(); }

  _render() {
    if (!this._hass || !this._config) return;
    if (this._picker) {
      this._picker.hass = this._hass;
      this._picker.value = this._config.entity || '';
      if (this._titleInput.value !== (this._config.title || '')) this._titleInput.value = this._config.title || '';
      for (const [key, input] of Object.entries(this._switches)) input.checked = this._config[key] !== false;
      return;
    }
    const label = document.createElement('label');
    label.textContent = 'Gesamtsensor für die nächste Abholung';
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
    titleLabel.textContent = 'Kartentitel';
    const titleInput = document.createElement('input');
    titleInput.type = 'text';
    titleInput.placeholder = 'Nächste Abholung';
    titleInput.value = this._config.title || '';
    titleInput.addEventListener('input', () => {
      this._config = { ...this._config, title: titleInput.value };
      this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true }));
    });
    this._titleInput = titleInput;
    titleLabel.append(titleInput);
    this.append(titleLabel);
    this._switches = {};
    for (const [key, text] of [['show_title', 'Titel anzeigen'], ['show_date', 'Datum anzeigen'], ['show_image', 'Grafik anzeigen'], ['show_name', 'Name anzeigen']]) {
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
      option.append(input, document.createTextNode(` ${text}`));
      this.append(option);
    }
  }
}

customElements.define('abfallkalender-card-editor', AbfallkalenderCardEditor);
customElements.define('abfallkalender-card', AbfallkalenderCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'abfallkalender-card', name: 'Abfallkalender – nächste Abholung', description: 'Zeigt die nächsten Tonnen mit ihren Grafiken.', preview: true });
