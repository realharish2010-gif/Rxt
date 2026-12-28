// The videos of the landing page's Reels, a piece at a time. Safari only plays a video from a server that can send
// parts of it, and every browser needs that to jump around in one. Cloudflare Pages always sends a file whole, so this
// cuts out the part that was asked for. Only /reels/video/* comes through here; with no Range asked, the file goes out as is.
export async function onRequestGet({ request, env }) {
  const file = await env.ASSETS.fetch(new Request(request.url, { headers: { Accept: "*/*" } }));
  if (file.status !== 200 || !/^video\//.test(file.headers.get("Content-Type") || "")) return file;
  const headers = new Headers(file.headers);
  headers.set("Accept-Ranges", "bytes");
  headers.set("Cache-Control", "public, max-age=604800");
  headers.set("X-Content-Type-Options", "nosniff");

  const [, from, to] = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("Range") || "") || [];
  if (!from && !to) return new Response(file.body, { headers });

  const all = await file.arrayBuffer(), size = all.byteLength;
  const start = from ? Number(from) : Math.max(0, size - Number(to));          // "-500" is the last 500 bytes
  const end = from && to ? Math.min(Number(to), size - 1) : size - 1;
  if (start > end) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
  headers.set("Content-Range", `bytes ${start}-${end}/${size}`);
  headers.set("Content-Length", String(end - start + 1));
  return new Response(all.slice(start, end + 1), { status: 206, headers });
}
