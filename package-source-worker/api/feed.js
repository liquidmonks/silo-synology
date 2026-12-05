export const config = {
  runtime: "edge",
};

const UPSTREAM_FEED_URL =
  "https://github.com/liquidmonks/silo-synology/releases/latest/download/packages-dsm7.json";
const RAW_ASSET_BASE =
  "https://raw.githubusercontent.com/liquidmonks/silo-synology/main";

function normalizeVisualAssets(pkg) {
  // Synology DSM Package Center rejects 302 application/octet-stream redirects for
  // icons and snapshots; serve direct 200 OK image/png URLs from raw.githubusercontent.com.
  const icon72 = `${RAW_ASSET_BASE}/PACKAGE_ICON.PNG`;
  const icon256 = `${RAW_ASSET_BASE}/PACKAGE_ICON_256.PNG`;
  return {
    ...pkg,
    thumbnail: [icon72, icon256],
    thumbnail_retina: [icon256, icon256],
    snapshot:
      Array.isArray(pkg.snapshot) && pkg.snapshot.length > 0
        ? pkg.snapshot
        : [
            `${RAW_ASSET_BASE}/docs/screenshots/package-center-search.png`,
            `${RAW_ASSET_BASE}/docs/screenshots/package-center-details.png`,
            `${RAW_ASSET_BASE}/docs/screenshots/silo-native-live.png`,
          ],
  };
}

function filterForArch(packages, requestedArch) {
  const normalized = packages.map(normalizeVisualAssets);
  if (!requestedArch) return normalized;
  const norm = requestedArch.trim().toLowerCase();
  const matched = normalized.filter((pkg) => {
    const arches = String(pkg.arch || "")
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);
    return arches.includes(norm) || arches.includes("noarch");
  });
  return matched.length > 0 ? matched : normalized;
}

export default async function handler(request) {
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
    headers: { "User-Agent": "liquidmonks-silo-synology-package-source/1.1" },
  });

  if (!upstream.ok) {
    return new Response(JSON.stringify({ packages: [] }), {
      status: 502,
      headers: { "Content-Type": "application/json; charset=utf-8" },
    });
  }

  const data = await upstream.json();
  const packages = filterForArch(
    Array.isArray(data.packages) ? data.packages : [],
    requestedArch
  );

  return new Response(JSON.stringify({ packages }, null, 2) + "\n", {
    status: 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "public, s-maxage=60, stale-while-revalidate=300",
    },
  });
}
