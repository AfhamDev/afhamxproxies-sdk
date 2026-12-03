# afhamxproxies

Official Python (sync + async) and Node.js SDK for **AfhamXProxies** (`https://afhamxproxies.xyz`).

## Repository Structure

```text
afhamxproxies/
  python/
    afhamxproxies.py       # Sync, AsyncAfhamXProxies, and SessionPool (zero dependencies)
  node/
    afhamxproxies.mjs      # Node.js AfhamXProxies and SessionPool (ESM, zero dependencies)
  examples/
    python_quickstart.py
    node_quickstart.mjs
  tests/
    test_sdk.py
    test_sdk.mjs
  pyproject.toml
  package.json
  LICENSE
```

## Install

Python:

```bash
pip install afhamxproxies
```

Or from GitHub / editable local install:

```bash
pip install git+https://github.com/AfhamDev/afhamxproxies-sdk.git
```

Or copy `python/afhamxproxies.py` / `node/afhamxproxies.mjs` directly into your project (zero external dependencies).

## Supported Pools

- `resi`: Residential (global + country/state/city targeting)
- `resiplus`: Residential+ (real 4G/5G worker & premium residential routing)
- `mobile`: Mobile 4G/5G
- `dc`: Datacenter

## Python Quickstart

```python
from afhamxproxies import AfhamXProxies, SessionPool

# Reads AFHAMXPROXIES_API_KEY from environment if api_key is omitted
with AfhamXProxies(pool="resi", country="us", state="california", hold="30m") as client:
    print(client.check_ip())
    client.rotate_session()
    print(client.check_ip())

# Scoped sticky session with manual rotation
with client.sticky(country="de") as sticky:
    print(sticky.proxies)
    sticky.rotate_session()

# Concurrent sticky SessionPool with automatic failover rotation
pool = SessionPool(client, size=5, country="us")
status, body = pool.get("https://api.ipify.org?format=json", retries=3)
```

### Asyncio

```python
import asyncio
from afhamxproxies import AsyncAfhamXProxies

async def main():
    async with AsyncAfhamXProxies(pool="mobile", country="in") as client:
        print(await client.check_ip())

asyncio.run(main())
```

### Requests / Playwright / Live Pool Discovery

```python
import requests
from afhamxproxies import AfhamXProxies

client = AfhamXProxies(api_key="YOUR_API_KEY", pool="dc", country="us")

# Live Datacenter country availability
print(client.available_pools()["dc"])

# Use with requests
r = requests.get("https://ipwho.is/", proxies=client.requests_proxies(), timeout=15)
print(r.json())

# Use with Playwright: browser = p.chromium.launch(proxy=client.playwright_proxy(country="gb", city="london"))
```

## Node.js Quickstart

```javascript
import { AfhamXProxies, SessionPool } from "afhamxproxies";

const client = new AfhamXProxies({
  apiKey: process.env.AFHAMXPROXIES_API_KEY,
  pool: "resi",
  country: "gb",
  city: "london",
});

console.log(client.proxyUrl());
console.log(client.axiosConfig());
console.log(client.playwrightProxy());
console.log(client.puppeteerArgs());
console.log(client.generateList({ count: 5, sticky: true }));
console.log(await client.availablePools());

const pool = new SessionPool(client, 5, { country: "us" });
const { idx, client: slot } = pool.nextSlot();
```
