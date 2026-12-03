import { AfhamXProxies, SessionPool } from "../node/afhamxproxies.mjs";

const client = new AfhamXProxies({
  apiKey: process.env.AFHAMXPROXIES_API_KEY || "YOUR_API_KEY",
  pool: "resi",
  country: "gb",
  city: "london",
});

console.log("Proxy URL:", client.proxyUrl());
console.log("Playwright:", client.playwrightProxy());
console.log("Puppeteer args:", client.puppeteerArgs());
console.log("Axios config:", client.axiosConfig());
console.log("Bulk list:", client.generateList({ count: 3, sticky: true }));

const pool = new SessionPool(client, 3, { country: "us" });
const { idx, client: slot } = pool.nextSlot();
console.log(`Slot ${idx}:`, slot.proxyUrl());
