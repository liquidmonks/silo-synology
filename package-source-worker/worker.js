// Stateless Synology DSM 7.2+ Package Source Edge Handler (Cloudflare Workers / Edge Runtime)
// Accepts DSM Package Center POST & GET requests, fetches the latest verified
// packages-dsm7.json catalog from liquidmonks/silo-synology GitHub Releases,
// filters compatible NAS CPU architectures, and enables automatic updates.

const UPSTREAM_FEED_URL =
  "https://github.com/liquidmonks/silo-synology/releases/latest/download/packages-dsm7.json";

function filterForArch(packages, requestedArch) {
  if (!requestedArch) return packages;
  const norm = requestedArch.trim().toLowerCase();
  const matched = packages.filter((pkg) => {
    const arches = String(pkg.arch || "")
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);
    return arches.includes(norm) || arches.includes("noarch");
  });
  return matched.length > 0 ? matched : packages;
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    let requestedArch = url.searchParams.get("arch") || "";

    if (request.method === "POST") {
      const formText = await request.text();
      const params = new URLSearchParams(formText);
      requestedArch = params.get("arch") || requestedArch;
    } else if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405 });
    }

    const upstream = await fetch(UPSTREAM_FEED_URL, {
      cf: { cacheTtl: 300, cacheEverything: true },
      headers: { "User-Agent": "liquidmonks-silo-synology-package-source/1.0" },
    });

    if (!upstream.ok) {
      return new Response(JSON.stringify({ packages: [] }), {
        status: 502,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      });
    }

    const data = await upstream.json();
    const packages = filterForArch(Array.isArray(data.packages) ? data.packages : [], requestedArch);

    return new Response(JSON.stringify({ packages }, null, 2) + "\n", {
      status: 200,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "public, max-age=300",
      },
    });
  },
};
