"use strict";
/* A headless Chrome for the frames tool (the site's motion, q62), spoken to over its DevTools protocol with Node's own
   WebSocket (a global from Node 22). Never a person's own Chrome profile: every launch names a new, empty profile
   folder, which the caller makes and removes.

   launch({chrome, profile}) -> Promise<{send, on, open, close, version}>
     chrome   the browser's path: CHROME in the environment, else Google Chrome's place on a Mac
     profile  a new folder for Chrome's profile (--user-data-dir)
   Chrome is started with --headless --remote-debugging-port=0 --user-data-dir=<profile> --no-first-run
   --no-default-browser-check --hide-scrollbars --mute-audio --disable-gpu-rasterization and QUIET (with
   --use-mock-keychain on a Mac), and its DevTools address is read from the "DevTools listening on" line of its stderr.
   Without the GPU drawing the page's tiles, two shots of one page are the same (Chrome 158, 2026-12-06: with it, a
   rounded corner's edge pixels now and then came out otherwise, and two runs of 72 shots of one build differed in 2;
   without it, none). QUIET turns down Chrome's own background traffic (component updates, sync, pings, metrics and
   domain reliability reports) and makes every host name but 127.0.0.1 unresolvable, so what is left fails before it
   leaves the Mac (Chrome 158, 2026-12-06: with the first six alone it still reached accounts.google.com,
   clients2.google.com, optimizationguide-pa.googleapis.com, www.google.com and www.gstatic.com; with the resolver
   rule each of those failed on its name, and the only sockets open were 127.0.0.1's). --use-mock-keychain asks
   Chrome for a mock keychain in place of the Mac's login keychain: the switch's purpose, not measured here.

     send(method, params, sessionId) -> Promise<result>   one DevTools command; a page's when sessionId names one, the
                                                         browser's without; an error answer rejects, as does no answer
                                                         in WAIT ms
     on(event, handler) -> off()                         handler(params, sessionId) on each such event
     open(url, {context}) -> Promise<sessionId>          a new tab (in the browser context `context`, if given),
                                                         attached in flat mode, sent to url unless it is about:blank
     shut(sessionId)                                     closes that tab
     close()                                             ends Chrome; resolves once its process has exited
     kill()                                              ends Chrome at once (SIGKILL), for a stop that cannot wait
     version                                             Chrome's version, "158.0.8127.108" */
const { spawn } = require("child_process");

const MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const WAIT = 60000;        // ms: Chrome's DevTools line, and the answer to any one command
const LISTENING = /DevTools listening on (ws:\/\/\S+)/;
const QUIET = ["--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-pings",
  "--metrics-recording-only", "--disable-domain-reliability",
  "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"];

function launch({ chrome, profile } = {}) {
  if (!profile) return Promise.reject(new Error("cdp.js: launch needs a new profile folder"));
  const path = chrome || process.env.CHROME || MAC_CHROME;
  const args = ["--headless", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
    "--no-default-browser-check", "--hide-scrollbars", "--mute-audio", "--disable-gpu-rasterization", ...QUIET,
    ...(process.platform === "darwin" ? ["--use-mock-keychain"] : []), "about:blank"];
  const child = spawn(path, args, { stdio: ["ignore", "ignore", "pipe"] });
  const exited = new Promise((resolve) => child.once("exit", resolve));
  const killAtExit = () => { if (child.exitCode === null && child.signalCode === null) child.kill("SIGKILL"); };
  process.once("exit", killAtExit);
  let said = "";
  child.stderr.setEncoding("utf8");
  return new Promise((resolve, reject) => {
    let settled = false;
    const fail = (error) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      killAtExit();
      reject(error);
    };
    const timer = setTimeout(() => fail(new Error(`cdp.js: no DevTools line from Chrome in ${WAIT / 1000} s`)), WAIT);
    child.once("error", (error) => fail(new Error(`cdp.js: Chrome did not start (${path}): ${error.message}`)));
    child.once("exit", (code, signal) => fail(new Error(`cdp.js: Chrome ended (${code === null ? signal : code}) `
      + `before its DevTools line: ${said.slice(-400)}`)));
    child.stderr.on("data", (chunk) => {   // read to the end, so Chrome never blocks on a full pipe
      said = (said + chunk).slice(-4000);
      const found = settled ? null : LISTENING.exec(said);
      if (found === null) return;
      settled = true;
      clearTimeout(timer);
      connect(found[1], child, exited, killAtExit).then(resolve, (error) => { killAtExit(); reject(error); });
    });
  });
}

function connect(address, child, exited, killAtExit) {
  const socket = new WebSocket(address);
  const pending = new Map();
  const handlers = new Map();
  const targets = new Map();   // sessionId -> targetId
  let next = 1;
  let gone = null;

  function send(method, params = {}, sessionId) {
    if (gone !== null) return Promise.reject(new Error(`cdp.js: ${method}: ${gone}`));
    const id = next++;
    const message = sessionId ? { id, method, params, sessionId } : { id, method, params };
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(id);
        reject(new Error(`cdp.js: ${method} had no answer in ${WAIT / 1000} s`));
      }, WAIT);
      pending.set(id, { resolve, reject, timer, method });
      socket.send(JSON.stringify(message));
    });
  }

  function on(event, handler) {
    if (!handlers.has(event)) handlers.set(event, new Set());
    handlers.get(event).add(handler);
    return () => handlers.get(event).delete(handler);
  }

  function ended(reason) {
    gone = reason;
    for (const [id, waiting] of pending) {
      clearTimeout(waiting.timer);
      waiting.reject(new Error(`cdp.js: ${waiting.method}: ${reason}`));
      pending.delete(id);
    }
  }

  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (message.id !== undefined) {
      const waiting = pending.get(message.id);
      if (waiting === undefined) return;
      pending.delete(message.id);
      clearTimeout(waiting.timer);
      if (message.error) waiting.reject(new Error(`cdp.js: ${waiting.method}: ${message.error.message}`));
      else waiting.resolve(message.result);
      return;
    }
    for (const handler of handlers.get(message.method) || []) handler(message.params, message.sessionId);
  });
  socket.addEventListener("close", () => ended("the DevTools socket closed"));

  async function open(url = "about:blank", { context } = {}) {
    const { targetId } = await send("Target.createTarget",
      context ? { url: "about:blank", browserContextId: context } : { url: "about:blank" });
    const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
    targets.set(sessionId, targetId);
    if (url !== "about:blank") await send("Page.navigate", { url }, sessionId);
    return sessionId;
  }

  async function shut(sessionId) {
    const targetId = targets.get(sessionId);
    targets.delete(sessionId);
    if (targetId !== undefined) await send("Target.closeTarget", { targetId }).catch(() => {});
  }

  async function close() {
    await send("Browser.close").catch(() => {});   // the socket may close before the answer comes
    const late = setTimeout(killAtExit, 10000);
    await exited;
    clearTimeout(late);
    process.removeListener("exit", killAtExit);
    try { socket.close(); } catch (error) { /* closed already */ }
  }

  return new Promise((resolve, reject) => {
    socket.addEventListener("open", async () => {
      try {
        const { product } = await send("Browser.getVersion");
        resolve({ send, on, open, shut, close, kill: killAtExit, version: product.split("/").pop() });
      } catch (error) {
        reject(error);
      }
    }, { once: true });
    socket.addEventListener("error", () => reject(new Error(`cdp.js: no DevTools connection at ${address}`)),
      { once: true });
  });
}

module.exports = { launch, MAC_CHROME };
