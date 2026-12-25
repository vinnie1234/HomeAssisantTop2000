/*
 * Top 2000 card
 *
 * The NPO Radio 2 Top 2000: what is playing now, the whole chart (with search, filters and sorting) and
 * the statistics of a track: its position in every edition since 1999. The tracks a person voted for can be
 * marked, and are collected on their own tab. The tracks of the previous chart that are not in this one any
 * more ("Uit de lijst") have their own tab too, with how they did in the previous chart.
 *
 *   type: custom:top2000-card
 *   height: 560     # height of the list in px (optional)
 *
 * Data comes from the Top 2000 integration over a websocket subscription.
 */

const SUBSCRIBE = "top2000/subscribe";
const TRACK_HISTORY = "top2000/track_history";
const ADD_VOTE = "top2000/add_vote";
const REMOVE_VOTE = "top2000/remove_vote";
const PAGE_SIZE = 100;

const VOTE_ERRORS = {
  unknown_person: "Deze persoon bestaat niet (meer) in Home Assistant.",
  not_found: "Dit nummer staat niet in de lijst, er kan niet op gestemd zijn.",
};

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

  .body { position: relative; max-height: var(--list-height, 560px); overflow-y: auto; }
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
  .note { margin: 0; padding: 10px 16px; border-bottom: 1px solid var(--divider-color); font-size: 13px; color: var(--secondary-text-color); }
  .out-note { margin-top: 16px; padding: 12px; border-radius: 10px; background: var(--secondary-background-color);
    font-size: 13px; color: var(--secondary-text-color); }

  .avatar { position: relative; flex: none; display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px;
    border-radius: 50%; overflow: hidden; border: 1px solid var(--divider-color); background: var(--secondary-background-color);
    color: var(--primary-text-color); font-size: 11px; font-weight: 700; text-transform: uppercase; }
  .avatar img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .avatar img.broken { visibility: hidden; }
  .voters { flex: none; display: flex; align-items: center; gap: 4px; color: var(--primary-color); font-size: 13px; }
  .voters .avatar + .avatar { margin-left: -8px; }
  .voters .more { margin-left: 2px; font-size: 12px; font-weight: 700; }
  .now-votes { margin-top: 6px; font-size: 14px; font-weight: 600; color: var(--primary-color); }

  .person-head { display: flex; align-items: center; gap: 10px; margin: 0; padding: 14px 16px 6px; font-size: 15px; font-weight: 600; }
  .person-head .avatar { width: 30px; height: 30px; font-size: 13px; }
  .person-head .muted { font-size: 13px; font-weight: 400; }
  .vote-box { margin-top: 16px; padding: 12px; border-radius: 10px; background: var(--secondary-background-color); }
  .vote-title { font-size: 13px; font-weight: 700; letter-spacing: .4px; text-transform: uppercase; color: var(--secondary-text-color); }
  .vote-people { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
  .vote-box .chip { display: inline-flex; align-items: center; gap: 8px; padding: 4px 12px 4px 5px; background: var(--card-background-color); }
  .vote-box .chip .mark { color: var(--primary-color); }
  .vote-box .chip[disabled] { opacity: .6; cursor: progress; }
  .vote-hint { margin-top: 8px; font-size: 12px; color: var(--secondary-text-color); }
  .vote-error { margin-top: 8px; font-size: 13px; font-weight: 600; color: var(--error-color, #d32f2f); }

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

/** A picture of a person is an address on this Home Assistant or on https. */
const safePicture = (url) => (typeof url === "string" && (url.startsWith("https://") || (url.startsWith("/") && !url.startsWith("//"))) ? esc(url) : "");

/** "person.anna_de_vries" -> "Anna De Vries", for a person that is not (any more) a person of Home Assistant. */
const nameFromId = (id) =>
  id.split(".")[1].replace(/_/g, " ").replace(/\b\p{L}/gu, (letter) => letter.toUpperCase());

/** Names as a sentence: "Anna", "Anna en Bram", "Anna, Bram en Cor". */
const joinNames = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} en ${names[names.length - 1]}`);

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
    this._dropped = null; // the tracks that dropped out of the chart: { year, tracks }; null when the previous chart is not available
    this._droppedByPosition = new Map(); // position in the previous chart -> track
    this._now = { current: null, recent: [] };
    this._nowReceived = false;
    this._tab = "list";
    this._query = "";
    this._filter = "all";
    this._sort = "position";
    this._rows = [];
    this._shown = 0;
    this._selected = null;
    this._selectedDropped = false; // the open track is one that dropped out: its position is the one in the previous chart
    this._histories = new Map(); // history key (see _historyKey) -> { status: "loading" | "error" | "ready", data }
    this._votes = new Map(); // person (entity id) -> positions of the tracks the person voted for
    this._votersByPosition = new Map(); // position -> persons (entity ids) who voted for it
    this._voteError = null;
    this._failed = false;
    this._scrolledToCurrent = false;
    this._pendingScrollPosition = null;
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
    else if (event.kind === "votes") this._onVotes(event.votes);
  }

  _onVotes(votes) {
    const previousKey = this._nowKey();
    this._votes = new Map(Object.entries(votes));
    this._votersByPosition = new Map();
    for (const [person, positions] of this._votes) {
      for (const position of positions) this._votersByPosition.set(position, [...(this._votersByPosition.get(position) ?? []), person]);
    }
    for (const persons of this._votersByPosition.values()) persons.sort((a, b) => this._person(a).name.localeCompare(this._person(b).name, "nl"));
    if (this._nowKey() !== previousKey) this._renderNow(); // the track that plays got or lost a vote
    this._refreshBody();
  }

  /** A person as the card shows them. Not found in Home Assistant (anymore): the name is made from the id. */
  _person(id) {
    const state = this._hass?.states?.[id];
    return { id, name: state?.attributes?.friendly_name ?? nameFromId(id), picture: safePicture(state?.attributes?.entity_picture) };
  }

  /** The persons of Home Assistant, by name: the ones a vote can be given to. */
  _persons() {
    return Object.keys(this._hass?.states ?? {})
      .filter((id) => id.startsWith("person."))
      .map((id) => this._person(id))
      .sort((a, b) => a.name.localeCompare(b.name, "nl"));
  }

  _votedBy(position) {
    return this._votersByPosition.get(position) ?? [];
  }

  _onChart(edition) {
    const previousYear = this._edition?.year;
    this._edition = edition;
    this._editionReceived = true;
    this._byPosition = new Map((edition?.tracks ?? []).map((track) => [track.position, track]));
    this._dropped = edition?.dropped_out ?? null;
    this._droppedByPosition = new Map((this._dropped?.tracks ?? []).map((track) => [track.position, track]));
    if (edition?.year !== previousYear) {
      // Another edition: the statistics and the open track are of the old one
      this._histories.clear();
      this._selected = null;
      this._selectedDropped = false;
    }
    if (this._selectedDropped && !this._droppedByPosition.has(this._selected)) {
      // The open track is not among those that dropped out any more
      this._selected = null;
      this._selectedDropped = false;
    }
    this._renderAll();
    this._jumpToCurrentIfInitial();
  }

  _onNowPlaying(event) {
    const previousKey = this._nowKey();
    this._now = { current: event.current, recent: event.recent };
    this._nowReceived = true;
    // The same track as before: leave the block alone, so that it is not read out again every refresh
    if (this._nowKey() !== previousKey) this._renderNow();
    if (this._tab === "recent" && this._selected === null) this._renderBody();
    this._jumpToCurrentIfInitial();
  }

  /** The position of the track playing now, or of the most recent listed track when between tracks. */
  _currentOrRecentPosition() {
    if (this._isPlaying() && this._now.current.position !== null) return this._now.current.position;
    return this._now.recent.find((played) => played.position !== null)?.position ?? null;
  }

  /** On initial load during a live edition, render down to the current position and scroll the list to it. */
  _jumpToCurrentIfInitial() {
    if (this._scrolledToCurrent || !this._edition || !this._nowReceived) return;
    this._scrolledToCurrent = true;
    if (!this._edition.active) return;
    if (this._tab !== "list" || this._selected !== null || this._query.trim() !== "" || this._filter !== "all" || this._sort !== "position") return;
    const position = this._currentOrRecentPosition();
    if (position === null) return;
    const index = this._rows.findIndex((track) => track.position === position);
    if (index < 0) return;
    this._pendingScrollPosition = position;
    this._renderBody({ shown: Math.max(PAGE_SIZE, index + PAGE_SIZE) });
    requestAnimationFrame(() => this._scrollToPending());
  }

  _scrollToPending() {
    const position = this._pendingScrollPosition;
    if (position === null || this._selected !== null || this._tab !== "list") return;
    const body = this._el.body;
    const row = body.querySelector(`.row[data-position="${position}"]:not([data-dropped])`);
    if (!row || body.clientHeight === 0) return;
    this._pendingScrollPosition = null;
    body.scrollTop = Math.max(0, row.offsetTop - (body.clientHeight - row.offsetHeight) / 2);
  }

  /** What the "now playing" block shows, so that it is only drawn again when that changes. */
  _nowKey() {
    if (!this._nowReceived) return "nothing yet";
    const current = this._isPlaying() ? this._now.current : null;
    if (current) return `${current.started}|${current.artist}|${current.title}|${current.position}|${this._votedBy(current.position)}`;
    return `idle|${this._now.recent[0]?.started}`; // the idle block names the track that played last
  }

  _isPlaying() {
    const current = this._now.current;
    return Boolean(current) && Date.now() < Date.parse(current.ended);
  }

  /** A position of the chart and one of the tracks that dropped out can be the same number: they have their own statistics. */
  _historyKey(position, dropped) {
    return dropped ? `dropped-${position}` : position;
  }

  async _loadHistory(position, dropped) {
    const key = this._historyKey(position, dropped);
    this._histories.set(key, { status: "loading" });
    try {
      const data = await this._hass.connection.sendMessagePromise({ type: TRACK_HISTORY, position, ...(dropped ? { dropped_out: true } : {}) });
      this._histories.set(key, { status: "ready", data });
    } catch (err) {
      this._histories.set(key, { status: "error" });
    }
    if (this._selected === position && this._selectedDropped === dropped) this._renderBody();
  }

  /** The tracks the list works on: the chart, or on the tab "Uit de lijst" the tracks that dropped out of it. */
  _tracksOfTab() {
    return this._tab === "dropped" ? this._dropped?.tracks ?? [] : this._edition?.tracks ?? [];
  }

  /** The tabs that show tracks in a list, with the search, the filters and the sorting. */
  _isListTab() {
    return this._tab === "list" || this._tab === "dropped";
  }

  _visibleTracks() {
    const tracks = this._tracksOfTab();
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
          <button class="tab" role="tab" data-tab="dropped" type="button">Uit de lijst</button>
          <button class="tab" role="tab" data-tab="recent" type="button">Gedraaid</button>
          <button class="tab" role="tab" data-tab="votes" type="button">Stemmen</button>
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
      this._showTab(tab.dataset.tab);
    });
    this._el.input.addEventListener("input", () => {
      this._pendingScrollPosition = null;
      this._scrolledToCurrent = true;
      this._query = this._el.input.value;
      this._renderBody({ toTop: true });
    });
    this._el.search.querySelector(".clear").addEventListener("click", () => {
      this._pendingScrollPosition = null;
      this._scrolledToCurrent = true;
      this._el.input.value = "";
      this._query = "";
      this._el.input.focus();
      this._renderBody({ toTop: true });
    });
    this._el.filters.addEventListener("click", (event) => {
      const chip = event.target.closest("[data-filter]");
      if (!chip) return;
      this._pendingScrollPosition = null;
      this._scrolledToCurrent = true;
      this._filter = chip.dataset.filter;
      this._renderBody({ toTop: true });
    });
    this._el.sort.addEventListener("change", () => {
      this._pendingScrollPosition = null;
      this._scrolledToCurrent = true;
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
    const person = event.target.closest("[data-vote]");
    if (person) return this._toggleVote(person.dataset.vote);
    if (event.target.closest(".to-list")) return this._showTab("list");
    const row = event.target.closest("[data-position]");
    if (row) this._openTrack(Number(row.dataset.position), row.dataset.dropped === "true");
  }

  _showTab(tab) {
    this._pendingScrollPosition = null;
    this._scrolledToCurrent = true;
    this._tab = tab;
    this._selected = null;
    this._selectedDropped = false;
    this._renderTabs();
    this._renderBody({ toTop: true });
  }

  /** Draw the body again where the user is: same scroll position, same focus, same page of the list. */
  _refreshBody() {
    const body = this._el.body;
    const top = body.scrollTop;
    const focused = this.shadowRoot.activeElement?.dataset?.vote;
    this._renderBody({ shown: this._shown || PAGE_SIZE });
    body.scrollTop = top;
    if (focused) body.querySelector(`[data-vote="${CSS.escape(focused)}"]`)?.focus();
  }

  /** The person did (not) vote for the open track. The new votes come back over the subscription. */
  async _toggleVote(person) {
    if (this._voting) return; // one at a time: a second tap on the way would turn the first one back
    this._voting = true;
    const position = this._selected;
    const voted = this._votedBy(position).includes(person);
    this._voteError = null;
    try {
      await this._hass.connection.sendMessagePromise({ type: voted ? REMOVE_VOTE : ADD_VOTE, person, position });
    } catch (err) {
      this._voteError = VOTE_ERRORS[err?.code] ?? "De stem kon niet worden opgeslagen. Probeer het opnieuw.";
      if (this._selected === position) this._refreshBody(); // show why it did not work
    } finally {
      this._voting = false;
    }
  }

  _openTrack(position, dropped = false) {
    if (!(dropped ? this._droppedByPosition : this._byPosition).has(position)) return;
    this._pendingScrollPosition = null;
    this._scrolledToCurrent = true;
    // Remember the place in the list, so that "Terug" brings the user back to it
    this._listView = this._selected === null && this._isListTab() ? { top: this._el.body.scrollTop, shown: this._shown } : null;
    this._selected = position;
    this._selectedDropped = dropped;
    this._voteError = null;
    this._renderBody({ toTop: true });
  }

  _closeTrack() {
    const view = this._listView;
    this._selected = null;
    this._selectedDropped = false;
    this._listView = null;
    this._renderBody({ shown: view?.shown });
    if (view && this._isListTab()) this._el.body.scrollTop = view.top;
  }

  _retryHistory() {
    this._histories.delete(this._historyKey(this._selected, this._selectedDropped));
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
    const voters = this._votedBy(track.position).map((id) => this._person(id).name);
    const votes = voters.length ? `<div class="now-votes"><span aria-hidden="true">♥ </span>Stem van ${esc(joinNames(voters))}</div>` : "";
    return `<div class="now-position">
        <span class="big">#${numbers.format(track.position)}</span>${moveBadge(track)}
        <span class="muted">${previous}</span>
      </div>${votes}`;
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
    const showToolbar = this._isListTab() && this._selected === null && Boolean(this._edition) && (this._tab === "list" || Boolean(this._dropped));
    this._el.toolbar.hidden = !showToolbar;
    if (!showToolbar) return;
    const tracks = this._tracksOfTab();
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
    else if (this._selected !== null) body.innerHTML = this._detailHtml((this._selectedDropped ? this._droppedByPosition : this._byPosition).get(this._selected));
    else if (this._tab === "recent") body.innerHTML = this._recentHtml();
    else if (this._tab === "votes") body.innerHTML = this._votesHtml();
    else if (this._tab === "dropped" && !this._dropped) {
      body.innerHTML = this._statusHtml(`De Top 2000 van ${this._edition.year - 1} is niet beschikbaar, dus het is niet bekend welke nummers eruit zijn.`);
    } else this._renderList(shown);
    if (toTop) body.scrollTop = 0;
    if (this._selected !== null) this._ensureHistory();
  }

  _statusHtml(text, kind = "") {
    const spinner = kind === "loading" ? `<span class="spinner" role="progressbar" aria-label="Laden"></span>` : "";
    const role = kind === "error" ? ` role="alert"` : ""; // a screen reader announces a failure, not only the sighted
    return `<div class="status ${kind === "error" ? "error" : ""}"${role}>${spinner}<span>${esc(text)}</span></div>`;
  }

  /* ---------- the list ---------- */

  /** The persons who voted for a track, as a mark in a row. Nothing when nobody did. */
  _votersHtml(position) {
    const voters = this._votedBy(position).map((id) => this._person(id));
    if (!voters.length) return "";
    const shown = voters.slice(0, 3).map((person) => this._avatarHtml(person)).join("");
    const more = voters.length > 3 ? `<span class="more" aria-hidden="true">+${voters.length - 3}</span>` : "";
    return `<span class="voters" role="img" aria-label="Stem van ${esc(joinNames(voters.map((person) => person.name)))}">` +
      `<span aria-hidden="true">♥</span>${shown}${more}</span>`;
  }

  _avatarHtml(person) {
    const picture = person.picture ? `<img src="${person.picture}" alt="" loading="lazy" decoding="async">` : "";
    return `<span class="avatar" aria-hidden="true">${esc(Array.from(person.name)[0] ?? "?")}${picture}</span>`;
  }

  _rowHtml(track, { voters = true, dropped = false } = {}) {
    // A track that dropped out is not in the chart, so it is never the one that plays
    const playing = !dropped && this._isPlaying() && this._now.current.position === track.position;
    const equalizer = playing ? `<span class="equalizer" role="img" aria-label="Speelt nu"><i></i><i></i><i></i></span>` : "";
    return `<button class="row${playing ? " playing" : ""}" type="button" data-position="${track.position}"${dropped ? ` data-dropped="true"` : ""}>
        <span class="pos">${numbers.format(track.position)}</span>
        ${cover(track.cover)}
        <span class="text"><span class="title">${esc(track.title)}</span><span class="artist">${esc(track.artist)}</span></span>
        ${voters ? this._votersHtml(track.position) : ""}${equalizer}${moveBadge(track)}
      </button>`;
  }

  _renderList(shown) {
    const dropped = this._tab === "dropped";
    const total = this._tracksOfTab().length;
    this._rows = this._visibleTracks();
    this._shown = Math.min(shown, this._rows.length);
    const what = dropped ? `nummers uit ${this._dropped.year} die er niet meer in staan` : "nummers";
    this._el.summary.textContent =
      this._rows.length === total ? `${numbers.format(total)} ${what}` : `${numbers.format(this._rows.length)} van ${numbers.format(total)} ${what}`;
    if (!this._rows.length) {
      const text = dropped && !total ? `Er zijn geen nummers uit de lijst van ${this._dropped.year} gegaan.` : "Geen nummers gevonden.";
      this._el.body.innerHTML = `<div class="status"><span>${text}</span>${total ? `<button class="btn reset" type="button">Zoekopdracht en filter wissen</button>` : ""}</div>`;
      return;
    }
    // The positions and the arrows of a track that dropped out are of the previous chart: say so
    const note = dropped
      ? `<p class="note">Deze nummers stonden in de Top 2000 van ${this._dropped.year} en staan niet in die van ${this._edition.year}. De positie en de pijl zijn van ${this._dropped.year}.</p>`
      : "";
    this._el.body.innerHTML = `${note}<div class="rows">${this._rows.slice(0, this._shown).map((track) => this._rowHtml(track, { dropped })).join("")}</div>`;
  }

  /** The list is drawn in pages: the next page is added when the end comes near. */
  _showMoreRows() {
    const body = this._el.body;
    if (this._selected !== null || !this._isListTab() || this._shown >= this._rows.length) return;
    if (body.scrollTop + body.clientHeight < body.scrollHeight - 300) return;
    const dropped = this._tab === "dropped";
    const next = this._rows.slice(this._shown, this._shown + PAGE_SIZE);
    this._shown += next.length;
    body.querySelector(".rows").insertAdjacentHTML("beforeend", next.map((track) => this._rowHtml(track, { dropped })).join(""));
  }

  /** What plays changes without the list being drawn again: move the marker. */
  _markPlaying() {
    for (const row of this._el.body.querySelectorAll(".row.playing")) {
      row.classList.remove("playing");
      row.querySelector(".equalizer")?.remove();
    }
    const position = this._isPlaying() ? this._now.current.position : null;
    const row = position === null ? null : this._el.body.querySelector(`.row[data-position="${position}"]:not([data-dropped])`);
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
          ${track ? `${this._votersHtml(track.position)}<span class="pos">#${numbers.format(track.position)}</span>${moveBadge(track)}` : `<span class="move same">Niet in de lijst</span>`}`;
      return track
        ? `<button class="row" type="button" data-position="${track.position}">${inner}</button>`
        : `<div class="row static">${inner}</div>`;
    });
    return `<div class="rows">${rows.join("")}</div>`;
  }

  /* ---------- one track ---------- */

  _ensureHistory() {
    if (!this._histories.has(this._historyKey(this._selected, this._selectedDropped))) this._loadHistory(this._selected, this._selectedDropped);
  }

  _factsHtml(track, history) {
    const facts = [];
    if (this._selectedDropped) {
      const year = this._dropped.year;
      facts.push(`Niet meer in de lijst van ${this._edition.year}`);
      facts.push(track.previous === null ? `Nieuw in de lijst in ${year}` : `In ${year - 1} #${numbers.format(track.previous)}`);
    } else {
      facts.push(track.previous === null ? "Nieuw in de lijst" : `Vorig jaar #${numbers.format(track.previous)}`);
    }
    if (history?.status === "ready" && history.data.release_year) facts.push(`Uitgebracht in ${history.data.release_year}`);
    if (track.broadcast) {
      const when = new Date(track.broadcast);
      facts.push(`${when > new Date() ? "Wordt gedraaid op" : "Gedraaid op"} ${dateAndClock.format(when)}`);
    }
    return facts.map((fact) => `<span>${esc(fact)}</span>`).join("");
  }

  _detailHtml(track) {
    const dropped = this._selectedDropped;
    const history = this._histories.get(this._historyKey(track.position, dropped));
    return `<div class="detail">
        <button class="btn back" type="button"><ha-icon icon="mdi:arrow-left"></ha-icon>Terug</button>
        <div class="detail-head">
          ${cover(track.cover)}
          <div>
            <div class="detail-title">${esc(track.title)}</div>
            <div class="detail-artist">${esc(track.artist)}</div>
            <div class="detail-pos"><span class="big">#${numbers.format(track.position)}</span>${moveBadge(track)}${dropped ? `<span class="muted">in ${this._dropped.year}</span>` : ""}</div>
            <div class="detail-facts">${this._factsHtml(track, history)}</div>
          </div>
        </div>
        ${dropped ? this._droppedNoteHtml() : this._voteBoxHtml(track.position)}
        ${this._historyHtml(history)}
      </div>`;
  }

  /** A track that dropped out cannot be voted for: say what the numbers above are about. */
  _droppedNoteHtml() {
    return `<div class="out-note">Dit nummer staat niet meer in de Top 2000 van ${this._edition.year}. De positie, de pijl en de datum hierboven zijn van ${this._dropped.year}.</div>`;
  }

  /** One button per person of Home Assistant: pressed when the person voted for this track. */
  _voteBoxHtml(position) {
    const persons = this._persons();
    const voted = this._votedBy(position);
    const chips = persons.map((person) => {
      const pressed = voted.includes(person.id);
      return `<button class="chip" type="button" data-vote="${esc(person.id)}" aria-pressed="${pressed}">${this._avatarHtml(person)}` +
        `${esc(person.name)}${pressed ? `<span class="mark" aria-hidden="true">♥</span>` : ""}</button>`;
    });
    const unknown = voted.filter((id) => !persons.some((person) => person.id === id)); // a person that was removed
    const gone = unknown.map((id) => this._person(id)).map(
      (person) => `<button class="chip" type="button" data-vote="${esc(person.id)}" aria-pressed="true">${this._avatarHtml(person)}${esc(person.name)}<span class="mark" aria-hidden="true">♥</span></button>`,
    );
    const body = persons.length || gone.length
      ? `<div class="vote-people">${[...chips, ...gone].join("")}</div><div class="vote-hint">Tik op een naam om een stem toe te voegen of weg te halen.</div>`
      : `<div class="vote-hint">Er zijn geen personen in Home Assistant. Maak er een aan via Instellingen &rarr; Personen.</div>`;
    const error = this._voteError ? `<div class="vote-error" role="alert">${esc(this._voteError)}</div>` : "";
    return `<div class="vote-box"><div class="vote-title">Gestemd door</div>${body}${error}</div>`;
  }

  /* ---------- the votes ---------- */

  _votesHtml() {
    const voting = [...this._votes.keys()].map((id) => this._person(id)).sort((a, b) => a.name.localeCompare(b.name, "nl"));
    if (!voting.length) {
      return `<div class="status"><span>Nog geen stemmen. Open een nummer in de lijst en kies bij "Gestemd door" wie erop gestemd heeft.</span>` +
        `<button class="btn to-list" type="button">Naar de lijst</button></div>`;
    }
    return voting.map((person) => {
      const tracks = this._votes.get(person.id).map((position) => this._byPosition.get(position)).filter(Boolean);
      const best = tracks.length ? `, hoogste notering #${numbers.format(Math.min(...tracks.map((track) => track.position)))}` : "";
      return `<section aria-label="Stemmen van ${esc(person.name)}">` +
        `<h3 class="person-head">${this._avatarHtml(person)}<span>${esc(person.name)}</span>` +
        `<span class="muted">${plural(tracks.length, "nummer", "nummers")}${best}</span></h3>` +
        `<div class="rows">${tracks.map((track) => this._rowHtml(track, { voters: false })).join("")}</div></section>`;
    }).join("");
  }

  /** The width the chart is drawn at: the card without the padding of the detail view. */
  _chartWidth() {
    this._drawnWidth = Math.max(280, (this._el.body.clientWidth || 320) - 32);
    return this._drawnWidth;
  }

  _onResize() {
    this._scrollToPending();
    const showsChart = this._selected !== null && this._histories.get(this._historyKey(this._selected, this._selectedDropped))?.status === "ready";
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
      ${historyChart(years, this._selectedDropped ? this._dropped.year : edition.year, this._chartWidth())}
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
