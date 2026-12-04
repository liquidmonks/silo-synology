# Stateless Synology DSM 7 Package Source Edge Proxy

Synology DSM's **Package Center** refreshes third-party Package Sources by sending an `HTTP POST` (`application/x-www-form-urlencoded` containing `arch`, `build`, `major`, `minor`, and `language`), whereas static GitHub Pages / Raw endpoints reject `POST` requests with `405` / `403`.

[`worker.js`](./worker.js) is a zero-state edge worker (runnable on the free tier of Cloudflare Workers or any Fetch-compatible edge runtime) that:

1. Accepts both `POST` and `GET` requests from Synology DSM 7.2+ **Package Center**.
2. Fetches and caches (`5m` TTL) the latest verified `packages-dsm7.json` catalog directly from [`liquidmonks/silo-synology` GitHub Releases](https://github.com/liquidmonks/silo-synology/releases/latest/download/packages-dsm7.json).
3. Filters compatible `.spk` builds (`x86_64` vs `armv8`) for the requesting DiskStation / RackStation model.
4. Returns `qupgrade: true` so **Enable auto-update** works automatically in Synology Package Center whenever a new release is published.

## Deploy

```bash
npx wrangler deploy
```

Once deployed (for example at `https://synology.liquidmonks.com`), any Synology NAS user can open **Package Center → Settings → Package Sources → Add**, enter that URL, search **`Silo`**, click **Install**, and turn on **Auto-update**.
