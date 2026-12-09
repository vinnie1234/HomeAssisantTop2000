/*
 * Top 2000 card
 *
 * The NPO Radio 2 Top 2000: what is playing now, the whole chart (with search, filters and sorting) and
 * the statistics of a track: its position in every edition since 1999.
 *
 *   type: custom:top2000-card
 *   height: 560     # height of the list in px (optional)
 *
 * Data comes from the Top 2000 integration over a websocket subscription.
 */

const SUBSCRIBE = "top2000/subscribe";
const TRACK_HISTORY = "top2000/track_history";
const PAGE_SIZE = 100;

const FILTERS = [
  { id: "all", label: "Alles", test: () => true },
  { id: "new", label: "Nieuw", test: (track) => track.movement === "new" },
  { id: "risen", label: "Stijgers", test: (track) => track.movement === "risen" },
  { id: "fallen", label: "Dalers", test: (track) => track.movement === "fallen" },
];

// Missing changes (new entries) always go last
const byChange = (direction) => (a, b) =>
  (a.change === null) - (b.change === null) || direction * ((a.change ?? 0) - (b.change ?? 0)) || a.position - b.position;

const SORTS = [
  { id: "position", label: "Positie", compare: (a, b) => a.position - b.position },
  { id: "artist", label: "Artiest", compare: (a, b) => a.artist.localeCompare(b.artist, "nl") || a.position - b.position },
  { id: "title", label: "Titel", compare: (a, b) => a.title.localeCompare(b.title, "nl") || a.position - b.position },
  { id: "rise", label: "Grootste stijgers", compare: byChange(-1) },
  { id: "fall", label: "Grootste dalers", compare: byChange(1) },
];

const STYLE = `
  :host { display: block; color: var(--primary-text-color); }
  * { box-sizing: border-box; }
  ha-card { overflow: hidden; }
  button { font: inherit; color: inherit; }
  [hidden] { display: none !important; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  button:focus-visible, select:focus-visible, input:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }

  .head { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 10px; padding: 16px 16px 8px; }
  .head h2 { margin: 0; flex: 1; min-width: 0; font-size: 18px; font-weight: 600; }
  .pill { padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 700; background: var(--secondary-background-color); }
  .pill.live { background: #d32f2f; color: #fff; }

  .now { display: flex; align-items: center; gap: 14px; margin: 0 16px 8px; padding: 14px; border-radius: 12px;
    background: var(--secondary-background-color); }
  .now .cover { flex: none; width: 88px; height: 88px; border-radius: 8px; }
  .now-main { flex: 1; min-width: 0; }
  .eyebrow { display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 700; letter-spacing: .4px;
    text-transform: uppercase; color: var(--secondary-text-color); }
  .now-title { margin-top: 2px; font-size: 18px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
  .now-artist { color: var(--secondary-text-color); overflow-wrap: anywhere; }
  .now-position { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; margin-top: 8px; font-size: 14px; }
  .now-position .big { font-size: 22px; font-weight: 700; line-height: 1; }
  .muted { color: var(--secondary-text-color); }
  .progress { height: 4px; margin-top: 10px; border-radius: 2px; background: var(--divider-color); overflow: hidden; }
  .progress .bar { height: 100%; width: 0; background: var(--primary-color); transition: width .9s linear; }
  .times { display: flex; justify-content: space-between; margin-top: 3px; font-size: 12px; color: var(--secondary-text-color);
    font-variant-numeric: tabular-nums; }
  .now-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  .now.idle { display: block; }
  .now.idle .idle-text { font-weight: 600; }

  .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #d32f2f; animation: pulse 1.6s ease-in-out infinite; }
  @keyframes pulse { 50% { opacity: .35; } }
  .equalizer { display: inline-flex; align-items: flex-end; gap: 2px; width: 14px; height: 14px; }
  .equalizer i { flex: 1; background: var(--primary-color); animation: bounce 1s ease-in-out infinite; }
  .equalizer i:nth-child(2) { animation-delay: .2s; }
  .equalizer i:nth-child(3) { animation-delay: .4s; }
  @keyframes bounce { 0%, 100% { height: 30%; } 50% { height: 100%; } }
  @media (prefers-reduced-motion: reduce) {
    .live-dot, .equalizer i { animation: none; }
    .progress .bar { transition: none; }
  }

  .btn { display: inline-flex; align-items: center; gap: 6px; min-height: 36px; padding: 6px 14px; border-radius: 18px; cursor: pointer;
    border: 1px solid var(--divider-color); background: var(--card-background-color); font-size: 13px; font-weight: 600;
    text-decoration: none; color: var(--primary-text-color); --mdc-icon-size: 18px; }
  .btn:hover { border-color: var(--primary-color); color: var(--primary-color); }
  .btn.primary { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .btn.primary:hover { filter: brightness(1.08); color: var(--text-primary-color, #fff); }

  .tabs { display: flex; gap: 4px; padding: 0 16px; border-bottom: 1px solid var(--divider-color); }
  .tab { padding: 10px 14px; border: 0; border-bottom: 2px solid transparent; background: transparent; cursor: pointer;
    font-size: 14px; font-weight: 600; color: var(--secondary-text-color); }
  .tab:hover { color: var(--primary-text-color); }
  .tab[aria-selected="true"] { color: var(--primary-color); border-bottom-color: var(--primary-color); }

  .toolbar { display: flex; flex-direction: column; gap: 10px; padding: 12px 16px; border-bottom: 1px solid var(--divider-color); }
  .search { display: flex; align-items: center; gap: 8px; height: 42px; padding: 0 12px; border-radius: 21px;
    background: var(--secondary-background-color); border: 1px solid transparent; color: var(--secondary-text-color); }
  .search:focus-within { border-color: var(--primary-color); }
  .search input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font: inherit; font-size: 15px;
    color: var(--primary-text-color); }
  .search .clear { display: none; cursor: pointer; background: transparent; border: 0; padding: 0; color: inherit; --mdc-icon-size: 18px; }
  .search.has-value .clear { display: inline-flex; }
  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .chip { padding: 6px 12px; border-radius: 16px; cursor: pointer; border: 1px solid var(--divider-color); background: transparent;
    font-size: 13px; font-weight: 500; }
  .chip:hover { background: var(--secondary-background-color); }
  .chip[aria-pressed="true"] { border-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 14%, transparent);
    color: var(--primary-color); font-weight: 600; }
  .chip .count { margin-left: 4px; color: var(--secondary-text-color); font-weight: 400; }
  .sort { margin-left: auto; display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--secondary-text-color); }
  .sort select { padding: 6px 8px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color);
    color: var(--primary-text-color); font: inherit; font-size: 13px; }
  .summary { font-size: 12.5px; color: var(--secondary-text-color); }

  .body { max-height: var(--list-height, 560px); overflow-y: auto; }
  /* One track is shown in full: the page scrolls, not a box inside the card */
  .body.open { max-height: none; overflow-y: visible; }
  .row { display: flex; align-items: center; gap: 12px; width: 100%; padding: 8px 16px; border: 0; text-align: left;
    background: transparent; cursor: pointer; border-bottom: 1px solid var(--divider-color); }
  .row:hover { background: var(--secondary-background-color); }
  .row.playing { background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
  .row.static { cursor: default; }
  .row.static:hover { background: transparent; }
  .pos { flex: none; width: 46px; font-size: 15px; font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; }
  .time { flex: none; width: 46px; font-size: 13px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .cover { flex: none; position: relative; width: 40px; height: 40px; border-radius: 6px; overflow: hidden;
    background: var(--divider-color); }
  .cover img { display: block; width: 100%; height: 100%; object-fit: cover; }
  .cover img.broken { visibility: hidden; }
  .text { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .title { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .artist { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .move { flex: none; min-width: 52px; font-size: 13px; font-weight: 700; text-align: right; white-space: nowrap; }
  .move.up { color: #2e7d32; }
  .move.down { color: #d32f2f; }
  .move.new { color: #1976d2; }
  .move.same { color: var(--secondary-text-color); font-weight: 400; }
  .now-position .move, .detail-pos .move { min-width: 0; text-align: left; }
  .rows-end { padding: 12px 16px; text-align: center; font-size: 13px; color: var(--secondary-text-color); }

  .status { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 32px 16px; text-align: center;
    color: var(--secondary-text-color); }
  .status.error { color: var(--error-color, #d32f2f); }
  .spinner { width: 24px; height: 24px; border-radius: 50%; border: 3px solid var(--divider-color);
    border-top-color: var(--primary-color); animation: spin 1s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .spinner { animation-duration: 4s; } }

  .detail { padding: 8px 16px 20px; }
  .back { margin: 0 0 8px -8px; }
  .detail-head { display: flex; gap: 16px; align-items: flex-start; }
  .detail-head .cover { width: 112px; height: 112px; border-radius: 10px; }
  .detail-title { font-size: 20px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
  .detail-artist { color: var(--secondary-text-color); overflow-wrap: anywhere; }
  .detail-pos { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; margin-top: 10px; }
  .detail-pos .big { font-size: 28px; font-weight: 700; line-height: 1; }
  .detail-facts { margin-top: 8px; font-size: 13px; color: var(--secondary-text-color); display: flex; flex-direction: column; gap: 2px; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; margin-top: 18px; }
  .tile { padding: 10px 12px; border-radius: 10px; background: var(--secondary-background-color); }
  .tile .label { font-size: 12px; color: var(--secondary-text-color); }
  .tile .value { margin-top: 2px; font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .tile .sub { font-size: 12px; color: var(--secondary-text-color); }
  .chart-title { margin: 18px 0 4px; font-size: 13px; font-weight: 700; letter-spacing: .4px; text-transform: uppercase;
    color: var(--secondary-text-color); }
  .chart { display: block; max-width: 100%; }
  .chart .grid { stroke: var(--divider-color); stroke-width: 1; }
  .chart .axis { fill: var(--secondary-text-color); font-size: 11px; }
  .chart .line { fill: none; stroke: var(--primary-color); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
  .chart .point { fill: var(--primary-color); stroke: var(--card-background-color); stroke-width: 2; }
  .chart .point.latest { fill: var(--accent-color, #ff9800); }
  .chart .miss { fill: none; stroke: var(--secondary-text-color); stroke-width: 1; opacity: .6; }
  .chart-note { margin-top: 4px; font-size: 12px; color: var(--secondary-text-color); }
`;

const esc = (text) =>
  String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Only addresses on https are put in a src or href
const safeUrl = (url) => (typeof url === "string" && url.startsWith("https://") ? esc(url) : "");

const numbers = new Intl.NumberFormat("nl-NL");
const clock = new Intl.DateTimeFormat("nl-NL", { hour: "2-digit", minute: "2-digit" });
const dateAndClock = new Intl.DateTimeFormat("nl-NL", { weekday: "long", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });

const plural = (count, one, many) => `${numbers.format(count)} ${count === 1 ? one : many}`;

function formatDuration(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/** How a track moved since the previous edition: a symbol, with text for screen readers. */
function moveBadge(track) {
  const { movement, change } = track;
  if (movement === "new") return `<span class="move new">Nieuw</span>`;
  if (movement === "stale") return `<span class="move same"><span aria-hidden="true">=</span><span class="sr">Ongewijzigd</span></span>`;
  const places = plural(Math.abs(change), "plaats", "plaatsen");
  return movement === "risen"
    ? `<span class="move up"><span aria-hidden="true">▲ ${numbers.format(change)}</span><span class="sr">${places} gestegen</span></span>`
    : `<span class="move down"><span aria-hidden="true">▼ ${numbers.format(-change)}</span><span class="sr">${places} gedaald</span></span>`;
}

function cover(url) {
  const src = safeUrl(url);
  return `<span class="cover">${src ? `<img src="${src}" alt="" loading="lazy" decoding="async">` : ""}</span>`;
}

/** The smallest "round" axis maximum that holds the worst position. */
function axisMaximum(worst) {
  return [10, 25, 50, 100, 250, 500, 1000, 2000].find((max) => max >= worst) ?? worst;
}

/**
 * Position per edition as a line; a gap in the line is an edition the track was not in.
 * `width` is the width on screen in px, so the text keeps its size on a narrow card.
 */
function historyChart(years, latestYear, width) {
  const height = 240, left = 46, right = 14, top = 14, bottom = 30;
  const listed = years.filter((entry) => entry.position !== null);
  const max = axisMaximum(Math.max(...listed.map((entry) => entry.position)));
  const x = (index) => left + (years.length === 1 ? (width - left - right) / 2 : (index * (width - left - right)) / (years.length - 1));
  const y = (position) => top + ((position - 1) / Math.max(max - 1, 1)) * (height - top - bottom);

  const ticks = [...new Set([1, Math.round(max / 4), Math.round(max / 2), Math.round((max * 3) / 4), max])];
  const grid = ticks
    .map((tick) => `<line class="grid" x1="${left}" x2="${width - right}" y1="${y(tick)}" y2="${y(tick)}"/>` +
      `<text class="axis" x="${left - 8}" y="${y(tick) + 4}" text-anchor="end">${numbers.format(tick)}</text>`)
    .join("");

  const labelEvery = Math.ceil(years.length / Math.max(2, Math.floor((width - left - right) / 56)));
  // Counted from the newest edition, so that one is always labelled and no two labels end up on top of each other
  const labels = years
    .map((entry, index) => ((years.length - 1 - index) % labelEvery === 0)
      ? `<text class="axis" x="${x(index)}" y="${height - 8}" text-anchor="middle">${entry.year}</text>` : "")
    .join("");

  // Consecutive listed editions are joined by a line
  const runs = [];
  years.forEach((entry, index) => {
    if (entry.position === null) return;
    const point = `${x(index)},${y(entry.position)}`;
    if (index > 0 && years[index - 1].position !== null) runs[runs.length - 1].push(point);
    else runs.push([point]);
  });
  const lines = runs.filter((run) => run.length > 1).map((run) => `<polyline class="line" points="${run.join(" ")}"/>`).join("");

  const points = years
    .map((entry, index) => entry.position === null
      ? `<circle class="miss" cx="${x(index)}" cy="${height - bottom}" r="2.5"><title>${entry.year}: niet in de lijst</title></circle>`
      : `<circle class="point${entry.year === latestYear ? " latest" : ""}" cx="${x(index)}" cy="${y(entry.position)}" r="${entry.year === latestYear ? 6 : 4.5}">` +
        `<title>${entry.year}: positie ${numbers.format(entry.position)}</title></circle>`)
    .join("");

  const description = `Positie in de Top 2000 per jaar, van ${years[0].year} tot en met ${years[years.length - 1].year}`;
  return `<svg class="chart" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(description)}">` +
    `${grid}${labels}${lines}${points}</svg>`;
}

class Top2000Card extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._edition = null; // null: not received yet, or not available
    this._editionReceived = false;
    this._byPosition = new Map();
    this._now = { current: null, recent: [] };
    this._nowReceived = false;
    this._tab = "list";
    this._query = "";
    this._filter = "all";
    this._sort = "position";
    this._rows = [];
    this._shown = 0;
    this._selected = null;
    this._histories = new Map(); // position -> { status: "loading" | "error" | "ready", data }
    this._failed = false;
    // A cover that cannot be loaded leaves its grey square; load errors do not bubble, so listen while capturing
    this.shadowRoot.addEventListener("error", (event) => event.target.tagName === "IMG" && event.target.classList.add("broken"), true);
  }

  setConfig(config) {
    this._config = { height: 560, ...config };
    this.style.setProperty("--list-height", `${this._config.height}px`);
    this._build();
  }

  getCardSize() {
    return 10;
  }

  static getStubConfig() {
    return {};
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._subscribe();
  }

  connectedCallback() {
    if (this._hass && !this._unsubscribeFn) this._subscribe();
    this._timer = setInterval(() => this._tick(), 1000);
    // The chart is drawn at the width of the card, so it is drawn again when the card gets another width
    this._resizeObserver = new ResizeObserver(() => this._onResize());
    this._resizeObserver.observe(this);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._resizeObserver?.disconnect();
    this._unsubscribe();
  }

  /* ---------- data ---------- */

  async _subscribe() {
    if (this._subscribing || this._unsubscribeFn || !this.isConnected) return;
    this._subscribing = true;
    try {
      this._unsubscribeFn = await this._hass.connection.subscribeMessage((event) => this._onEvent(event), { type: SUBSCRIBE });
      this._failed = false;
    } catch (err) {
      this._failed = true;
      this._renderBody();
    } finally {
      this._subscribing = false;
    }
  }

  _unsubscribe() {
    if (this._unsubscribeFn) this._unsubscribeFn();
    this._unsubscribeFn = null;
  }

  _onEvent(event) {
    if (event.kind === "chart") this._onChart(event.edition);
    else if (event.kind === "now_playing") this._onNowPlaying(event);
  }

  _onChart(edition) {
    const previousYear = this._edition?.year;
    this._edition = edition;
    this._editionReceived = true;
    this._byPosition = new Map((edition?.tracks ?? []).map((track) => [track.position, track]));
    if (edition?.year !== previousYear) {
      // Another edition: the statistics and the open track are of the old one
      this._histories.clear();
      this._selected = null;
    }
    this._renderAll();
  }

  _onNowPlaying(event) {
    const previousKey = this._nowKey();
    this._now = { current: event.current, recent: event.recent };
    this._nowReceived = true;
    // The same track as before: leave the block alone, so that it is not read out again every refresh
    if (this._nowKey() !== previousKey) this._renderNow();
    if (this._tab === "recent" && this._selected === null) this._renderBody();
  }

  /** What the "now playing" block shows, so that it is only drawn again when that changes. */
  _nowKey() {
    if (!this._nowReceived) return "nothing yet";
    const current = this._isPlaying() ? this._now.current : null;
    if (current) return `${current.started}|${current.artist}|${current.title}|${current.position}`;
    return `idle|${this._now.recent[0]?.started}`; // the idle block names the track that played last
  }

  _isPlaying() {
    const current = this._now.current;
    return Boolean(current) && Date.now() < Date.parse(current.ended);
  }

  async _loadHistory(position) {
    this._histories.set(position, { status: "loading" });
    try {
      const data = await this._hass.connection.sendMessagePromise({ type: TRACK_HISTORY, position });
      this._histories.set(position, { status: "ready", data });
    } catch (err) {
      this._histories.set(position, { status: "error" });
    }
    if (this._selected === position) this._renderBody();
  }

  _visibleTracks() {
    const tracks = this._edition?.tracks ?? [];
    const filter = FILTERS.find((candidate) => candidate.id === this._filter);
    const sort = SORTS.find((candidate) => candidate.id === this._sort);
    const query = this._query.trim().toLowerCase();
    return tracks
      .filter((track) => filter.test(track))
      .filter((track) => !query || `${track.artist} ${track.title}`.toLowerCase().includes(query) || String(track.position) === query)
      .sort(sort.compare);
  }

  /* ---------- skeleton ---------- */

  _build() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="head"></div>
        <div class="now-slot"></div>
        <div class="tabs" role="tablist">
          <button class="tab" role="tab" data-tab="list" type="button">Lijst</button>
          <button class="tab" role="tab" data-tab="recent" type="button">Gedraaid</button>
        </div>
        <div class="toolbar">
          <label class="search">
            <ha-icon icon="mdi:magnify"></ha-icon>
            <input type="search" placeholder="Zoek op titel, artiest of positie" autocomplete="off" aria-label="Zoeken in de Top 2000" />
            <button class="clear" type="button" aria-label="Zoekopdracht wissen"><ha-icon icon="mdi:close-circle"></ha-icon></button>
          </label>
          <div class="controls">
            <span class="filters"></span>
            <label class="sort">Sorteren<select aria-label="Sorteren">${SORTS.map((sort) => `<option value="${sort.id}">${sort.label}</option>`).join("")}</select></label>
          </div>
          <div class="summary" aria-live="polite"></div>
        </div>
        <div class="body" role="tabpanel" tabindex="-1"></div>
      </ha-card>`;
    const root = this.shadowRoot;
    this._el = {
      head: root.querySelector(".head"),
      nowSlot: root.querySelector(".now-slot"),
      tabs: root.querySelector(".tabs"),
      toolbar: root.querySelector(".toolbar"),
      search: root.querySelector(".search"),
      input: root.querySelector(".search input"),
      filters: root.querySelector(".filters"),
      sort: root.querySelector(".sort select"),
      summary: root.querySelector(".summary"),
      body: root.querySelector(".body"),
    };
    this._listen();
    this._renderAll();
  }

  _listen() {
    this._el.tabs.addEventListener("click", (event) => {
      const tab = event.target.closest("[data-tab]");
      if (!tab) return;
      this._tab = tab.dataset.tab;
      this._selected = null;
      this._renderTabs();
      this._renderBody();
    });
    this._el.input.addEventListener("input", () => {
      this._query = this._el.input.value;
      this._renderBody({ toTop: true });
    });
    this._el.search.querySelector(".clear").addEventListener("click", () => {
      this._el.input.value = "";
      this._query = "";
      this._el.input.focus();
      this._renderBody({ toTop: true });
    });
    this._el.filters.addEventListener("click", (event) => {
      const chip = event.target.closest("[data-filter]");
      if (!chip) return;
      this._filter = chip.dataset.filter;
      this._renderBody({ toTop: true });
    });
    this._el.sort.addEventListener("change", () => {
      this._sort = this._el.sort.value;
      this._renderBody({ toTop: true });
    });
    this._el.body.addEventListener("click", (event) => this._onBodyClick(event));
    this._el.body.addEventListener("scroll", () => this._showMoreRows());
    this._el.nowSlot.addEventListener("click", (event) => {
      const open = event.target.closest("[data-open]");
      if (open) this._openTrack(Number(open.dataset.open));
    });
  }

  _onBodyClick(event) {
    if (event.target.closest(".back")) return this._closeTrack();
    if (event.target.closest(".retry")) return this._retryHistory();
    if (event.target.closest(".reset")) return this._resetSearch();
    const row = event.target.closest("[data-position]");
    if (row) this._openTrack(Number(row.dataset.position));
  }

  _openTrack(position) {
    if (!this._byPosition.has(position)) return;
    // Remember the place in the list, so that "Terug" brings the user back to it
    this._listView = this._selected === null && this._tab === "list" ? { top: this._el.body.scrollTop, shown: this._shown } : null;
    this._selected = position;
    this._renderBody({ toTop: true });
  }

  _closeTrack() {
    const view = this._listView;
    this._selected = null;
    this._listView = null;
    this._renderBody({ shown: view?.shown });
    if (view && this._tab === "list") this._el.body.scrollTop = view.top;
  }

  _retryHistory() {
    this._histories.delete(this._selected);
    this._renderBody();
  }

  _resetSearch() {
    this._query = "";
    this._filter = "all";
    this._el.input.value = "";
    this._renderBody({ toTop: true });
  }

  /* ---------- rendering ---------- */

  _renderAll() {
    this._renderHead();
    this._renderNow();
    this._renderTabs();
    this._renderBody();
  }

  _renderHead() {
    const edition = this._edition;
    const live = edition?.active ? `<span class="pill live">Live</span>` : "";
    const year = edition ? `<span class="pill">${edition.year}</span>` : "";
    this._el.head.innerHTML = `<h2>NPO Radio 2 Top 2000</h2>${year}${live}`;
  }

  _renderTabs() {
    for (const tab of this._el.tabs.querySelectorAll("[data-tab]")) {
      tab.setAttribute("aria-selected", String(tab.dataset.tab === this._tab));
    }
  }

  _renderNow() {
    const slot = this._el.nowSlot;
    if (!this._nowReceived) {
      slot.innerHTML = "";
      return;
    }
    this._ended = !this._isPlaying();
    slot.innerHTML = this._ended ? this._idleHtml() : this._playingHtml();
    this._tick();
    this._markPlaying();
  }

  _positionHtml(position) {
    const track = position === null ? null : this._byPosition.get(position);
    if (!this._edition) return "";
    if (!track) return `<div class="now-position muted">Niet in de Top 2000 van ${this._edition.year}</div>`;
    const previous = track.previous === null ? "Nieuw in de lijst" : `Vorig jaar #${numbers.format(track.previous)}`;
    return `<div class="now-position">
        <span class="big">#${numbers.format(track.position)}</span>${moveBadge(track)}
        <span class="muted">${previous}</span>
      </div>`;
  }

  _playingHtml() {
    const current = this._now.current;
    const track = current.position === null ? null : this._byPosition.get(current.position);
    const spotify = safeUrl(current.spotify);
    return `<div class="now" aria-live="polite">
        ${cover(current.image)}
        <div class="now-main">
          <div class="eyebrow"><span class="live-dot" aria-hidden="true"></span>Nu op Radio 2</div>
          <div class="now-title">${esc(current.title)}</div>
          <div class="now-artist">${esc(current.artist)}</div>
          ${this._positionHtml(current.position)}
          <div class="progress" aria-hidden="true"><div class="bar"></div></div>
          <div class="times" aria-hidden="true"><span class="elapsed">0:00</span><span class="total">0:00</span></div>
          <div class="now-actions">
            ${track ? `<button class="btn primary" type="button" data-open="${track.position}">Statistieken</button>` : ""}
            ${spotify ? `<a class="btn" href="${spotify}" target="_blank" rel="noopener noreferrer"><ha-icon icon="mdi:open-in-new"></ha-icon>Spotify</a>` : ""}
          </div>
        </div>
      </div>`;
  }

  _idleHtml() {
    const last = this._now.recent[0];
    const lastText = last ? `Laatst gedraaid: ${esc(last.artist)} - ${esc(last.title)} (${clock.format(new Date(last.started))})` : "";
    return `<div class="now idle">
        <div class="eyebrow">Nu op Radio 2</div>
        <div class="idle-text">Er draait nu geen nummer</div>
        <div class="muted">${lastText}</div>
      </div>`;
  }

  _tick() {
    const current = this._now.current;
    if (!current) return;
    if (!this._isPlaying()) {
      if (!this._ended) this._renderNow(); // the track just ended: show that nothing plays
      return;
    }
    const start = Date.parse(current.started);
    const end = Date.parse(current.ended);
    const elapsed = Math.min(Date.now(), end) - start;
    const bar = this._el.nowSlot.querySelector(".bar");
    if (!bar) return;
    bar.style.width = `${Math.min(100, Math.max(0, (elapsed / (end - start)) * 100))}%`;
    this._el.nowSlot.querySelector(".elapsed").textContent = formatDuration(elapsed / 1000);
    this._el.nowSlot.querySelector(".total").textContent = formatDuration((end - start) / 1000);
  }

  _renderToolbar() {
    const showToolbar = this._tab === "list" && this._selected === null && Boolean(this._edition);
    this._el.toolbar.hidden = !showToolbar;
    if (!showToolbar) return;
    const tracks = this._edition.tracks;
    this._el.filters.innerHTML = FILTERS.map(
      (filter) => `<button class="chip" type="button" data-filter="${filter.id}" aria-pressed="${filter.id === this._filter}">${filter.label}` +
        `<span class="count">${numbers.format(tracks.filter(filter.test).length)}</span></button>`,
    ).join(" ");
    this._el.sort.value = this._sort;
    this._el.search.classList.toggle("has-value", this._query !== "");
  }

  _renderBody({ toTop = false, shown = PAGE_SIZE } = {}) {
    this._renderToolbar();
    const body = this._el.body;
    body.classList.toggle("open", this._selected !== null);
    if (this._failed) body.innerHTML = this._statusHtml("De Top 2000 is niet geladen. Is de integratie toegevoegd?", "error");
    else if (!this._editionReceived) body.innerHTML = this._statusHtml("De lijst wordt geladen…", "loading");
    else if (!this._edition) body.innerHTML = this._statusHtml("De Top 2000 is nog niet beschikbaar.");
    else if (this._selected !== null) body.innerHTML = this._detailHtml(this._byPosition.get(this._selected));
    else if (this._tab === "recent") body.innerHTML = this._recentHtml();
    else this._renderList(shown);
    if (toTop) body.scrollTop = 0;
    if (this._selected !== null) this._ensureHistory();
  }

  _statusHtml(text, kind = "") {
    const spinner = kind === "loading" ? `<span class="spinner" role="progressbar" aria-label="Laden"></span>` : "";
    const role = kind === "error" ? ` role="alert"` : ""; // a screen reader announces a failure, not only the sighted
    return `<div class="status ${kind === "error" ? "error" : ""}"${role}>${spinner}<span>${esc(text)}</span></div>`;
  }

  /* ---------- the list ---------- */

  _rowHtml(track) {
    const playing = this._isPlaying() && this._now.current.position === track.position;
    const equalizer = playing ? `<span class="equalizer" role="img" aria-label="Speelt nu"><i></i><i></i><i></i></span>` : "";
    return `<button class="row${playing ? " playing" : ""}" type="button" data-position="${track.position}">
        <span class="pos">${numbers.format(track.position)}</span>
        ${cover(track.cover)}
        <span class="text"><span class="title">${esc(track.title)}</span><span class="artist">${esc(track.artist)}</span></span>
        ${equalizer}${moveBadge(track)}
      </button>`;
  }

  _renderList(shown) {
    const total = this._edition.tracks.length;
    this._rows = this._visibleTracks();
    this._shown = Math.min(shown, this._rows.length);
    this._el.summary.textContent =
      this._rows.length === total ? `${numbers.format(total)} nummers` : `${numbers.format(this._rows.length)} van ${numbers.format(total)} nummers`;
    if (!this._rows.length) {
      this._el.body.innerHTML = `<div class="status"><span>Geen nummers gevonden.</span><button class="btn reset" type="button">Zoekopdracht en filter wissen</button></div>`;
      return;
    }
    this._el.body.innerHTML = `<div class="rows">${this._rows.slice(0, this._shown).map((track) => this._rowHtml(track)).join("")}</div>`;
  }

  /** The list is drawn in pages: the next page is added when the end comes near. */
  _showMoreRows() {
    const body = this._el.body;
    if (this._selected !== null || this._tab !== "list" || this._shown >= this._rows.length) return;
    if (body.scrollTop + body.clientHeight < body.scrollHeight - 300) return;
    const next = this._rows.slice(this._shown, this._shown + PAGE_SIZE);
    this._shown += next.length;
    body.querySelector(".rows").insertAdjacentHTML("beforeend", next.map((track) => this._rowHtml(track)).join(""));
  }

  /** What plays changes without the list being drawn again: move the marker. */
  _markPlaying() {
    for (const row of this._el.body.querySelectorAll(".row.playing")) {
      row.classList.remove("playing");
      row.querySelector(".equalizer")?.remove();
    }
    const position = this._isPlaying() ? this._now.current.position : null;
    const row = position === null ? null : this._el.body.querySelector(`.row[data-position="${position}"]`);
    if (!row) return;
    row.classList.add("playing");
    row.querySelector(".move").insertAdjacentHTML("beforebegin", `<span class="equalizer" role="img" aria-label="Speelt nu"><i></i><i></i><i></i></span>`);
  }

  /* ---------- recently played ---------- */

  _recentHtml() {
    if (!this._nowReceived) return this._statusHtml("Gedraaide nummers worden geladen…", "loading");
    const recent = this._now.recent;
    if (!recent.length) return this._statusHtml("Er zijn geen gedraaide nummers bekend.");
    const rows = recent.map((played) => {
      const track = played.position === null ? null : this._byPosition.get(played.position);
      const inner = `<span class="time">${clock.format(new Date(played.started))}</span>
          ${cover(played.image)}
          <span class="text"><span class="title">${esc(played.title)}</span><span class="artist">${esc(played.artist)}</span></span>
          ${track ? `<span class="pos">#${numbers.format(track.position)}</span>${moveBadge(track)}` : `<span class="move same">Niet in de lijst</span>`}`;
      return track
        ? `<button class="row" type="button" data-position="${track.position}">${inner}</button>`
        : `<div class="row static">${inner}</div>`;
    });
    return `<div class="rows">${rows.join("")}</div>`;
  }

  /* ---------- one track ---------- */

  _ensureHistory() {
    if (!this._histories.has(this._selected)) this._loadHistory(this._selected);
  }

  _factsHtml(track, history) {
    const facts = [];
    facts.push(track.previous === null ? "Nieuw in de lijst" : `Vorig jaar #${numbers.format(track.previous)}`);
    if (history?.status === "ready" && history.data.release_year) facts.push(`Uitgebracht in ${history.data.release_year}`);
    if (track.broadcast) {
      const when = new Date(track.broadcast);
      facts.push(`${when > new Date() ? "Wordt gedraaid op" : "Gedraaid op"} ${dateAndClock.format(when)}`);
    }
    return facts.map((fact) => `<span>${esc(fact)}</span>`).join("");
  }

  _detailHtml(track) {
    const history = this._histories.get(track.position);
    return `<div class="detail">
        <button class="btn back" type="button"><ha-icon icon="mdi:arrow-left"></ha-icon>Terug</button>
        <div class="detail-head">
          ${cover(track.cover)}
          <div>
            <div class="detail-title">${esc(track.title)}</div>
            <div class="detail-artist">${esc(track.artist)}</div>
            <div class="detail-pos"><span class="big">#${numbers.format(track.position)}</span>${moveBadge(track)}</div>
            <div class="detail-facts">${this._factsHtml(track, history)}</div>
          </div>
        </div>
        ${this._historyHtml(history)}
      </div>`;
  }

  /** The width the chart is drawn at: the card without the padding of the detail view. */
  _chartWidth() {
    this._drawnWidth = Math.max(280, (this._el.body.clientWidth || 320) - 32);
    return this._drawnWidth;
  }

  _onResize() {
    const showsChart = this._selected !== null && this._histories.get(this._selected)?.status === "ready";
    if (showsChart && Math.max(280, this._el.body.clientWidth - 32) !== this._drawnWidth) this._renderBody();
  }

  _historyHtml(history) {
    if (!history || history.status === "loading") return this._statusHtml("Statistieken worden geladen…", "loading");
    if (history.status === "error") {
      return `<div class="status error" role="alert"><span>De statistieken konden niet worden geladen.</span><button class="btn retry" type="button">Opnieuw proberen</button></div>`;
    }
    const { years, summary } = history.data;
    if (!years.length || !summary.appearances) return this._statusHtml("Er zijn geen statistieken van dit nummer.");
    const edition = this._edition;
    const tile = (label, value, sub = "") =>
      `<div class="tile"><div class="label">${label}</div><div class="value">${value}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;
    return `<div class="tiles">
        ${tile("In de lijst", `${summary.appearances}<span class="muted"> / ${summary.editions}</span>`, "edities")}
        ${tile("Hoogste notering", `#${numbers.format(summary.best.position)}`, String(summary.best.year))}
        ${tile("Laagste notering", `#${numbers.format(summary.worst.position)}`, String(summary.worst.year))}
        ${tile("Gemiddeld", `#${numbers.format(summary.average_position)}`, "als hij erin staat")}
        ${tile("Eerste keer", String(summary.first_year))}
      </div>
      <div class="chart-title">Positie per editie</div>
      ${historyChart(years, edition.year, this._chartWidth())}
      <div class="chart-note">Hoger in de grafiek is een hogere positie. Een open cirkeltje onderaan: dat jaar stond het nummer niet in de lijst.</div>`;
  }
}

customElements.define("top2000-card", Top2000Card);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "top2000-card",
  name: "Top 2000",
  description: "De NPO Radio 2 Top 2000: wat er nu draait, de hele lijst en de statistieken per nummer.",
  preview: false,
  documentationURL: "https://github.com/vinnie1234/HomeAssisantTop2000",
});
