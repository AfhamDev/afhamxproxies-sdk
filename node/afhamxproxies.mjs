export const DEFAULT_HOST = "direct.afhamxproxies.xyz";
export const DEFAULT_PORT = 14680;

export function buildUsername({
  pool = "resi",
  country = "rand",
  state = "",
  city = "",
  sessionId = "",
  hold = "30m",
  rotate = false,
} = {}) {
  let user = `customer-${String(pool).toLowerCase()}-country-${String(country).toLowerCase()}`;
  if (state.trim()) {
    user += `-state-${state.trim().toLowerCase().replace(/\s+/g, "_")}`;
  }
  if (city.trim()) {
    user += `-city-${city.trim().toLowerCase().replace(/\s+/g, "")}`;
  }
  if (rotate) {
    return `${user}-rotate`;
  }
  const sid = (sessionId || Math.random().toString(16).slice(2, 10)).replace(/[^a-zA-Z0-9]/g, "").slice(0, 16);
  return `${user}-sessid_${sid}-hold${hold}`;
}

export function buildProxyUrl({
  apiKey,
  pool = "resi",
  country = "rand",
  state = "",
  city = "",
  sessionId = "",
  hold = "30m",
  rotate = false,
  host = DEFAULT_HOST,
  port = DEFAULT_PORT,
  scheme = "http",
}) {
  const user = buildUsername({ pool, country, state, city, sessionId, hold, rotate });
  return `${scheme}://${user}:${apiKey}@${host}:${port}`;
}

export function buildPlaywrightProxy(opts) {
  const host = opts.host || DEFAULT_HOST;
  const port = opts.port || DEFAULT_PORT;
  return {
    server: `http://${host}:${port}`,
    username: buildUsername(opts),
    password: opts.apiKey,
  };
}

export class AfhamXProxies {
  constructor({
    apiKey = process.env.AFHAMXPROXIES_API_KEY || process.env.AFHAMX_API_KEY || "",
    pool = "resi",
    country = "rand",
    state = "",
    city = "",
    sessionId = "",
    hold = "30m",
    rotate = false,
    host = DEFAULT_HOST,
    port = DEFAULT_PORT,
  } = {}) {
    if (!String(apiKey).trim()) {
      throw new Error("apiKey is required (pass apiKey or set AFHAMXPROXIES_API_KEY)");
    }
    this.apiKey = String(apiKey).trim();
    this.pool = pool;
    this.country = country;
    this.state = state;
    this.city = city;
    this.sessionId = sessionId || Math.random().toString(16).slice(2, 10);
    this.hold = hold;
    this.rotate = rotate;
    this.host = host;
    this.port = port;
  }

  rotateSession() {
    this.sessionId = Math.random().toString(16).slice(2, 10);
    return this.sessionId;
  }

  username(overrides = {}) {
    return buildUsername({
      pool: overrides.pool ?? this.pool,
      country: overrides.country ?? this.country,
      state: overrides.state ?? this.state,
      city: overrides.city ?? this.city,
      sessionId: overrides.sessionId ?? this.sessionId,
      hold: overrides.hold ?? this.hold,
      rotate: overrides.rotate ?? this.rotate,
    });
  }

  proxyUrl(overrides = {}) {
    const scheme = overrides.scheme || "http";
    return `${scheme}://${this.username(overrides)}:${this.apiKey}@${this.host}:${this.port}`;
  }

  playwrightProxy(overrides = {}) {
    return {
      server: `http://${this.host}:${this.port}`,
      username: this.username(overrides),
      password: this.apiKey,
    };
  }

  axiosConfig(overrides = {}) {
    return {
      proxy: {
        protocol: overrides.scheme || "http",
        host: this.host,
        port: overrides.port || this.port,
        auth: {
          username: this.username(overrides),
          password: this.apiKey,
        },
      },
    };
  }

  puppeteerArgs(overrides = {}) {
    return [`--proxy-server=http://${this.host}:${overrides.port || this.port}`];
  }

  puppeteerAuth(overrides = {}) {
    return {
      username: this.username(overrides),
      password: this.apiKey,
    };
  }

  curlCommand(url = "https://ipwho.is/", overrides = {}) {
    return `curl -x "${this.proxyUrl(overrides)}" "${url}"`;
  }

  sticky(overrides = {}) {
    return new AfhamXProxies({
      apiKey: this.apiKey,
      pool: overrides.pool ?? this.pool,
      country: overrides.country ?? this.country,
      state: overrides.state ?? this.state,
      city: overrides.city ?? this.city,
      sessionId: overrides.sessionId || Math.random().toString(16).slice(2, 10),
      hold: overrides.hold ?? this.hold,
      rotate: false,
      host: this.host,
      port: overrides.port ?? this.port,
    });
  }

  generateList({ count = 10, format = "http://user:pass@host:port", sticky = false, ...overrides } = {}) {
    const out = [];
    const n = Math.max(1, Math.min(100000, Number(count) || 10));
    const scheme = overrides.scheme || "http";
    const port = overrides.port || this.port;
    for (let i = 0; i < n; i++) {
      const sid = sticky ? Math.random().toString(16).slice(2, 10) : "";
      const user = this.username({ ...overrides, sessionId: sid, rotate: !sticky });
      if (format === "host:port:user:pass") {
        out.push(`${this.host}:${port}:${user}:${this.apiKey}`);
      } else if (format === "user:pass@host:port") {
        out.push(`${user}:${this.apiKey}@${this.host}:${port}`);
      } else {
        out.push(`${scheme}://${user}:${this.apiKey}@${this.host}:${port}`);
      }
    }
    return out;
  }

  async availablePools(poolPort = 14700) {
    const res = await fetch(`http://${this.host}:${poolPort}/__afx/pools`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }
}

export class SessionPool {
  constructor(clientOrOpts, size = 5, overrides = {}) {
    const base = clientOrOpts instanceof AfhamXProxies ? clientOrOpts : new AfhamXProxies(clientOrOpts);
    const n = Math.max(1, Number(size) || 5);
    this.slots = Array.from({ length: n }, () => base.sticky(overrides));
    this._idx = 0;
  }

  nextSlot() {
    const idx = this._idx % this.slots.length;
    this._idx += 1;
    return { idx, client: this.slots[idx] };
  }

  rotateSlot(idx) {
    return this.slots[idx % this.slots.length].rotateSession();
  }
}
