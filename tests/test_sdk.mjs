import assert from "node:assert/strict";
import { AfhamXProxies, SessionPool } from "../node/afhamxproxies.mjs";

const client = new AfhamXProxies({
  apiKey: "test_key_123",
  pool: "resi",
  country: "gb",
  city: "london",
  sessionId: "abc123",
});

assert.equal(
  client.proxyUrl(),
  "http://customer-resi-country-gb-city-london-sessid_abc123-hold30m:test_key_123@direct.afhamxproxies.xyz:14680"
);

const ax = client.axiosConfig();
assert.equal(ax.proxy.host, "direct.afhamxproxies.xyz");
assert.equal(ax.proxy.port, 14680);
assert.equal(ax.proxy.auth.password, "test_key_123");

const list = client.generateList({ count: 3, format: "host:port:user:pass", sticky: false });
assert.equal(list.length, 3);
assert.ok(list[0].startsWith("direct.afhamxproxies.xyz:14680:customer-resi-country-gb-city-london-rotate:"));

const pool = new SessionPool(client, 2, { country: "de" });
const s0 = pool.nextSlot();
const s1 = pool.nextSlot();
assert.equal(s0.idx, 0);
assert.equal(s1.idx, 1);
assert.notEqual(s0.client.sessionId, s1.client.sessionId);

console.log("NODE_SDK_TESTS_OK");
