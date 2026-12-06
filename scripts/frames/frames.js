"use strict";
/* The frames tool (the site's motion, q62; docs/site-motion-plan.md, Task 0.2; the runbook: docs/operations.md, "The
   frames check, before a site deploy"): the evidence before a site deploy, from a headless Chrome over its DevTools
   protocol (cdp.js) reading a build served on 127.0.0.1 (serve.js). Plain Node 22.2 or newer, no package.

   node scripts/frames/frames.js <command> ...   prints JSON and exits 0 when its check passes, 1 when it fails; exits
                                                 2, with a message on standard error and no JSON, when it could not run
                                                 (a wrong argument, Chrome or the page not reached, the tool's own
                                                 crash); stopped (SIGINT 130, SIGTERM 143), it ends Chrome and removes
                                                 the folders it made first

   selfcheck   the tool's own test, before each use: a page it writes in the scratch folder (four coloured squares, a
               CSS animation of 1 s, a script held 300 ms, two small charts) read in both themes, with reduce motion
               and print as set, the animation paused at its start and seeked to its end, the held script run after
               the first paint, the trace's frames split where it runs, a chart's line the script takes away named a
               fall and one it leaves passed; a 26,000-pixel page shot whole, in slices; the trace's judging on four
               runs made by hand (a hairline's column flickering out, a chart that moves as the fonts come in, a
               first paint after the arrangement: none a fall; a chart hidden right after the arrangement: a fall);
               diff on two folders of tiny shots; the server's holds and refusals; a paint and a perf load. Prints
               Chrome's version.
   shots --site <folder> --pages <p,...> --out <folder> [--widths 320,390,1280] [--themes light,dark]
         [--modes motion,reduce,print,noscript] [--at 0,mid,end] [--fonts off] [--script 0|<ms>|never]
         [--boxes <css,...>]
               a full-page PNG a shot, <page>-<width>-<theme>-<mode>-<at>.png (the page's "/" as "_", no ".html"), at a
               device scale factor of 1, so a shot's pixel is a CSS pixel (a page taller than SLICE pixels shot in
               slices and joined); motion shots at each --at (every animation
               paused at its start, then seeked to 0, half the longest and its end), the other modes one shot each,
               every animation held at its start; each shot taken again until two captures in a row agree (at most
               five); shots.json names each, its tries, Chrome's version and each shot's box (in the page, [x, y,
               width, height]) of every element --boxes names (by default #reproduce, the method page's fingerprint
               section; null where the page has none). Fails when a shot never steadies
   diff <before> <after> [--out <folder>] [--ignore <page>#<id>] ...
               each pair of shots of one name: the pixels that differ, leaving out those inside an ignored element's
               box (from shots.json; the box must be the same in both, else that shot differs); a difference image for
               each that differs (in --out, by default <after>-diff); the names in one folder alone. Fails when any
               shot differs or is in one folder alone
   trace --site <folder> --page <p> --script 0|300|3000|never --viewport <w>x<h> [--anchor <id>] [--scroll <px>]
         [--pick <key>] [--theme light|dark] [--out <folder>]
               the screencast from the navigation to 3 s after the later of the page's load and the script's
               arrangement (the time <html> gains "js"), and a viewport shot then as the last frame (Chrome sends a
               frame only when the picture changes); each frame tied to the page's own animation frame by its
               timestamp; frames before the first paint left out. Before the arrangement each chart in the first
               frame is judged, from UNSURE frame intervals after it (after the first paint, when that comes later)
               each chart shown and on screen just after it, the frames between judged by neither (their counts
               under each box are reported); each frame by the chart's box in that frame's own record. Each judged
               chart's line pixels per frame. Fails on a fall (checks.js falls, the plot's height and HAIRLINE pixels
               as allowance), a last frame unlike the still page's (settled, share 0.01, the page with reduce motion
               on), or no chart judged. A chart judged
               on both sides with one size and wholly on screen in the last frame before and the first after is
               compared across the arrangement, so a line lost there is a fall; one whose box changes size (the two
               columns from 64rem) or that is not wholly on screen has the first frame after as a break (each chart's
               break and why in the JSON). --out keeps the frames
   boxes --site <folder> --page <p> --selector <css> [--widths 320,390,1280] [--fonts off]
               each matched element's box with every animation paused at its start; fails when one crosses the
               viewport's left or right edge
   paint --site <folder> --page <p> [--runs 10] [--slow] [--viewport 390x844]
               the medians of the cold loads (a fresh browser context each) and the warm loads of first paint, first
               contentful paint and largest contentful paint, in ms from the page's own performance entries; --slow:
               150 ms latency, 1.6 Mb/s down, 750 kb/s up, the processor four times slower. Fails when a load gives
               no figure
   perf --site <folder> --page <p> --out <file> [--drag <selector>] [--viewport 390x844]
               a performance trace from the navigation to 3 s, a JSON file DevTools' Performance panel opens (Load
               profile), and its Layout and Paint events and the page's main-thread busy time in the first 2 s;
               --drag moves a touch pointer sideways across the element after the load

   A viewport under 768 pixels is a phone's: mobile, touch. Each load of shots, trace and boxes is in a browser context
   of its own, so nothing a page stores (a store page's pick), no cookie and no cache reaches another load. Chrome's path: CHROME, else Google Chrome's on a Mac. The
   scratch folder (Chrome's profile for each run, a new folder removed after it, and the selfcheck's page):
   FRAMES_SCRATCH, else the system's temporary folder. The pages are served from 127.0.0.1 alone, and Chrome resolves
   no host name but 127.0.0.1, so its own background requests fail before they leave the Mac (cdp.js's QUIET). */
const fs = require("fs");
const os = require("os");
const path = require("path");
const { launch } = require("./cdp");
const { serve } = require("./serve");
const { decode, encode } = require("./png");
const { differing, linePixels, falls, settled } = require("./checks");

const SCRATCH = process.env.FRAMES_SCRATCH || os.tmpdir();
const PHONE = 768;              // a viewport narrower than this is a phone's: mobile, touch
const HEIGHTS = { phone: 844, desk: 800 };   // the viewport's height for shots and boxes
const SCRIPT = "search.js";     // the site's one script, held as --script asks
const TOLERANCE = 8;            // a line pixel's distance from the theme's ink or sale green, on each channel
const SHARE = 0.01;             // the last frame's line pixels within this share of the still page's
// A fall's allowance is the plot's height and HAIRLINE pixels more: a trace's 1-pixel ink hairline, the plot's height
// less one, flickers between one whole column of pixels and a blend counted as none, and blends 2 or 3 of the line's
// own pixels as it does (measured on Task 0.3's stylesheet-first proof, 2026-12-06: falls of 201 and 202 pixels in a
// 200-pixel plot as a correct trace ended, in 17 runs at 1,280 pixels; none with the hairline drawn magenta). A line
// lost is hundreds to thousands of pixels.
const HAIRLINE = 10;
const AFTER = 3000;             // ms of frames after the later of the page's load and the script's arrangement
const SETTLE = 300;             // ms let pass after a page is ready, before a shot
// Every shot is taken again STEADY_WAIT ms later until two in a row agree, at most STEADY_TRIES times, a guard: with
// the GPU drawing the page's tiles, Chrome now and then drew a rounded corner's edge pixels otherwise (measured on
// Chrome 158, 2026-12-06: of 12 captures of one product page 250 ms apart, the third unlike the rest by 49 pixels),
// which cdp.js now turns off (--disable-gpu-rasterization). shots.json counts each shot's tries.
const STEADY_WAIT = 250;
const STEADY_TRIES = 5;
const WAIT = 30000;             // ms a page has to be ready, beyond its script's hold
const WORLD = "frames";         // the observing script's own world: the page's scripts never see it
const PERF_SPAN = 3000;         // ms of a performance trace from the navigation
const PERF_SUMMARY = 2000;      // ms from the navigation that its summary covers
const SLOW = { latency: 150, downloadThroughput: 1600000 / 8, uploadThroughput: 750000 / 8, cpu: 4 };   // bytes/s
const CATEGORIES = ["-*", "devtools.timeline", "disabled-by-default-devtools.timeline",
  "disabled-by-default-devtools.timeline.frame", "disabled-by-default-devtools.screenshot", "toplevel",
  "blink.console", "blink.user_timing", "latencyInfo", "loading", "v8.execute",
  "disabled-by-default-devtools.timeline.stack", "disabled-by-default-v8.cpu_profiler"];

class Usage extends Error {}

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const list = (text) => String(text).split(",").map((each) => each.trim()).filter(Boolean);
const round = (value) => (value === null ? null : Math.round(value * 10) / 10);

function numbers(text, name) {
  return list(text).map((each) => {
    if (!/^\d+$/.test(each)) throw new Usage(`--${name}: "${each}" is not a whole number`);
    return Number(each);
  });
}

function oneOf(values, allowed, name) {
  for (const value of values) {
    if (!allowed.includes(value)) throw new Usage(`--${name}: "${value}" is not one of ${allowed.join(", ")}`);
  }
  return values;
}

function viewportOf(text) {
  const found = /^(\d+)x(\d+)$/.exec(text || "");
  if (found === null) throw new Usage(`--viewport: "${text}" is not <width>x<height>`);
  return [Number(found[1]), Number(found[2])];
}

function scriptOf(text) {
  if (text === "never") return "never";
  if (!/^\d+$/.test(text)) throw new Usage(`--script: "${text}" is not 0, a number of ms or never`);
  return Number(text);
}

const holdOf = (script) => (script === 0 ? {} : { [SCRIPT]: script });
const slug = (page) => page.replace(/\.html$/, "").replace(/\//g, "_");

// The command line: <command>, then words and --name value pairs (--slow alone); --ignore may come more than once.
function parse(argv) {
  const [command, ...rest] = argv;
  const words = [];
  const options = { ignore: [] };
  for (let at = 0; at < rest.length; at += 1) {
    const word = rest[at];
    if (!word.startsWith("--")) {
      words.push(word);
      continue;
    }
    const name = word.slice(2);
    if (name === "slow") {
      options.slow = true;
      continue;
    }
    if (rest[at + 1] === undefined) throw new Usage(`--${name} needs a value`);
    at += 1;
    if (name === "ignore") options.ignore.push(rest[at]);
    else options[name] = rest[at];
  }
  return { command, words, options };
}

function allow(options, names, words = []) {
  if (words.length) throw new Usage(`"${words[0]}" is not an option; options are --name value`);
  for (const name of Object.keys(options)) {
    if (name === "ignore" && options.ignore.length === 0) continue;
    if (!names.includes(name)) throw new Usage(`--${name} is not an option of this command`);
  }
}

function need(options, name) {
  if (options[name] === undefined) throw new Usage(`--${name} is needed`);
  return options[name];
}

// What a stop must undo: each running Chrome, and each folder or file a run made in the scratch folder.
const browsers = new Set();
const leftovers = new Set();
const remove = (made) => fs.rmSync(made, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });

function stop(code) {   // a signal or a crash: no finally runs after process.exit, so this cleans up first
  for (const browser of browsers) browser.kill();
  for (const made of leftovers) remove(made);
  process.exit(code);
}

// Chrome, with a new profile folder in the scratch folder, removed after it.
async function withChrome(run) {
  fs.mkdirSync(SCRATCH, { recursive: true });
  const profile = fs.mkdtempSync(path.join(SCRATCH, "chrome-"));
  leftovers.add(profile);
  let browser = null;
  try {
    browser = await launch({ profile });
    browsers.add(browser);
    return await run(browser);
  } finally {
    if (browser !== null) {
      await browser.close();
      browsers.delete(browser);
    }
    remove(profile);
    leftovers.delete(profile);
  }
}

async function withServer(folder, options, run) {
  if (!fs.existsSync(folder) || !fs.statSync(folder).isDirectory()) throw new Usage(`no folder ${folder}`);
  const server = await serve(folder, options);
  try {
    return await run(server.origin);
  } finally {
    await server.close();
  }
}

// A new tab, emulated before anything loads: its size at a device scale factor of 1 (mobile and touch under 768
// pixels), its colour scheme and reduce-motion setting, print media, the script disabled; with `freeze`, every
// animation held at its start (the Animation domain's playback rate 0), each one's id kept to seek it.
// With `fresh`, the tab is in a browser context of its own, made for it and removed with it, so no storage, cookie or
// cache passes from one load to the next: a store page remembers its store in local storage (search.js's writePick),
// and a product page loaded after it in the same context would open that store's part, not the one a visitor with no
// store picked sees (the first) (step 1's review, 2026-12-06: every product page shot after store/ramilevy.html).
async function tabFor(browser, { width, height, theme = "light", reduce = false, print = false, noscript = false,
  freeze = false, context, fresh = false } = {}) {
  const own = fresh ? (await browser.send("Target.createBrowserContext", {})).browserContextId : null;
  const session = await browser.open("about:blank", { context: own || context });
  const offs = [];
  const tab = {
    session, width, height, animations: new Map(),
    send: (method, params) => browser.send(method, params, session),
    listen: (event, handler) => offs.push(browser.on(event, (params, from) => {
      if (from === session) handler(params);
    })),
    done: async () => {
      for (const off of offs) off();
      await browser.shut(session);
      if (own) await browser.send("Target.disposeBrowserContext", { browserContextId: own }).catch(() => {});
    },
  };
  await tab.send("Page.enable");
  const mobile = width < PHONE;
  await tab.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
  await tab.send("Emulation.setTouchEmulationEnabled",
    mobile ? { enabled: true, maxTouchPoints: 5 } : { enabled: false });
  await tab.send("Emulation.setEmulatedMedia", { media: print ? "print" : "", features: [
    { name: "prefers-color-scheme", value: theme },
    { name: "prefers-reduced-motion", value: reduce ? "reduce" : "no-preference" }] });
  if (noscript) await tab.send("Emulation.setScriptExecutionDisabled", { value: true });
  if (freeze) {
    // An id is kept after its animation is cancelled: pausing one swaps in a paused copy under the same id.
    tab.listen("Animation.animationStarted", ({ animation }) => tab.animations.set(animation.id, animation));
    await tab.send("Animation.enable");
    await tab.send("Animation.setPlaybackRate", { playbackRate: 0 });
  }
  return tab;
}

async function evaluate(tab, expression, contextId) {
  const params = { expression, returnByValue: true, awaitPromise: true };
  if (contextId !== undefined) params.contextId = contextId;
  const { result, exceptionDetails } = await tab.send("Runtime.evaluate", params);
  if (exceptionDetails) {
    const said = exceptionDetails.exception ? exceptionDetails.exception.description : exceptionDetails.text;
    throw new Error(`the page threw: ${said}`);
  }
  return result.value;
}

async function navigate(tab, url) {
  const { errorText } = await tab.send("Page.navigate", { url });
  if (errorText) throw new Error(`${url} was not reached: ${errorText}`);
}

// A page is ready once it has loaded (parsed alone when its script never comes), its fonts are in (or refused) and,
// when its script runs, the script has arranged it (<html> holds "js").
async function ready(tab, { script, noscript }) {
  const parts = [script === "never" ? 'document.readyState !== "loading"' : 'document.readyState === "complete"',
    'document.fonts.status === "loaded"'];
  if (script !== "never" && !noscript) parts.push('document.documentElement.classList.contains("js")');
  const expression = parts.join(" && ");
  const allowed = WAIT + (typeof script === "number" ? script : 0);
  const limit = Date.now() + allowed;
  while (!(await evaluate(tab, expression))) {
    if (Date.now() > limit) {
      const state = await evaluate(tab,
        '[document.readyState, document.fonts.status, document.documentElement.className].join(" / ")');
      throw new Error(`${tab.url}: not ready in ${allowed / 1000} s (${state}; wanted ${expression})`);
    }
    await delay(50);
  }
  await delay(SETTLE);
}

// The time every held animation ends: its delay, its iterations' durations and its end delay; the longest of them.
function longest(animations) {
  let end = 0;
  for (const { source } of animations.values()) {
    if (!source) continue;
    const iterations = Number.isFinite(source.iterations) ? source.iterations : 1;
    end = Math.max(end, (source.delay || 0) + (source.duration || 0) * iterations + (source.endDelay || 0));
  }
  return end;
}

async function seek(tab, time) {
  const ids = [...tab.animations.keys()];
  if (ids.length === 0) return;
  try {
    await tab.send("Animation.setPaused", { animations: ids, paused: true });
    await tab.send("Animation.seekAnimations", { animations: ids, currentTime: time });
  } catch (error) {   // one id gone with its element: the rest one by one
    for (const id of ids) {
      await tab.send("Animation.setPaused", { animations: [id], paused: true }).catch(() => {});
      await tab.send("Animation.seekAnimations", { animations: [id], currentTime: time }).catch(() => {});
    }
  }
}

// The whole page, a page taller than SLICE pixels in slices of SLICE joined: one capture of a page past 16,384 pixels
// repeats the page's top below 16,384 (Chrome 158, 2026-12-06: in the method page's shot at 320, 26,794 high, each
// of the 10,410 rows below 16,384 was the row 16,384 above it). The selfcheck holds a 26,000-pixel page.
const SLICE = 8192;

async function fullPage(tab) {
  const { cssContentSize } = await tab.send("Page.getLayoutMetrics");
  const width = Math.max(tab.width, Math.ceil(cssContentSize.width));
  const height = Math.max(1, Math.ceil(cssContentSize.height));
  const capture = async (y, h) => Buffer.from((await tab.send("Page.captureScreenshot",
    { format: "png", captureBeyondViewport: true, clip: { x: 0, y, width, height: h, scale: 1 } })).data, "base64");
  if (height <= SLICE) return capture(0, height);
  const rgba = Buffer.alloc(width * height * 4);
  for (let y = 0; y < height; y += SLICE) {
    const h = Math.min(SLICE, height - y);
    const slice = decode(await capture(y, h));
    if (slice.width !== width || slice.height !== h) {
      throw new Error(`a slice of ${slice.width} x ${slice.height} pixels, not ${width} x ${h}`);
    }
    slice.rgba.copy(rgba, y * width * 4);
  }
  return encode({ width, height, rgba });
}

async function steadyShot(tab) {
  let png = await fullPage(tab);
  for (let tries = 2; tries <= STEADY_TRIES; tries += 1) {
    await delay(STEADY_WAIT);
    const again = await fullPage(tab);
    if (again.equals(png)) return { png, tries };
    png = again;
  }
  return { png, tries: STEADY_TRIES, steady: false };
}

async function viewportShot(tab) {
  const { data } = await tab.send("Page.captureScreenshot", { format: "png" });
  return Buffer.from(data, "base64");
}

// Each named element's box in the page ([x, y, width, height], the scroll added), null where there is none.
function boxesOf(tab, selectors) {
  return evaluate(tab, `(${(names) => {
    const out = {};
    for (const name of names) {
      const element = document.querySelector(name);
      if (element === null) {
        out[name] = null;
        continue;
      }
      const box = element.getBoundingClientRect();
      out[name] = [box.x + window.scrollX, box.y + window.scrollY, box.width, box.height];
    }
    return out;
  }})(${JSON.stringify(selectors)})`);
}

// shots

async function shots(words, options) {
  allow(options, ["site", "pages", "out", "widths", "themes", "modes", "at", "fonts", "script", "boxes"], words);
  const site = path.resolve(need(options, "site"));
  const pages = list(need(options, "pages"));
  const out = path.resolve(need(options, "out"));
  const widths = numbers(options.widths || "320,390,1280", "widths");
  const themes = oneOf(list(options.themes || "light,dark"), ["light", "dark"], "themes");
  const modes = oneOf(list(options.modes || "motion,reduce,print,noscript"), ["motion", "reduce", "print", "noscript"],
    "modes");
  const ats = oneOf(list(options.at || "0,mid,end"), ["0", "mid", "end"], "at");
  const fonts = oneOf([options.fonts || "on"], ["on", "off"], "fonts")[0];
  const script = scriptOf(options.script || "0");
  const selectors = list(options.boxes || "#reproduce");
  fs.mkdirSync(out, { recursive: true });
  const taken = [];
  const version = await withServer(site, { hold: holdOf(script), refuse: fonts === "off" ? [".woff2"] : [] },
    (origin) => withChrome(async (browser) => {
      for (const page of pages) for (const width of widths) for (const theme of themes) for (const mode of modes) {
        const height = width < PHONE ? HEIGHTS.phone : HEIGHTS.desk;
        const noscript = mode === "noscript";
        const tab = await tabFor(browser, { width, height, theme, reduce: mode === "reduce", print: mode === "print",
          noscript, freeze: true, fresh: true });
        tab.url = `${origin}/${page}`;
        await navigate(tab, tab.url);
        await ready(tab, { script, noscript });
        const end = longest(tab.animations);
        for (const at of mode === "motion" ? ats : ["0"]) {
          const time = at === "0" ? 0 : at === "mid" ? end / 2 : end;
          await seek(tab, time);
          const shot = await steadyShot(tab);
          const name = `${slug(page)}-${width}-${theme}-${mode}-${at}.png`;
          fs.writeFileSync(path.join(out, name), shot.png);
          const { width: w, height: h } = decodeSize(shot.png);
          const entry = { name, page, width, theme, mode, at, time, animations: tab.animations.size, size: [w, h],
            boxes: await boxesOf(tab, selectors) };
          entry.tries = shot.tries;
          if (shot.steady === false) entry.steady = false;
          taken.push(entry);
        }
        await tab.done();
      }
      return browser.version;
    }));
  const report = { chrome: version, site, script: String(script), fonts, boxes: selectors, shots: taken };
  fs.writeFileSync(path.join(out, "shots.json"), JSON.stringify(report, null, 2) + "\n");
  const unsteady = taken.filter((shot) => shot.steady === false).map((shot) => shot.name);
  return { ok: unsteady.length === 0, report: { chrome: version, out, shots: taken.length,
    retaken: taken.filter((shot) => shot.tries > 2).length, unsteady } };
}

function decodeSize(png) {   // the IHDR's width and height, without reading the pixels
  return { width: png.readUInt32BE(16), height: png.readUInt32BE(20) };
}

// diff

function readShots(folder) {
  const file = path.join(folder, "shots.json");
  if (!fs.existsSync(file)) throw new Usage(`no shots.json in ${folder}`);
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function blank(image, box) {   // the box's pixels, any part of a pixel it covers, set to nothing (all four channels 0)
  const [x, y, w, h] = box;
  for (let row = Math.max(0, Math.floor(y)); row < Math.min(image.height, Math.ceil(y + h)); row += 1) {
    for (let column = Math.max(0, Math.floor(x)); column < Math.min(image.width, Math.ceil(x + w)); column += 1) {
      image.rgba.fill(0, (row * image.width + column) * 4, (row * image.width + column) * 4 + 4);
    }
  }
}

// The after shot faded to a fifth of its strength, each differing pixel magenta; where the two sizes differ, the
// larger of each, a pixel in one image alone counting as differing.
function differenceImage(a, b) {
  const width = Math.max(a.width, b.width);
  const height = Math.max(a.height, b.height);
  const rgba = Buffer.alloc(width * height * 4);
  let count = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const at = (y * width + x) * 4;
      const inA = x < a.width && y < a.height;
      const inB = x < b.width && y < b.height;
      const pa = inA ? (y * a.width + x) * 4 : -1;
      const pb = inB ? (y * b.width + x) * 4 : -1;
      const same = inA && inB && a.rgba[pa] === b.rgba[pb] && a.rgba[pa + 1] === b.rgba[pb + 1]
        && a.rgba[pa + 2] === b.rgba[pb + 2] && a.rgba[pa + 3] === b.rgba[pb + 3];
      if (!same) {
        count += 1;
        rgba.set([255, 0, 255, 255], at);
      } else {
        for (let c = 0; c < 3; c += 1) rgba[at + c] = 255 - Math.round((255 - b.rgba[pb + c]) / 5);
        rgba[at + 3] = 255;
      }
    }
  }
  return { image: { width, height, rgba }, count };
}

function sameBox(a, b) {
  return Array.isArray(a) && Array.isArray(b) && a.length === 4 && a.every((value, at) => value === b[at]);
}

async function diff(words, options) {
  allow(options, ["out", "ignore"]);
  if (words.length !== 2) throw new Usage("diff takes two folders, <before> <after>");
  const [before, after] = words.map((each) => path.resolve(each));
  const out = path.resolve(options.out || `${after.replace(/\/+$/, "")}-diff`);
  const ignored = options.ignore.map((each) => {
    const found = /^(.+)#([^#]+)$/.exec(each);
    if (found === null) throw new Usage(`--ignore: "${each}" is not <page>#<id>`);
    return { page: found[1], key: `#${found[2]}` };
  });
  const a = readShots(before);
  const b = readShots(after);
  const byName = (shots) => new Map(shots.shots.map((shot) => [shot.name, shot]));
  const [inA, inB] = [byName(a), byName(b)];
  const differ = [];
  let same = 0;
  for (const [name, shotA] of inA) {
    const shotB = inB.get(name);
    if (shotB === undefined) continue;
    const imageA = decode(fs.readFileSync(path.join(before, name)));
    const imageB = decode(fs.readFileSync(path.join(after, name)));
    const found = { name };
    const moved = [];
    for (const { page, key } of ignored) {
      if (page !== shotA.page) continue;
      const boxA = shotA.boxes ? shotA.boxes[key] : undefined;
      const boxB = shotB.boxes ? shotB.boxes[key] : undefined;
      if (!sameBox(boxA, boxB)) moved.push({ ignored: `${page}${key}`, before: boxA || null, after: boxB || null });
      else {
        blank(imageA, boxA);
        blank(imageB, boxB);
      }
    }
    if (moved.length) found.ignoredBoxNotTheSame = moved;
    if (imageA.width !== imageB.width || imageA.height !== imageB.height) {
      found.sizes = [[imageA.width, imageA.height], [imageB.width, imageB.height]];
    } else if (!moved.length) {
      const { count, first } = differing(imageA, imageB);
      if (count === 0) {
        same += 1;
        continue;
      }
      Object.assign(found, { count, first });
    }
    const { image, count } = differenceImage(imageA, imageB);
    if (found.count === undefined) found.count = count;
    fs.mkdirSync(out, { recursive: true });
    found.image = path.join(out, name);
    fs.writeFileSync(found.image, encode(image));
    differ.push(found);
  }
  const onlyBefore = [...inA.keys()].filter((name) => !inB.has(name));
  const onlyAfter = [...inB.keys()].filter((name) => !inA.has(name));
  const report = { before, after, chrome: { before: a.chrome, after: b.chrome }, ignored: options.ignore,
    compared: same + differ.length, same, differ, onlyBefore, onlyAfter };
  if (a.chrome !== b.chrome) report.note = "the two folders' shots are of two Chrome versions";
  return { ok: differ.length === 0 && onlyBefore.length === 0 && onlyAfter.length === 0, report };
}

// trace

// The observing script, run in the tool's own world at each document's start: it reads and records, and changes
// nothing a page's scripts or its pixels could see. Times are epoch ms (the page's timeOrigin plus its clock). Each
// chart's plot box is in the page (the scroll added), so a frame's own scroll offset places it in that frame. Its
// animation-frame callback runs in every frame the page draws, before the frame's style, layout and paint, which no
// script can come between; so each record says what that frame shows: the arrangement done or not yet, and each
// chart's box. A screencast frame's timestamp is the begin time of the frame it shows, the time its callback is given
// (measured on Chrome 158, 2026-12-06: equal within 0.1 ms), which ties each screencast frame to its record.
function observe() {
  const now = () => performance.timeOrigin + performance.now();
  const seen = { rafs: [], arranged: null, after: null, interactive: null, loaded: null, paint: null, stop: false };
  const charts = () => Array.from(document.querySelectorAll(".chart .plot"), (plot) => {
    const box = plot.getBoundingClientRect();
    const part = plot.closest("section[data-column]");
    return { box: [box.x + window.scrollX, box.y + window.scrollY, box.width, box.height],
      shown: plot.getClientRects().length > 0, column: part === null ? null : part.getAttribute("data-column") };
  });
  seen.charts = charts;
  window.__frames = seen;
  const tick = (time) => {
    if (seen.stop || seen.rafs.length >= 1200) return;
    seen.rafs.push({ time: performance.timeOrigin + time, arranged: seen.arranged !== null,
      scroll: [window.scrollX, window.scrollY], charts: document.body === null ? [] : charts() });
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  new MutationObserver(() => {   // delivered once the script that added "js" has finished: its arrangement done
    if (seen.arranged !== null || !document.documentElement.classList.contains("js")) return;
    seen.arranged = now();
    seen.after = { scroll: [window.scrollX, window.scrollY], charts: charts() };
  }).observe(document, { attributes: true, attributeFilter: ["class"], subtree: true });
  document.addEventListener("readystatechange", () => {
    if (document.readyState !== "loading" && seen.interactive === null) seen.interactive = now();
  });
  window.addEventListener("load", () => { seen.loaded = now(); });
  new PerformanceObserver((entries) => {
    for (const entry of entries.getEntries()) {
      if (entry.name === "first-paint") seen.paint = performance.timeOrigin + entry.startTime;
    }
  }).observe({ type: "paint", buffered: true });
}

function pickKeyOf(site) {
  const file = path.join(site, SCRIPT);
  const found = fs.existsSync(file) ? /const PICK_KEY = "([^"]+)";/.exec(fs.readFileSync(file, "utf8")) : null;
  if (found === null) throw new Usage(`--pick: ${file} names no PICK_KEY`);
  return found[1];
}

// One load of a page in a tab of its own, watched by the observing script: with `screencast`, every frame from the
// navigation (the reload with --scroll) to AFTER ms past the later of the load and the arrangement; without, a still
// viewport shot once the page is ready. With run.script "never" no arrangement comes: the page is ready once parsed
// and its fonts are in.
async function watch(browser, origin, run) {
  const tab = await tabFor(browser, { width: run.width, height: run.height, theme: run.theme, reduce: run.reduce,
    fresh: true });
  tab.url = `${origin}/${run.page}${run.anchor ? `#${run.anchor}` : ""}`;
  const { frameTree } = await tab.send("Page.getFrameTree");
  let world = null;
  tab.listen("Runtime.executionContextsCleared", () => { world = null; });
  tab.listen("Runtime.executionContextCreated", ({ context }) => {
    if (context.name === WORLD && context.auxData && context.auxData.frameId === frameTree.frame.id) world = context.id;
  });
  await tab.send("Runtime.enable");
  if (run.pick) {
    await tab.send("Page.addScriptToEvaluateOnNewDocument", { worldName: WORLD,
      source: `try { localStorage.setItem(${JSON.stringify(run.key)}, ${JSON.stringify(run.pick)}); } catch (e) {}` });
  }
  await tab.send("Page.addScriptToEvaluateOnNewDocument", { source: `(${observe})()`, worldName: WORLD });
  const hold = typeof run.script === "number" ? run.script : 0;
  const state = () => evaluate(tab, "({ arranged: __frames.arranged, loaded: __frames.loaded, "
    + "interactive: __frames.interactive, fonts: document.fonts.status })", world);

  async function arrive(start, old) {   // waits for the new document's world, then for the page to be ready
    let fontsAt = null;
    for (;;) {
      if (Date.now() - start > WAIT + hold) {
        throw new Error(`${tab.url}: not loaded and arranged in ${(WAIT + hold) / 1000} s`);
      }
      if (world !== null && world !== old) {
        const now = await state().catch(() => null);
        if (now !== null) {
          if (now.fonts === "loaded" && fontsAt === null) fontsAt = Date.now();
          if (run.script !== "never" && now.arranged !== null && now.loaded !== null) {
            return Math.max(now.arranged, now.loaded);
          }
          if (run.script === "never" && now.interactive !== null && fontsAt !== null) {
            return Math.max(now.interactive, fontsAt);
          }
        }
      }
      await delay(50);
    }
  }

  if (run.scroll) {
    await navigate(tab, tab.url);
    await arrive(Date.now(), null);
    await evaluate(tab, `window.scrollTo(0, ${Number(run.scroll)})`);
    await delay(300);
  }
  const frames = [];
  if (run.screencast) {
    tab.listen("Page.screencastFrame", ({ data, metadata, sessionId }) => {
      frames.push({ data, time: metadata.timestamp ? metadata.timestamp * 1000 : Date.now(),
        scroll: [metadata.scrollOffsetX || 0, metadata.scrollOffsetY || 0] });
      tab.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
    });
    await tab.send("Page.startScreencast", { format: "png", maxWidth: run.width, maxHeight: run.height,
      everyNthFrame: 1 });
  }
  const old = world;
  const start = Date.now();
  if (run.scroll) await tab.send("Page.reload", {});
  else await navigate(tab, tab.url);
  const base = await arrive(start, old);
  let still = null;
  if (run.screencast) {
    while (Date.now() < base + AFTER) await delay(50);
    await tab.send("Page.stopScreencast");
    // Chrome sends a frame only when the picture changes, so a page at rest sends none: the last frame is a shot of
    // the viewport at the end, tied to the animation frame of its moment.
    const scroll = await evaluate(tab, "[window.scrollX, window.scrollY]");
    const time = Date.now();
    frames.push({ data: (await viewportShot(tab)).toString("base64"), time, scroll, end: true });
  } else {
    await delay(SETTLE);
    still = decode(await viewportShot(tab));
  }
  await evaluate(tab, "__frames.stop = true", world);
  const seen = await evaluate(tab, "({ ...__frames, charts: undefined, now: __frames.charts(), "
    + "scroll: [window.scrollX, window.scrollY], colours: ['--ink', '--sale'].map((name) => "
    + "getComputedStyle(document.documentElement).getPropertyValue(name).trim()) })", world);
  await tab.done();
  return { frames, seen, still, start, base };
}

function colourOf(text) {
  const found = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(text || "");
  if (found === null) throw new Error(`the page's colour "${text}" is not a #rgb or #rrggbb`);
  const hex = found[1].length === 3 ? found[1].replace(/./g, "$&$&") : found[1];
  return [0, 2, 4].map((at) => parseInt(hex.slice(at, at + 2), 16));
}

const onScreen = ([x, y, w, h], [width, height]) => x < width && y < height && x + w > 0 && y + h > 0;
const wholly = ([x, y, w, h], [width, height]) => x >= 0 && y >= 0 && x + w <= width && y + h <= height;
const sameSize = (a, b) => Math.abs(a[2] - b[2]) < 0.5 && Math.abs(a[3] - b[3]) < 0.5;
const inFrame = (box, scroll) => [box[0] - scroll[0], box[1] - scroll[1], box[2], box[3]];

// Each screencast frame of the page's own document, tied to the record of the animation frame its timestamp names
// (the last record at or before it, with 1 ms of slack; frames from before the document's first record, of the blank
// tab or of the page before its reload, are left out), with its phase:
// - "blank": a frame before the page's first paint: one that begins more than two frame intervals before the
//   first-paint entry's time, or one of a single colour before the first that is not. Measured on Chrome 158
//   (2026-12-06): the first frame the screencast sends begins from 23 ms before that time to 8 ms after it, while a
//   frame begun 71 ms before it showed Chrome's own dark canvas (#121212, within the tolerance of the ink #111111);
// - "before": a frame begun before the first animation frame that saw the arrangement: its picture can only be older;
// - "unsure": a frame begun within UNSURE frame intervals after it. A frame's picture can lag its timestamp: with an
//   animation running on the compositor, frames are drawn from the last main-thread frame committed, measured up to
//   three intervals behind on Chrome 158 with the GPU not drawing tiles (2026-12-06; two with it, one with no
//   animation running), so the window keeps two intervals to spare. Such frames are judged by neither box;
//   when the first paint comes after the arrangement (the script before the first frame), the window runs from the
//   first paint instead: the first frames presented can show a picture committed before the script ran, though they
//   begin more than UNSURE intervals after it (measured on Task 0.3's proof with --script 0, 7 runs);
// - "after": every later frame, its picture surely the arranged page's.
// The selfcheck holds this on a page whose script turns a square from grey to black while an animation runs, and on
// a run made by hand whose first paint comes after the arrangement.
const UNSURE = 5;

function framesOf(moving, script) {
  const { rafs } = moving.seen;
  const tied = [];
  let at = 0;
  for (const frame of [...moving.frames].sort((x, y) => x.time - y.time)) {
    while (at + 1 < rafs.length && rafs[at + 1].time <= frame.time + 1) at += 1;
    if (rafs.length === 0 || rafs[at].time > frame.time + 1) continue;
    tied.push({ ...frame, raf: rafs[at] });
  }
  const gaps = rafs.slice(1).map((raf, n) => raf.time - rafs[n].time).sort((x, y) => x - y);
  const interval = gaps.length ? gaps[Math.floor(gaps.length / 2)] : 1000 / 60;
  const seenArranged = script === "never" ? undefined : rafs.find((raf) => raf.arranged);
  const paint = moving.seen.paint === null ? -Infinity : moving.seen.paint;
  const unsureFrom = seenArranged === undefined ? Infinity : Math.max(seenArranged.time, paint);
  const coloured = (frame) => {
    const { rgba } = decode(Buffer.from(frame.data, "base64"));
    return rgba.some((value, n) => value !== rgba[n % 4]);
  };
  let drawn = false;
  for (const frame of tied) {
    if (!drawn && frame.time < paint - 2 * interval) {
      frame.phase = "blank";
      frame.beforePaint = true;
      frame.coloured = coloured(frame);
      continue;
    }
    if (!drawn) drawn = coloured(frame);
    if (!drawn) frame.phase = "blank";
    else if (seenArranged === undefined || frame.time < seenArranged.time) frame.phase = "before";
    else frame.phase = frame.time < unsureFrom + UNSURE * interval ? "unsure" : "after";
  }
  return { tied, interval };
}

const farthest = (a, b) => Math.max(...a.map((value, at) => Math.abs(value - b[at])));

async function trace(words, options) {
  allow(options, ["site", "page", "script", "viewport", "anchor", "scroll", "pick", "theme", "out"], words);
  const site = path.resolve(need(options, "site"));
  const page = need(options, "page");
  const script = scriptOf(need(options, "script"));
  const [width, height] = viewportOf(need(options, "viewport"));
  const theme = oneOf([options.theme || "light"], ["light", "dark"], "theme")[0];
  if (options.scroll !== undefined && !/^\d+$/.test(options.scroll)) {
    throw new Usage("--scroll takes a number of pixels");
  }
  const run = { page, script, width, height, theme, anchor: options.anchor, scroll: options.scroll, pick: options.pick,
    key: options.pick ? pickKeyOf(site) : null };
  const { moving, still, version } = await withServer(site, { hold: holdOf(script) }, (origin) => withChrome(
    async (browser) => ({
      moving: await watch(browser, origin, { ...run, reduce: false, screencast: true }),
      still: await watch(browser, origin, { ...run, reduce: true, screencast: false }),
      version: browser.version,
    })));
  const result = judge(moving, still, run);
  if (options.out) keepFrames(path.resolve(options.out), moving, still, result);
  return { ok: result.fails.length === 0, report: { chrome: version, ...result.report, fails: result.fails } };
}

function judge(moving, still, run) {
  const { seen } = moving;
  const viewport = [run.width, run.height];
  const colours = seen.colours.map(colourOf);
  const { tied, interval } = framesOf(moving, run.script);
  const frames = tied.filter((frame) => frame.phase === "before" || frame.phase === "after");
  const first = frames.length ? frames[0].raf : { time: null, scroll: [0, 0], charts: [] };
  const arranged = run.script === "never" ? null : seen.arranged;
  const split = frames.findIndex((frame) => frame.phase === "after");
  const phaseOf = (at) => frames[at].phase;
  const lastBefore = split > 0 ? frames[split - 1] : null;   // the two frames compared across the arrangement
  const firstAfter = split !== -1 ? frames[split] : null;
  const charts = [];
  const count = Math.max(first.charts.length, seen.after ? seen.after.charts.length : 0);
  for (let index = 0; index < count; index += 1) {
    const before = first.charts[index];
    const after = seen.after ? seen.after.charts[index] : undefined;
    const boxes = {};
    if (split !== 0 && before && onScreen(inFrame(before.box, first.scroll), viewport)) boxes.before = before.box;
    if (split !== -1 && after && after.shown && onScreen(inFrame(after.box, seen.after.scroll), viewport)) {
      boxes.after = after.box;
    }
    if (!boxes.before && !boxes.after) continue;
    // Across the arrangement: a chart of one size, wholly on screen in the last frame before it and the first judged
    // after it, is compared across it, so a line the arrangement takes away is a fall. A box that changes size (the
    // two columns from 64rem) or a chart not wholly on screen there counts other pixels on each side: a break. This is
    // decided on the boxes the chart was chosen by, before and just after the arrangement: a frame's own record gives
    // a hidden chart (display none) a 0 x 0 box, which would read as a change of size and let a line lost there pass.
    // Each frame is counted in the chart's box in that frame's own record: the box moves when the fonts come in after
    // the arrangement (measured on Task 0.3's proof: 13.8 to 46.8 pixels), where a box read once would stay behind;
    // a chart hidden in a frame has a 0 x 0 box there, and no line pixels.
    const boxIn = (frame, phase) => (frame.raf.charts[index] ? frame.raf.charts[index].box : boxes[phase]);
    let across = { break: false, why: boxes.before ? "judged before the arrangement alone" : "judged after it alone" };
    if (boxes.before && boxes.after) {
      const whole = wholly(inFrame(boxes.before, lastBefore.scroll), viewport)
        && wholly(inFrame(boxes.after, firstAfter.scroll), viewport);
      if (!sameSize(boxes.before, boxes.after)) {
        across = { break: true, why: "its box changes size at the arrangement" };
      } else if (!whole) {
        across = { break: true, why: "not wholly on screen on both sides of the arrangement" };
      } else {
        across = { break: false, why: "one size, wholly on screen on both sides: compared across the arrangement" };
      }
    }
    const counts = [];
    const breaks = [];
    const moved = {};
    frames.forEach((frame, at) => {
      const phase = phaseOf(at);
      if (boxes[phase] === undefined) return;
      if (at === split && across.break) breaks.push(counts.length);
      const box = boxIn(frame, phase);
      counts.push({ at, box: inFrame(box, frame.scroll) });
      moved[phase] = Math.max(moved[phase] || 0, farthest(box, boxes[phase]));   // how far from where it was chosen
    });
    charts.push({ index, column: (after || before).column, boxes, counts, breaks, moved, across,
      allowance: Math.round(Math.max(...Object.values(boxes).map((box) => box[3]))) + HAIRLINE });
  }
  // The frames left out right after the arrangement, counted under each box a chart has, so a run shows whether the
  // window covered Chrome's delay: under the old box until the picture changes, then under the new.
  const unsure = tied.filter((frame) => frame.phase === "unsure");
  const unsureCounts = new Map(charts.map((chart) => [chart.index, []]));
  for (const frame of unsure) {
    const image = decode(Buffer.from(frame.data, "base64"));
    for (const chart of charts) {
      const under = (box) => (box ? linePixels(image, inFrame(box, frame.scroll), colours, TOLERANCE) : null);
      const own = frame.raf.charts[chart.index] ? frame.raf.charts[chart.index].box : null;
      unsureCounts.get(chart.index).push([round(frame.time - moving.start), under(chart.boxes.before),
        under(chart.boxes.after), under(own)]);
    }
  }
  // line pixels, one frame decoded at a time
  const perFrame = new Map();
  for (const chart of charts) for (const each of chart.counts) {
    if (!perFrame.has(each.at)) perFrame.set(each.at, []);
    perFrame.get(each.at).push(each);
  }
  for (const [at, wanted] of perFrame) {
    const image = decode(Buffer.from(frames[at].data, "base64"));
    for (const each of wanted) each.pixels = linePixels(image, each.box, colours, TOLERANCE);
  }
  const fails = [];
  const last = frames.length - 1;
  const report = { page: run.page, script: String(run.script), viewport: `${run.width}x${run.height}`, theme: run.theme,
    anchor: run.anchor || null, scroll: run.scroll ? Number(run.scroll) : null, pick: run.pick || null,
    times: { firstFrame: first.time === null ? null : round(first.time - moving.start),
      firstPaint: seen.paint === null ? null : round(seen.paint - moving.start),
      arranged: arranged === null ? null : round(arranged - moving.start),
      loaded: seen.loaded === null ? null : round(seen.loaded - moving.start),
      end: round(moving.base + AFTER - moving.start) },
    scroll: { first: first.scroll, arranged: seen.after ? seen.after.scroll : null },
    frames: frames.length, split: split === -1 ? null : split,
    lastFrame: "a viewport shot at the end, since Chrome sends a frame only when the picture changes",
    leftOut: { earlier: moving.frames.length - tied.length,
      beforeFirstPaint: tied.filter((frame) => frame.beforePaint).length,
      beforeFirstPaintNotOneColour: tied.filter((frame) => frame.beforePaint && frame.coloured).length,
      oneColour: tied.filter((frame) => frame.phase === "blank" && !frame.beforePaint).length,
      unsure: tied.filter((frame) => frame.phase === "unsure").length },
    frameIntervalMs: round(interval), colours: seen.colours, charts: [] };
  if (frames.length === 0) fails.push("no frame of the page came");
  for (const chart of charts) {
    const series = chart.counts.map((each) => each.pixels);
    const fell = falls(series, chart.allowance, chart.breaks).map((at) => chart.counts[at].at);
    const entry = { index: chart.index, column: chart.column, judged: Object.keys(chart.boxes),
      boxes: chart.boxes, allowance: chart.allowance, break: chart.across.break, breakWhy: chart.across.why,
      falls: fell, pixels: series.join(" ") };
    if (unsure.length) entry.unsurePixels = { order: "ms, under the box before, the box after, the frame's own box",
      frames: unsureCounts.get(chart.index) };
    const moved = Object.entries(chart.moved).filter(([, px]) => px > 0.5);
    if (moved.length) entry.movedPx = Object.fromEntries(moved.map(([phase, px]) => [phase, round(px)]));
    if (fell.length) fails.push(`chart ${chart.index} (${chart.column}): falls at frames ${fell.join(", ")}`);
    const lastPhase = last >= 0 ? phaseOf(last) : null;
    if (last >= 0 && chart.boxes[lastPhase] !== undefined) {
      const stillChart = still.seen.now[chart.index];
      const stillBox = stillChart ? inFrame(stillChart.box, still.seen.scroll) : null;
      const stillPixels = stillBox ? linePixels(still.still, stillBox, colours, TOLERANCE) : null;
      entry.last = series[series.length - 1];
      entry.still = stillPixels;
      entry.settled = stillPixels !== null && settled(entry.last, stillPixels, SHARE);
      if (!entry.settled) {
        fails.push(`chart ${chart.index} (${chart.column}): the last frame's ${entry.last} line pixels against the `
          + `still page's ${stillPixels}`);
      }
    }
    report.charts.push(entry);
  }
  if (charts.length === 0) fails.push("no chart was on screen to judge");
  return { report, fails, frames: tied };
}

function keepFrames(out, moving, still, result) {
  fs.mkdirSync(out, { recursive: true });
  result.frames.forEach((frame, at) => {
    fs.writeFileSync(path.join(out, `frame-${String(at).padStart(4, "0")}.png`), Buffer.from(frame.data, "base64"));
  });
  fs.writeFileSync(path.join(out, "still.png"), encode(still.still));
  fs.writeFileSync(path.join(out, "trace.json"), JSON.stringify({ ...result.report, fails: result.fails,
    files: "frame-NNNN.png: every frame of the page's document, in time order; the judged frames are those of phase "
      + "before and after, numbered among themselves in the figures above",
    frameList: result.frames.map((frame, at) => ({ file: `frame-${String(at).padStart(4, "0")}.png`, phase: frame.phase,
      ms: round(frame.time - moving.start), scroll: frame.scroll })) }, null, 2) + "\n");
}

// boxes

async function boxes(words, options) {
  allow(options, ["site", "page", "selector", "widths", "fonts"], words);
  const site = path.resolve(need(options, "site"));
  const page = need(options, "page");
  const selector = need(options, "selector");
  const widths = numbers(options.widths || "320,390,1280", "widths");
  const fonts = oneOf([options.fonts || "on"], ["on", "off"], "fonts")[0];
  const fails = [];
  const found = [];
  const version = await withServer(site, { refuse: fonts === "off" ? [".woff2"] : [] }, (origin) => withChrome(
    async (browser) => {
      for (const width of widths) {
        const height = width < PHONE ? HEIGHTS.phone : HEIGHTS.desk;
        const tab = await tabFor(browser, { width, height, freeze: true, fresh: true });
        tab.url = `${origin}/${page}`;
        await navigate(tab, tab.url);
        await ready(tab, { script: 0, noscript: false });
        await seek(tab, 0);
        const matched = await evaluate(tab, `Array.from(document.querySelectorAll(${JSON.stringify(selector)}), `
          + "(element) => { const box = element.getBoundingClientRect(); return { text: element.textContent.trim()"
          + ".slice(0, 40), box: [box.x, box.y, box.width, box.height] }; })");
        for (const each of matched) {
          each.left = round(each.box[0]);
          each.right = round(each.box[0] + each.box[2]);
          if (each.box[0] < 0 || each.box[0] + each.box[2] > width) {
            fails.push(`${width}: "${each.text}" runs from ${each.left} to ${each.right}, `
              + `past the viewport's 0 to ${width}`);
          }
        }
        if (matched.length === 0) fails.push(`${width}: nothing matches ${selector}`);
        found.push({ width, animations: tab.animations.size, boxes: matched });
        await tab.done();
      }
      return browser.version;
    }));
  return { ok: fails.length === 0, report: { chrome: version, page, selector, fonts, widths: found, fails } };
}

// paint

const MEASURE = `new Promise((resolve) => {
  const paints = {};
  for (const entry of performance.getEntriesByType("paint")) paints[entry.name] = entry.startTime;
  let lcp = null;
  const observer = new PerformanceObserver(() => {});
  observer.observe({ type: "largest-contentful-paint", buffered: true });
  for (const entry of observer.takeRecords()) lcp = entry.startTime;
  observer.disconnect();
  resolve({ fp: paints["first-paint"] ?? null, fcp: paints["first-contentful-paint"] ?? null, lcp });
})`;

async function loadOnce(browser, origin, run, context) {
  const tab = await tabFor(browser, { width: run.width, height: run.height, context });
  if (run.slow) {
    await tab.send("Network.enable");
    await tab.send("Network.emulateNetworkConditions", { offline: false, latency: SLOW.latency,
      downloadThroughput: SLOW.downloadThroughput, uploadThroughput: SLOW.uploadThroughput });
    await tab.send("Emulation.setCPUThrottlingRate", { rate: SLOW.cpu });
  }
  tab.url = `${origin}/${run.page}`;
  await navigate(tab, tab.url);
  const limit = Date.now() + WAIT * 2;
  while (!(await evaluate(tab, 'document.readyState === "complete"'))) {
    if (Date.now() > limit) throw new Error(`${tab.url}: not loaded in ${(WAIT * 2) / 1000} s`);
    await delay(50);
  }
  await delay(1000);   // the last paints after the load reach the entries
  const figures = await evaluate(tab, MEASURE);
  await tab.done();
  return figures;
}

function median(values) {
  const sorted = values.filter((value) => value !== null).sort((x, y) => x - y);
  if (sorted.length === 0) return null;
  const middle = Math.floor(sorted.length / 2);
  return round(sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2);
}

async function paint(words, options) {
  allow(options, ["site", "page", "runs", "slow", "viewport"], words);
  const site = path.resolve(need(options, "site"));
  const page = need(options, "page");
  const runs = numbers(options.runs || "10", "runs")[0];
  if (!(runs >= 1)) throw new Usage("--runs takes 1 or more");
  const [width, height] = viewportOf(options.viewport || "390x844");
  const run = { page, width, height, slow: Boolean(options.slow) };
  const loads = { cold: [], warm: [] };
  const version = await withServer(site, {}, (origin) => withChrome(async (browser) => {
    for (let n = 0; n < runs; n += 1) {
      const { browserContextId } = await browser.send("Target.createBrowserContext", {});
      loads.cold.push(await loadOnce(browser, origin, run, browserContextId));
      await browser.send("Target.disposeBrowserContext", { browserContextId });
    }
    const { browserContextId } = await browser.send("Target.createBrowserContext", {});
    await loadOnce(browser, origin, run, browserContextId);   // fills the cache; not counted
    for (let n = 0; n < runs; n += 1) loads.warm.push(await loadOnce(browser, origin, run, browserContextId));
    await browser.send("Target.disposeBrowserContext", { browserContextId });
    return browser.version;
  }));
  const medians = (kind) => Object.fromEntries(["fp", "fcp", "lcp"].map((name) =>
    [name, median(loads[kind].map((each) => each[name]))]));
  const fails = [];
  for (const kind of ["cold", "warm"]) {
    loads[kind].forEach((each, at) => {
      for (const name of ["fp", "fcp", "lcp"]) {
        if (each[name] === null) fails.push(`${kind} load ${at + 1}: no ${name}`);
      }
    });
  }
  const rounded = (kind) => loads[kind].map((each) => [round(each.fp), round(each.fcp), round(each.lcp)]);
  return { ok: fails.length === 0, report: { chrome: version, page, viewport: `${width}x${height}`, runs,
    slow: run.slow ? { latencyMs: SLOW.latency, downBitsPerSecond: SLOW.downloadThroughput * 8,
      upBitsPerSecond: SLOW.uploadThroughput * 8, cpuSlowdown: SLOW.cpu } : null,
    cold: medians("cold"), warm: medians("warm"),
    loads: { order: "fp fcp lcp, ms", cold: rounded("cold"), warm: rounded("warm") }, fails } };
}

// perf

async function readStream(browser, handle) {
  const parts = [];
  for (;;) {
    const { data, eof, base64Encoded } = await browser.send("IO.read", { handle });
    parts.push(base64Encoded ? Buffer.from(data, "base64") : Buffer.from(data, "utf8"));
    if (eof) break;
  }
  await browser.send("IO.close", { handle });
  return Buffer.concat(parts);
}

// The trace's Layout and Paint events and the page's main-thread busy time (its top-level tasks), within `span` ms of
// the page's navigation start, on the page's main thread (the one that records that start).
function summarise(events, origin, span) {
  const starts = events.filter((event) => event.name === "navigationStart" && event.args && event.args.data
    && event.args.data.isLoadingMainFrame && String(event.args.data.documentLoaderURL || "").startsWith(origin));
  if (starts.length === 0) throw new Error("the trace holds no navigation start for the page");
  const start = starts[starts.length - 1];
  const from = start.ts;
  const to = start.ts + span * 1000;
  const mine = events.filter((event) => event.pid === start.pid && event.tid === start.tid);
  const spans = (name) => {
    const found = [];
    const open = [];
    for (const event of mine) {
      if (event.name !== name) continue;
      if (event.ph === "X") found.push([event.ts, event.ts + (event.dur || 0)]);
      else if (event.ph === "B") open.push(event.ts);
      else if (event.ph === "E" && open.length) found.push([open.pop(), event.ts]);
    }
    return found.map(([a, b]) => [Math.max(a, from), Math.min(b, to)]).filter(([a, b]) => b > a
      || (a === b && a >= from && a <= to));
  };
  const total = (found) => round(found.reduce((sum, [a, b]) => sum + (b - a), 0) / 1000);
  const merged = spans("RunTask").sort((x, y) => x[0] - y[0]).reduce((out, each) => {
    const last = out[out.length - 1];
    if (last && each[0] <= last[1]) last[1] = Math.max(last[1], each[1]);
    else out.push([...each]);
    return out;
  }, []);
  const layout = spans("Layout");
  const painted = spans("Paint");
  return { fromNavigationMs: [0, span], layout: { count: layout.length, ms: total(layout) },
    paint: { count: painted.length, ms: total(painted) }, mainThreadBusyMs: total(merged) };
}

async function perf(words, options) {
  allow(options, ["site", "page", "out", "drag", "viewport"], words);
  const site = path.resolve(need(options, "site"));
  const page = need(options, "page");
  const out = path.resolve(need(options, "out"));
  const [width, height] = viewportOf(options.viewport || "390x844");
  const { version, summary } = await withServer(site, {}, (origin) => withChrome(async (browser) => {
    const tab = await tabFor(browser, { width, height });
    tab.url = `${origin}/${page}`;
    const complete = new Promise((resolve) => {
      const off = browser.on("Tracing.tracingComplete", (params) => { off(); resolve(params); });
    });
    await browser.send("Tracing.start", { transferMode: "ReturnAsStream",
      traceConfig: { includedCategories: CATEGORIES, recordMode: "recordAsMuchAsPossible" } });
    const start = Date.now();
    await navigate(tab, tab.url);
    let until = start + PERF_SPAN;
    if (options.drag) {
      while (!(await evaluate(tab, 'document.readyState === "complete"'))) {
        if (Date.now() - start > WAIT) throw new Error(`${tab.url}: not loaded in ${WAIT / 1000} s`);
        await delay(50);
      }
      until = Math.max(until, (await drag(tab, options.drag)) + 500);
    }
    while (Date.now() < until) await delay(50);
    await browser.send("Tracing.end");
    const { stream } = await complete;
    const body = await readStream(browser, stream);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, body);
    const parsed = JSON.parse(body.toString("utf8"));
    const events = Array.isArray(parsed) ? parsed : parsed.traceEvents;
    await tab.done();
    return { version: browser.version, summary: summarise(events, origin, PERF_SUMMARY) };
  }));
  return { ok: true, report: { chrome: version, page, viewport: `${width}x${height}`, drag: options.drag || null,
    trace: out, ...summary } };
}

// A touch moved sideways across the element's middle, from a tenth in to a tenth from its far side, in twelve steps;
// the time it ends.
async function drag(tab, selector) {
  const box = await evaluate(tab, `(() => { const element = document.querySelector(${JSON.stringify(selector)}); `
    + "if (element === null) return null; element.scrollIntoView({ block: 'center' }); "
    + "const box = element.getBoundingClientRect(); return [box.x, box.y, box.width, box.height]; })()");
  if (box === null) throw new Usage(`--drag: nothing matches ${selector}`);
  await delay(100);
  const y = box[1] + box[3] / 2;
  const from = box[0] + box[2] / 10;
  const to = box[0] + (box[2] * 9) / 10;
  await tab.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: from, y }] });
  for (let step = 1; step <= 12; step += 1) {
    await delay(16);
    await tab.send("Input.dispatchTouchEvent",
      { type: "touchMove", touchPoints: [{ x: from + ((to - from) * step) / 12, y }] });
  }
  await tab.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  return Date.now();
}

// selfcheck

const SELF_PAGE = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>frames selfcheck</title>
<style>
html,body{margin:0;background:#ffffff}
.square{position:absolute;top:20px;width:60px;height:60px}
#theme{left:20px;background:#ff0000}
#motion{left:100px;background:#00ff00}
#media{left:180px;background:#ffff00}
#held{left:260px;background:#808080}
.js #held{background:#000000}
#slide{position:absolute;top:120px;left:20px;width:40px;height:40px;background:#0000ff;animation:slide 1s linear both}
@keyframes slide{from{transform:translateX(0)}to{transform:translateX(200px)}}
#tall{position:absolute;top:0;left:0;width:1px;height:1500px}
:root{--ink:#111111;--sale:#0b7a3b}
#words{position:absolute;top:200px;left:20px;margin:0;font:16px/1 sans-serif}
.chart{position:absolute;left:20px}
#lost{top:260px}
#kept{top:320px}
.plot{width:200px;height:40px}
.bar{height:20px;background:var(--ink)}
.armed .bar{visibility:hidden}
@media (prefers-color-scheme:dark){#theme{background:#0000ff}}
@media (prefers-reduced-motion:reduce){#motion{background:#ff00ff}}
@media print{#media{background:#00ffff}}
</style>
<script src="held.js" defer></script>
</head><body><div class="square" id="theme"></div><div class="square" id="motion"></div>
<div class="square" id="media"></div><div class="square" id="held"></div><div id="slide"></div><div id="tall"></div>
<p id="words">The frames tool's own page.</p>
<div class="chart" id="lost"><div class="plot"><div class="bar"></div></div></div>
<div class="chart" id="kept"><div class="plot"><div class="bar"></div></div></div>
</body></html>
`;
const SELF_SCRIPT = `document.documentElement.setAttribute("data-painted",
  String(performance.getEntriesByName("first-paint").length));
document.documentElement.setAttribute("data-ran", String(Math.round(performance.now())));
const lost = document.getElementById("lost");
lost.classList.add("armed");   // a chart's line lost at the arrangement, and back 200 ms later
document.documentElement.classList.add("js");
setTimeout(() => lost.classList.remove("armed"), 200);
`;
const SQUARES = { theme: [50, 50], motion: [130, 50], media: [210, 50], held: [290, 50] };   // each square's middle
const HEX = { red: [255, 0, 0], green: [0, 255, 0], blue: [0, 0, 255], yellow: [255, 255, 0], magenta: [255, 0, 255],
  cyan: [0, 255, 255], grey: [128, 128, 128], black: [0, 0, 0], white: [255, 255, 255] };

function pixel(image, [x, y]) {
  const at = (y * image.width + x) * 4;
  return [image.rgba[at], image.rgba[at + 1], image.rgba[at + 2]];
}

function nameOf(rgb) {
  for (const [name, value] of Object.entries(HEX)) if (value.every((c, at) => Math.abs(c - rgb[at]) <= 2)) return name;
  return `rgb(${rgb.join(",")})`;
}

function request(origin, pathname, { method = "GET", within = 2000 } = {}) {
  const http = require("http");
  return new Promise((resolve) => {
    const asked = http.request(`${origin}${pathname}`, { method }, (response) => {
      response.resume();
      response.on("end", () => resolve(response.statusCode));
    });
    asked.setTimeout(within, () => { asked.destroy(); resolve("no answer"); });
    asked.on("error", () => resolve("no answer"));
    asked.end();
  });
}

async function selfcheck(words, options) {
  allow(options, [], words);
  fs.mkdirSync(SCRATCH, { recursive: true });
  const folder = fs.mkdtempSync(path.join(SCRATCH, "selfcheck-"));
  const beside = path.join(SCRATCH, `${path.basename(folder)}-beside.txt`);
  leftovers.add(folder);
  leftovers.add(beside);
  fs.writeFileSync(path.join(folder, "index.html"), SELF_PAGE);
  fs.writeFileSync(path.join(folder, "held.js"), SELF_SCRIPT);
  fs.writeFileSync(path.join(folder, "font.woff2"), "not a font");
  fs.writeFileSync(path.join(folder, "tall.html"), TALL_PAGE);
  fs.writeFileSync(beside, "outside the served folder");
  const checks = [];
  const check = (name, ok, got, wanted) => checks.push({ name, ok: Boolean(ok), got, wanted });
  let version = null;
  try {
    await selfDiff(path.join(folder, "diff"), check);
    await selfStorage(path.join(folder, "storage"), check);
    selfJudge(check);
    await withServer(folder, { hold: { "held.js": 300, "never.txt": "never" }, refuse: [".woff2"] }, async (origin) => {
      const file = await request(origin, "/index.html");
      check("the server answers a file", file === 200, file, 200);
      check("the server answers HEAD", (await request(origin, "/index.html", { method: "HEAD" })) === 200, "", 200);
      const refused = await request(origin, "/font.woff2");
      check("a refused suffix is answered 404", refused === 404, refused, 404);
      const outside = await request(origin, `/..%2f${path.basename(folder)}-beside.txt`);   // past URL's own tidying
      check("nothing outside the folder is served", outside === 404, outside, 404);
      fs.writeFileSync(path.join(folder, "never.txt"), "held");
      const never = await request(origin, "/never.txt", { within: 600 });
      check('a path held "never" is not answered', never === "no answer", never, "no answer");
      const startedAt = Date.now();
      await request(origin, "/held.js");
      const took = Date.now() - startedAt;
      check("a path held 300 ms is answered after 300 ms", took >= 300, `${took} ms`, ">= 300 ms");
      version = await withChrome(async (browser) => {
        check("Chrome's version", /^\d+\.\d+\.\d+\.\d+$/.test(browser.version), browser.version, "a version");
        await selfLooks(browser, origin, check);
        await selfAnimation(browser, origin, check);
        await selfTall(browser, origin, check);
        await selfNoScript(browser, origin, check);
        await selfTrace(browser, origin, check);
        await selfPaintAndPerf(browser, origin, check);
        return browser.version;
      });
    });
  } finally {
    for (const made of [folder, beside]) {
      remove(made);
      leftovers.delete(made);
    }
  }
  const failed = checks.filter((each) => !each.ok).length;
  return { ok: failed === 0, report: { chrome: version, passed: checks.length - failed, failed, checks } };
}

async function selfLoad(browser, origin, settings) {
  const tab = await tabFor(browser, settings);
  tab.url = `${origin}/index.html`;
  await navigate(tab, tab.url);
  await ready(tab, { script: 300, noscript: Boolean(settings.noscript) });
  return tab;
}

async function selfLooks(browser, origin, check) {
  const cases = [
    { label: "light, motion, screen", settings: {},
      want: { theme: "red", motion: "green", media: "yellow", held: "black" } },
    { label: "dark", settings: { theme: "dark" }, want: { theme: "blue" } },
    { label: "reduce motion", settings: { reduce: true }, want: { motion: "magenta" } },
    { label: "print", settings: { print: true }, want: { media: "cyan" } },
  ];
  for (const width of [390, 1280]) {
    for (const { label, settings, want } of cases) {
      const height = width < PHONE ? HEIGHTS.phone : HEIGHTS.desk;
      const tab = await selfLoad(browser, origin, { width, height, freeze: true, ...settings });
      const image = decode(await fullPage(tab));
      if (label === cases[0].label) {
        check(`${width}: a shot's pixel is a CSS pixel`, image.width === width && image.height === 1500,
          `${image.width} x ${image.height}`, `${width} x 1500`);
        const coarse = await evaluate(tab, 'matchMedia("(pointer: coarse)").matches');
        check(`${width}: touch ${width < PHONE ? "on" : "off"}`, coarse === width < PHONE, coarse, width < PHONE);
        const painted = await evaluate(tab, '[document.documentElement.getAttribute("data-painted"), '
          + 'Number(document.documentElement.getAttribute("data-ran"))]');
        check(`${width}: the held script ran after the first paint`, painted[0] === "1" && painted[1] >= 300,
          `first-paint entries ${painted[0]} when it ran at ${painted[1]} ms`, "1, at 300 ms or later");
      }
      for (const [square, colour] of Object.entries(want)) {
        const got = nameOf(pixel(image, SQUARES[square]));
        check(`${width}, ${label}: the ${square} square`, got === colour, got, colour);
      }
      await tab.done();
    }
  }
}

// A page 26,000 pixels tall: a blue band at its top, a red one at 17,000 and a green one at 25,000, white between.
// Shot whole, in slices from 0, 8,192, 16,384 and 24,576 (the last two from 16,384 on), each band reads at its place,
// and the row 16,434 is white, where a shot repeating the page's top below 16,384 would show the blue band again.
const TALL_PAGE = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>frames selfcheck, a tall page</title>
<style>
html,body{margin:0;background:#ffffff}
div{position:absolute;left:0;width:100%;height:100px}
#top{top:0;background:#0000ff}
#mid{top:17000px;background:#ff0000}
#end{top:25000px;background:#00ff00}
#tall{top:0;width:1px;height:26000px;background:transparent}
</style></head><body><div id="top"></div><div id="mid"></div><div id="end"></div><div id="tall"></div></body></html>
`;

async function selfTall(browser, origin, check) {
  const tab = await tabFor(browser, { width: 390, height: HEIGHTS.phone, freeze: true });
  tab.url = `${origin}/tall.html`;
  await navigate(tab, tab.url);
  await ready(tab, { script: "never", noscript: false });
  const image = decode(await fullPage(tab));
  const got = { size: `${image.width} x ${image.height}`, row50: nameOf(pixel(image, [195, 50])),
    row16434: nameOf(pixel(image, [195, 16434])), row17050: nameOf(pixel(image, [195, 17050])),
    row25050: image.height > 25050 ? nameOf(pixel(image, [195, 25050])) : "none" };
  const wanted = { size: "390 x 26000", row50: "blue", row16434: "white", row17050: "red", row25050: "green" };
  check("a page taller than 16,384 pixels is shot whole, in slices, no row repeated",
    Object.keys(wanted).every((key) => got[key] === wanted[key]), got, wanted);
  await tab.done();
}

async function selfAnimation(browser, origin, check) {
  const tab = await selfLoad(browser, origin, { width: 390, height: HEIGHTS.phone, freeze: true });
  const durations = [...tab.animations.values()].map(({ source }) => source && source.duration);
  check("the Animation domain reads the 1 s animation", durations.length === 1 && durations[0] === 1000,
    durations, [1000]);
  const at = (image) => ({ start: nameOf(pixel(image, [40, 140])), end: nameOf(pixel(image, [240, 140])) });
  await seek(tab, 0);
  const first = at(decode(await viewportShot(tab)));
  await delay(400);
  const held = at(decode(await viewportShot(tab)));
  check("the animation paused at its start", first.start === "blue" && first.end === "white", first,
    { start: "blue", end: "white" });
  check("the animation stays at its start", held.start === "blue" && held.end === "white", held,
    { start: "blue", end: "white" });
  await seek(tab, longest(tab.animations));
  const last = at(decode(await viewportShot(tab)));
  check("the animation seeked to its end", last.start === "white" && last.end === "blue", last,
    { start: "white", end: "blue" });
  await tab.done();
}

async function selfNoScript(browser, origin, check) {
  const tab = await selfLoad(browser, origin, { width: 390, height: HEIGHTS.phone, freeze: true, noscript: true });
  await delay(500);
  const got = nameOf(pixel(decode(await viewportShot(tab)), SQUARES.held));
  check("with the script disabled, the held square stays grey", got === "grey", got, "grey");
  await tab.done();
}

// The trace's split: every frame from the first paint to the held script's arrangement shows the held square grey,
// and every frame from the split on shows it black.
async function selfTrace(browser, origin, check) {
  const run = { page: "index.html", script: 300, width: 390, height: HEIGHTS.phone, theme: "light" };
  const moving = await watch(browser, origin, { ...run, reduce: false, screencast: true });
  const still = await watch(browser, origin, { ...run, reduce: true, screencast: false });
  const { seen } = moving;
  const { tied } = framesOf(moving, 300);
  const wrong = [];
  const phases = { blank: 0, before: 0, unsure: 0, after: 0 };
  const unsure = [];
  tied.forEach((frame, at) => {
    phases[frame.phase] += 1;
    if (frame.phase === "blank") return;
    const got = nameOf(pixel(decode(Buffer.from(frame.data, "base64")), SQUARES.held));
    if (frame.phase === "unsure") unsure.push(got);
    else if (got !== (frame.phase === "after" ? "black" : "grey")) {
      wrong.push(`${at} (${frame.phase}) at ${round(frame.time - moving.start)} ms: ${got}`);
    }
  });
  const cast = tied.filter((frame) => !frame.end);   // the screencast's own, not the shot at the end
  const gap = round(Math.max(0, ...cast.map((frame) => frame.time - frame.raf.time)));
  check("each frame's timestamp is its animation frame's begin time", cast.length > 0 && gap <= 1,
    `${gap} ms apart at most`, "1 ms or less");
  check("the observer sees the first paint and the arrangement", seen.paint !== null && seen.arranged !== null,
    { firstPaint: seen.paint && round(seen.paint - moving.start),
      arranged: seen.arranged && round(seen.arranged - moving.start) },
    "both");
  check("the frames split at the arrangement", phases.before > 0 && phases.after > 0 && wrong.length === 0,
    { phases, unsureShowed: unsure.join(" "), wrong }, "grey before, black after, frames of both");
  // The page's two charts, each a bar of ink: the held script hides the first one's at its arrangement and shows it
  // again 200 ms later, the line lost and drawn again; the second one stays.
  const { report, fails } = judge(moving, still, run);
  const [lost, kept] = report.charts;
  const said = (chart) => chart && { judged: chart.judged, break: chart.break, falls: chart.falls,
    settled: chart.settled, pixels: chart.pixels };
  check("trace names a fall where a chart loses its line at the arrangement",
    lost !== undefined && lost.break === false && lost.falls.length > 0 && fails.length > 0, said(lost),
    "compared across the arrangement, a fall named, the trace failed");
  check("trace passes a chart that keeps its line across the arrangement",
    kept !== undefined && kept.break === false && kept.falls.length === 0 && kept.settled === true, said(kept),
    "compared across the arrangement, no fall, settled");
}

// The trace's judging on runs made by hand, with no Chrome: a 60 x 60 viewport, animation frames every 16 ms, each
// chart's plot box 40 x 20 in it, and frames given as their begin times and the ink they show (the theme's #111111).
// Each run's charts are judged after the arrangement alone, and its still page is its last frame.
function madeRun({ times, pictures, arranged, paint, charts }) {
  const ink = (rects) => {
    const rgba = Buffer.alloc(60 * 60 * 4, 255);
    for (const [x, y, w, h] of rects) {
      for (let row = y; row < y + h; row += 1) for (let column = x; column < x + w; column += 1) {
        rgba.set([17, 17, 17, 255], (row * 60 + column) * 4);
      }
    }
    return { width: 60, height: 60, rgba };
  };
  const boxesAt = (time) => charts.map((boxAt) => {   // a chart's box at that time; null: hidden (display none)
    const box = boxAt(time);
    return { box: box === null ? [0, 0, 0, 0] : box, shown: box !== null, column: "made" };
  });
  const rafs = [];
  for (let time = 0; time <= times[times.length - 1] + 64; time += 16) {
    rafs.push({ time, arranged: time >= arranged, scroll: [0, 0], charts: boxesAt(time) });
  }
  const frames = times.map((time, at) => ({ data: encode(ink(pictures[at])).toString("base64"), time,
    scroll: [0, 0] }));
  const seen = { rafs, arranged, paint, loaded: arranged, after: { scroll: [0, 0], charts: boxesAt(arranged) },
    colours: ["#111111", "#0b7a3b"] };
  const last = times[times.length - 1];
  return judge({ seen, frames, start: 0, base: 0 },
    { seen: { now: boxesAt(last), scroll: [0, 0] }, still: ink(pictures[pictures.length - 1]) },
    { page: "made", script: 0, width: 60, height: 60, theme: "light" });
}

function selfJudge(check) {
  const told = ({ report, fails }) => ({ fails, charts: report.charts.map((chart) => ({ falls: chart.falls,
    settled: chart.settled, pixels: chart.pixels })) });
  // A: a 1 x 20 ink column (a trace's hairline, the plot's height) and 2 line pixels it blends go: 22 pixels, past
  // the plot's 20 by the hairline's own flicker; beside it a chart loses its 200-pixel line, a fall.
  const bar = (x, y) => [x, y, 38, 5];   // a chart's line, 190 pixels, short of the plot's last two columns
  const hairline = madeRun({ times: [120, 136, 152, 168], arranged: 20, paint: 0,
    charts: [() => [5, 5, 40, 20], () => [5, 35, 40, 20]],
    pictures: [[bar(5, 5), [44, 5, 1, 20], [5, 12, 2, 1], bar(5, 35)], [bar(5, 5), bar(5, 35)], [bar(5, 5)],
      [bar(5, 5)]] });
  const [column, lost] = hairline.report.charts;
  check("trace: a hairline's column flickering out is no fall", column !== undefined && column.falls.length === 0
    && lost !== undefined && lost.falls.length > 0, told(hairline), "the column's chart no fall; the lost line a fall");
  // B: the chart moves 30 px down 150 ms after the arrangement (the fonts come in) and its line with it.
  const moved = madeRun({ times: [120, 136, 168, 184, 200], arranged: 20, paint: 0,
    charts: [(time) => (time < 150 ? [5, 5, 40, 20] : [5, 35, 40, 20])],
    pictures: [[bar(5, 5)], [bar(5, 5)], [bar(5, 35)], [bar(5, 35)], [bar(5, 35)]] });
  check("trace: each frame judged by the chart's box in it", moved.fails.length === 0, told(moved),
    "no fall, settled");
  // C: the script arranges the page at 16 ms, before the first paint at 150 ms; the first frames presented show a
  // picture committed before it: the chart's box covered in ink (labels, in the page before its arrangement).
  const stale = madeRun({ times: [150, 166, 183, 200, 250, 300], arranged: 16, paint: 150,
    charts: [() => [5, 5, 40, 20]],
    pictures: [[[5, 5, 40, 20]], [bar(5, 5)], [bar(5, 5)], [bar(5, 5)], [bar(5, 5)], [bar(5, 5)]] });
  check("trace: the frames right after a first paint that comes after the arrangement are not judged",
    stale.fails.length === 0, told(stale), "no fall, settled");
  // The decision across the arrangement (at 100 ms). Chart 0 keeps its box but is hidden (display none, a 0 x 0 box)
  // in the first two frames judged after it and shown again: its line lost there must be a fall, compared across.
  // Chart 1 is 10 pixels narrower after it (the two columns): a break, so its smaller count is no fall.
  const wide = (x, y) => [x, y, 48, 5];
  const across = madeRun({ times: [20, 36, 52, 200, 216, 232, 248], arranged: 100, paint: 0,
    charts: [(time) => (time >= 180 && time < 220 ? null : [5, 5, 40, 20]),
      (time) => (time < 100 ? [5, 35, 50, 20] : [5, 35, 40, 20])],
    pictures: [[bar(5, 5), wide(5, 35)], [bar(5, 5), wide(5, 35)], [bar(5, 5), wide(5, 35)], [bar(5, 35)],
      [bar(5, 35)], [bar(5, 5), bar(5, 35)], [bar(5, 5), bar(5, 35)]] });
  const [hidden, narrower] = across.report.charts;
  const decided = (chart) => chart && { break: chart.break, why: chart.breakWhy, falls: chart.falls,
    pixels: chart.pixels };
  check("trace: the comparison across the arrangement is decided on the chosen boxes",
    hidden !== undefined && hidden.break === false && hidden.falls.length > 0
      && narrower !== undefined && narrower.break === true && narrower.falls.length === 0,
    { hidden: decided(hidden), narrower: decided(narrower) },
    "the hidden chart compared across, its loss a fall; the narrower one a break, no fall");
}

// Nothing passes from one page's shots to the next: shots of a page that writes to local storage, then of a page that
// paints a square red if it can read that, green if it cannot, through the shots command itself (its own server and
// Chrome). As a store page writes its pick, and a product page opens the picked part.
const STORAGE_PAGES = {
  "writes.html": `<!doctype html><html><head><meta charset="utf-8"><title>writes</title></head><body>
<script>localStorage.setItem("frames-selfcheck", "written"); document.documentElement.classList.add("js");</script>
</body></html>
`,
  "reads.html": `<!doctype html><html><head><meta charset="utf-8"><title>reads</title>
<style>
html,body{margin:0;background:#ffffff}
#seen{width:60px;height:60px;background:#00ff00}
.read #seen{background:#ff0000}
</style>
</head><body><div id="seen"></div>
<script>
document.documentElement.classList.add(localStorage.getItem("frames-selfcheck") ? "read" : "unread", "js");
</script>
</body></html>
`,
};

async function selfStorage(folder, check) {
  fs.mkdirSync(path.join(folder, "site"), { recursive: true });
  for (const [name, html] of Object.entries(STORAGE_PAGES)) fs.writeFileSync(path.join(folder, "site", name), html);
  const out = path.join(folder, "shots");
  await shots([], { site: path.join(folder, "site"), pages: "writes.html,reads.html", out, widths: "390",
    themes: "light", modes: "reduce", ignore: [] });
  const got = nameOf(pixel(decode(fs.readFileSync(path.join(out, "reads-390-light-reduce-0.png"))), [30, 30]));
  check("shots: nothing a page stores reaches the next page's shots", got === "green", got,
    "green: the second page reads no storage");
}

// diff's own rules, with no Chrome: two folders of tiny shots, each with its shots.json. Against the before folder,
// the after folder has a pixel changed inside an ignored box (the same box in both: the same), a box that moved
// (differs), two sizes (differs), a pixel changed with nothing ignored (one pixel, named), a shot gone and a new one.
async function selfDiff(folder, check) {
  const image = (width, height, inked = []) => {
    const rgba = Buffer.alloc(width * height * 4, 255);
    for (const [x, y] of inked) rgba.set([0, 0, 0, 255], (y * width + x) * 4);
    return encode({ width, height, rgba });
  };
  const shots = {
    before: [["same.png", "p.html", [1, 1, 2, 2], image(4, 4)], ["moved.png", "p.html", [1, 1, 2, 2], image(4, 4)],
      ["sizes.png", "p.html", [1, 1, 2, 2], image(4, 4)], ["pixel.png", "q.html", null, image(4, 4)],
      ["gone.png", "q.html", null, image(4, 4)]],
    after: [["same.png", "p.html", [1, 1, 2, 2], image(4, 4, [[1, 1]])],
      ["moved.png", "p.html", [0, 1, 2, 2], image(4, 4)],
      ["sizes.png", "p.html", [1, 1, 2, 2], image(5, 4)], ["pixel.png", "q.html", null, image(4, 4, [[3, 2]])],
      ["new.png", "q.html", null, image(4, 4)]],
  };
  for (const [side, list] of Object.entries(shots)) {
    fs.mkdirSync(path.join(folder, side), { recursive: true });
    for (const [name, , , png] of list) fs.writeFileSync(path.join(folder, side, name), png);
    fs.writeFileSync(path.join(folder, side, "shots.json"), JSON.stringify({ chrome: "selfcheck",
      shots: list.map(([name, page, box]) => ({ name, page, boxes: { "#box": box } })) }));
  }
  const { ok, report } = await diff([path.join(folder, "before"), path.join(folder, "after")],
    { ignore: ["p.html#box"], out: path.join(folder, "out") });
  const found = (name) => report.differ.find((each) => each.name === name);
  const pictured = (name) => found(name) !== undefined && fs.existsSync(found(name).image);
  check("diff leaves out a change inside an ignored box that is the same in both", found("same.png") === undefined,
    found("same.png") || "the same", "the same");
  check("diff: an ignored box that moved makes its shot differ",
    found("moved.png") !== undefined && found("moved.png").ignoredBoxNotTheSame !== undefined && pictured("moved.png"),
    found("moved.png"), "differs, the boxes named, a difference image");
  check("diff: shots of two sizes differ", found("sizes.png") !== undefined && found("sizes.png").sizes !== undefined
    && pictured("sizes.png"), found("sizes.png"), "differs, the two sizes named, a difference image");
  check("diff counts a differing pixel and names the first", found("pixel.png") !== undefined
    && found("pixel.png").count === 1 && String(found("pixel.png").first) === "3,2" && pictured("pixel.png"),
    found("pixel.png"), "1 pixel, the first at [3, 2], a difference image");
  check("diff lists the names in one folder alone", String(report.onlyBefore) === "gone.png"
    && String(report.onlyAfter) === "new.png", { onlyBefore: report.onlyBefore, onlyAfter: report.onlyAfter },
    { onlyBefore: ["gone.png"], onlyAfter: ["new.png"] });
  check("diff fails when a shot differs", ok === false && report.compared === 4 && report.same === 1,
    { ok, compared: report.compared, same: report.same }, { ok: false, compared: 4, same: 1 });
}

async function selfPaintAndPerf(browser, origin, check) {
  {
    const figures = await loadOnce(browser, origin,
      { page: "index.html", width: 390, height: HEIGHTS.phone, slow: true });
    check("paint reads first paint, first contentful paint and largest contentful paint",
      figures.fp !== null && figures.fcp !== null && figures.lcp !== null, figures, "three figures");
    const tab = await tabFor(browser, { width: 390, height: HEIGHTS.phone });
    const complete = new Promise((resolve) => {
      const off = browser.on("Tracing.tracingComplete", (params) => { off(); resolve(params); });
    });
    await browser.send("Tracing.start", { transferMode: "ReturnAsStream",
      traceConfig: { includedCategories: CATEGORIES, recordMode: "recordAsMuchAsPossible" } });
    await navigate(tab, `${origin}/index.html`);
    await delay(1500);
    await browser.send("Tracing.end");
    const { stream } = await complete;
    const parsed = JSON.parse((await readStream(browser, stream)).toString("utf8"));
    const summary = summarise(Array.isArray(parsed) ? parsed : parsed.traceEvents, origin, PERF_SUMMARY);
    check("perf's trace holds the page's layout, paint and tasks",
      summary.layout.count > 0 && summary.paint.count > 0 && summary.mainThreadBusyMs > 0, summary, "each above 0");
    await tab.done();
  }
}

const COMMANDS = { selfcheck, shots, diff, trace, boxes, paint, perf };

async function main(argv) {
  const { command, words, options } = parse(argv);
  const run = COMMANDS[command];
  if (run === undefined) throw new Usage(`the commands: ${Object.keys(COMMANDS).join(", ")}`);
  const { ok, report } = await run(words, options);
  process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
  return ok ? 0 : 1;
}

process.once("SIGINT", () => stop(130));
process.once("SIGTERM", () => stop(143));
for (const event of ["uncaughtException", "unhandledRejection"]) {
  process.on(event, (error) => {   // never exit 1, which would read as a failed check
    process.stderr.write(`frames.js: crashed: ${error && error.stack ? error.stack : error}\n`);
    stop(2);
  });
}

main(process.argv.slice(2)).then((code) => { process.exitCode = code; }, (error) => {
  process.stderr.write(`frames.js: ${error instanceof Usage ? "" : "could not run: "}${error.message}\n`);
  process.exitCode = 2;
});
