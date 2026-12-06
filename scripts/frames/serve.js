"use strict";
/* A small static server for the frames tool (the site's motion, q62): a build folder on 127.0.0.1 alone, at a port the
   system picks, holding back or refusing named files, so a page's script can come late or never and its fonts not at
   all.

   serve(folder, {hold, refuse}) -> Promise<{origin, close()}>
     hold    {path: ms | "never"}: that path ("search.js", the folder's own, with or without its leading slash)
             answered after its milliseconds, or never ("never": the request stays open until close)
     refuse  [suffix, ...]: a path ending with one is answered 404 (".woff2": the fonts refused)
   GET and HEAD only. A path ending with "/" is its folder's index.html. Content types by suffix (.html, .css, .js,
   .json, .woff2, .png, .wasm, .txt). Nothing outside the folder is served: a path that leaves it, by "..", an encoded
   one or a link, is answered 404.

   Two things as the live site sends them (site-template.yaml: CloudFront's compression; scripts/publish.sh: every file
   max-age=300), so a warm load reads from the browser's cache and a slow load moves the bytes a visitor's would: every
   answer carries Cache-Control max-age=300, and the text files (.html, .css, .js, .json, .txt) go gzipped to a browser
   that accepts it. A held path is sent with Cache-Control no-store instead, so every load waits for it, not the first
   alone. */
const fs = require("fs");
const http = require("http");
const path = require("path");
const zlib = require("zlib");

const TYPES = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".json": "application/json", ".woff2": "font/woff2", ".png": "image/png", ".wasm": "application/wasm",
  ".txt": "text/plain; charset=utf-8",
};
const SQUEEZED = new Set([".html", ".css", ".js", ".json", ".txt"]);
const bare = (name) => name.replace(/^\/+/, "");

function serve(folder, { hold = {}, refuse = [] } = {}) {
  const root = fs.realpathSync(path.resolve(folder));
  const held = new Map(Object.entries(hold).map(([name, wait]) => [bare(name), wait]));
  const timers = new Set();
  const inside = (file) => file === root || file.startsWith(root + path.sep);

  const server = http.createServer((request, response) => {
    const answer = (status, words) => {
      response.writeHead(status, { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" });
      response.end(request.method === "HEAD" ? undefined : words);
    };
    if (request.method !== "GET" && request.method !== "HEAD") return answer(405, "GET and HEAD only");
    let name;
    try {
      name = decodeURIComponent(new URL(request.url, "http://127.0.0.1").pathname);
    } catch (error) {
      return answer(400, "a bad path");
    }
    if (name.endsWith("/")) name += "index.html";
    const relative = bare(name);
    const file = path.resolve(root, relative);
    if (!inside(file) || refuse.some((suffix) => relative.endsWith(suffix))) return answer(404, "not found");
    let real;
    try {
      real = fs.realpathSync(file);
      if (!inside(real) || !fs.statSync(real).isFile()) return answer(404, "not found");
    } catch (error) {
      return answer(404, "not found");
    }
    const wait = held.get(relative);
    if (wait === "never") return undefined;   // never answered; close() ends the connection
    const send = () => {
      const suffix = path.extname(real);
      let body = fs.readFileSync(real);
      const headers = { "Content-Type": TYPES[suffix] || "application/octet-stream",
        "Cache-Control": wait === undefined ? "max-age=300" : "no-store" };
      if (SQUEEZED.has(suffix) && /\bgzip\b/.test(request.headers["accept-encoding"] || "")) {
        body = zlib.gzipSync(body);
        headers["Content-Encoding"] = "gzip";
        headers.Vary = "Accept-Encoding";
      }
      headers["Content-Length"] = body.length;
      response.writeHead(200, headers);
      response.end(request.method === "HEAD" ? undefined : body);
    };
    if (typeof wait === "number" && wait > 0) {
      const timer = setTimeout(() => { timers.delete(timer); send(); }, wait);
      timers.add(timer);
    } else {
      send();
    }
    return undefined;
  });

  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        origin: `http://127.0.0.1:${port}`,
        close: () => new Promise((done) => {
          for (const timer of timers) clearTimeout(timer);
          timers.clear();
          server.close(() => done());
          server.closeAllConnections();
        }),
      });
    });
  });
}

module.exports = { serve, TYPES };
