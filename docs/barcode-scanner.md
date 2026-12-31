# The barcode scanner

**Grade:** the public site's production grade, as for the shopper site: test-first, a planted bug for every rule, coverage of at least 95% on `collector`, `src/basket` and `src/shopper`, a fresh review before merge, the owner's look before merge (on the Mac, Chrome's device mode at phone widths), and the owner's read on a phone after the deploy.

**Status:** built on the branch `q35-scanner`, merged into main (2026-11-30) and deployed the same day, after that day's site run; the next morning's, 1 December 2026, put its files and its button on the site with no alert. Each file is served with its content type, and every one over 1,000 bytes compressed with brotli (`scan.css`, 941 bytes, is not); a first scan with the library fetches about 393 KB. The check on the phone ("On the phone, after the deploy") is still to come. What changed from this design during the build and the deploy is in its plan's "Deviations" ([barcode-scanner-plan.md](barcode-scanner-plan.md)). First a draft for the owner, 2026-11-27. The owner decided three things that day: it works on iPhones from day one; the button shows on every device, laptops included; and it shows on every product page and the site's root as well as beside the search box. The owner approved this design the same day. Every other choice is the design's call, marked [D1] to [D32] for the owner to check and overturn. A fact tagged [S7] to [S13] is the research's reading alone and UNVERIFIED ("Sources").

## What it is for

A shopper in the aisle taps "Scan a barcode", points the camera at a product and lands on its page. Today that shopper types the digits: the search box takes 8 to 14 digits, strips leading zeros, asks the site for `p/<barcode>.html` with HEAD, then offers a link or says "This site has no page for that barcode." (`src/shopper/static/search.js:127-131`, `:461-467`, `:75`). The scanner reads the digits and hands them to that. [store-first.md](store-first.md) left it out as a future change (`docs/store-first.md:27`); this is that change.

## What the shopper sees

| State | What shows | Words |
|---|---|---|
| Before the tap | A button under the search box | "Scan a barcode" |
| From the tap until the picture moves | The camera view opens over the page | "Starting the camera…" |
| Scanning | The camera's picture, a dashed outline where the barcode goes, a close button | "Hold the barcode in the frame, about a hand's length away." Small print: "The picture never leaves your device." Button: "Close" |
| 5 seconds with nothing read | The first line changes | "Not reading? Move back a little and hold steady." |
| Two different barcodes in the picture | The first line changes; nothing opens | "More than one barcode in view. Point at just one." |
| A read, and the site has its page | The digits, then the product's page opens | "Barcode 7290000000015" |
| A read, no page | The digits and the search's own line; the camera keeps reading | "This site has no page for that barcode." |
| A read, the site not reached | The search's own line; the camera keeps reading | "Could not reach the site just now. Try again." |
| No camera, or a page the browser gives no camera | The view closes; the line shows under the search box, which takes the focus | "No camera found. Type the numbers under the barcode instead." |
| Permission refused | The same | "The camera was not allowed. Type the numbers under the barcode instead." |
| A scanner file does not load, or the camera or the reader does not start | The same | "The scanner could not start. Type the numbers under the barcode instead." |
| A minute with nothing read | The same | "Nothing was read in a minute, so the camera was turned off. Type the numbers under the barcode instead." |

The words, and where each line shows, are a draft for the owner [D1]. The small print says "your device", not "your phone", because the button shows on laptops [D2]. A read gives no sound, no vibration and no green flash: green stays a deal's colour ([site-look.md](site-look.md), "Colour"), and the page opening is the answer [D3].

**The look** [D4]. The button wears the search box's dress: the 2.5-pixel ink edge and 5-pixel corners of `src/shopper/static/look.css:89`, bold words, no icon (the look has no icon set: `docs/site-look.md:56`), at least 48 pixels high. The view is a `<dialog>` opened full screen on the page's paper: "Scan a barcode" as its title, the picture in a label's frame (`docs/site-look.md:159`), the aiming outline drawn as the empty slot's dashed outline (`:166`), the state's line in bold and read aloud as it changes. Esc or "Close" closes it, and the focus returns to the button. Ink and paper only, every colour a token, no motion: the rules the stylesheet's tests hold (`tests/test_look.py:220`, `:329-335`).

**The method page** gains one entry beside "The store you pick." (`src/shopper/pages.py:650`) [D5], a draft for the owner:

> Scanning a barcode. On a store type's front page, a product's page and the root page, "Scan a barcode" opens this device's camera and reads a product's barcode from its picture, on the device itself: no picture is sent or kept, and the camera stops when the view closes, a page opens or the page is hidden. A code counts when its check digit holds, it is the only one in the picture and it reads the same twice in a row; the site is then asked for that product's page, as for a typed barcode. Where the browser has no barcode reader of its own, the site serves one: zxing-cpp (Apache License 2.0) through the barcode-detector library (MIT License), both from this site, with their licence texts beside them (assets/LICENSE-zxing-cpp.txt and assets/LICENSE-barcode-detector.txt).

## Where the button sits

The button goes on three kinds of page. The nine store front pages, which held the only search boxes until 31 December 2026, when the root got one too (`_search` in `src/shopper/pages.py`). Every product page, so that the next scan starts from the page the last one opened. And the site's root, the page a post links. Those last two were the owner's word (2026-11-27). The browse, method, record and basket pages get none. On a page with no search box, a failure's line shows under the button, and its "Type the numbers under the barcode instead" links to a search: the front page of the store type the shopper picked, or, when none is picked, the root's search box (its list of store types until 31 December 2026). Where the button sits on a product page and on the root, in the look's terms, is the plan's to settle [D32]. On a store page it sits as follows.

The button goes directly under the search box (after the line on the English names, on a day whose pages show them), not at its side [D6]: full width on a phone, as wide as its words on a desktop. At its side it would leave about 210 of a 390-pixel phone's width for typing (an estimate: a 150-pixel button and the page's 16-pixel gutters, `look.css:16`). The build writes it with the `hidden` attribute and the script shows it, so a browser without the script shows no dead button (`look.css:15`) [D7]. The results box, which the script put right after the search box before the scanner, went after the button; since 31 December 2026 it is between the two again (the owner: "I don't think "scan a barcode" should come between the search box and the results"). Print already leaves out the whole search section (`look.css:310`).

## How it loads

Nothing of the scanner is asked for before a tap. A page carries this much more before it, and no more [D8]:

- the button, about 105 bytes on each of the nine store pages, every product page (about 25,000: 24,730 in the Mac's copy of the site on 2026-11-27) and the root, naming the scanner's file in a `data-scan` attribute;
- its rule in the stylesheet, under 255 bytes: the published stylesheet is 21,744 bytes and its test caps it under 22,000 (`tests/test_assets.py:77-81`);
- the tap's wiring in `search.js`, expected under 1,500 bytes (23,770 today), measured and written in the build's Deviations. The script is edited around its NORMALIZE table (`search.js:69-73`), whose escapes stay as written.

On the tap, `search.js` adds one script element for the scanner's file, once a page, and hands it the page lookup, the search box and the results box. A script element, not `import()`, so that the Node tests can stand in for it [D9]. The button is off from the tap until the view opens or a failure line shows, so a second tap asks for nothing twice. The files, all under `assets/` with hashed names (`src/shopper/assets.py:32-35`):

| File | Bytes | Compressed | Asked for |
|---|---|---|---|
| `scan.<hash>.js`, the site's own | about 8,000 | about 3,000 | on the first tap |
| `scan.<hash>.css`, the view's rules | about 1,500 | under 1,000 | with it |
| `barcode-detector.915a6febe3.js` | 43,758 | 14,971 (gzip -9, measured) | only where the browser has no EAN-13 reader of its own |
| `zxing_reader.5003fb4b88.wasm` | 946,860 | 407,682 (gzip -9, measured); 321,338 (brotli, the research's) | with it |

The view's rules are a file of their own because the stylesheet's cap has room for the button's rule only [D10]. The other way is to raise the cap to 23,000 and keep one stylesheet, which every first visit then pays for. `scan.js` names its three files by plain name between two markers and the build writes their hashed names in, as it writes the fonts' into the stylesheet (`assets.py:55`); each is resolved beside `scan.js`'s own address [D11]. The view opens once its stylesheet has loaded.

## The library: pinned, checked, licensed

`barcode-detector` 3.2.3: published 2026-10-19, MIT, depending on `zxing-wasm` 3.1.6 exactly; 3.2.4 and 3.2.5 are under a month old [S2]. Its files are committed as published, as the fonts are, under `src/shopper/static/scanner/` [D12]:

| File in the repository | From | Bytes | SHA-256 |
|---|---|---|---|
| `barcode-detector.js` | `barcode-detector@3.2.3`, `dist/iife/ponyfill.js` | 43,758 | `915a6febe3edd6dab6a7c5a21f69cadd54e1d095cdde9a3eb62605b3db71bf60` |
| `zxing_reader.wasm` | `zxing-wasm@3.1.6`, `dist/reader/zxing_reader.wasm` | 946,860 | `5003fb4b88c4fbd1fd518a2fd8c8ad365c519e183a08c03a322dddfea3cea84e` |
| `LICENSE-barcode-detector.txt` | either package's `LICENSE` (the same bytes): MIT, "Copyright (c) 2023 Ze-Zheng Wu" | 1,068 | `fb506e4ade12d7a9efa67c9d76a9a28c8e15d347ca49a69e48e29b40b34ad2ab` |
| `LICENSE-zxing-cpp.txt` | zxing-cpp's `LICENSE` at commit `2c3dcfeffa7878950a58c1703c86774a428b0c91`: Apache License 2.0 | 11,358 | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` |

All four were read on 2026-11-27 [S3] [S4]. The one-file build is taken, not the module build's two files: it loads by a script element and registers one name, `BarcodeDetectionAPI` [S3]. The `.wasm` is zxing-cpp compiled, and the npm packages ship only their own MIT text, so the site adds zxing-cpp's licence itself [D13]: the commit is the one the library's file names, and its root holds no NOTICE file [S3] [S4]. Both texts ship under `assets/` by their own names, as the fonts' do (`assets.py:51-52`). A `README.md` in the folder gives the table, each npm tarball's address and integrity value [S2], and how to fetch the files again.

Tests hold the pin [D14]: each committed file's bytes and SHA-256 are the README's (as `tests/test_assets.py:28-35` holds the fonts); the `.wasm`'s SHA-256 is the one the library's own file carries as `ZXING_WASM_SHA256` [S3]; and the library's file holds exactly one `http` address, the jsDelivr one below.

## How the files are served

- **Content type.** The site sends `nosniff` [S6], and the site run refuses to upload anything, before any put, when one file has no content type (`src/basket/site.py:186-198`). So `.wasm` joins both lists as `application/wasm`, in the commit that adds the file: `CONTENT_TYPES` (`site.py:82-84`) and a new `assets/*.wasm` line in `scripts/publish.sh`. There the `*.js` line (`:127`) would also take `assets/*.js` and put it again on every hand upload, so it leaves `assets/` out, and an `assets/*.js` line joins the other assets' (`:128-131`) with `--size-only`.
- **Put once.** The site run puts an asset only when the bucket lacks its name (`site.py:178-184`), before any page (`site.py:172`). No lifecycle rule is needed (`site-template.yaml:34-42` has none for `assets/`), and the run's role may already put `assets/*` (`template.yaml:685`). The site's stack does not change.
- **Caching and compression.** `max-age=300`, as every file (`site.py:85`, `publish.sh:119`) [D15]. CloudFront compresses here (`site-template.yaml:77-78`): the live `search.js`, 23,770 bytes, arrived as 8,040 with brotli [S6]. AWS lists `application/wasm` among the types it compresses, for files of 1,000 to 10,000,000 bytes, and says it skips compression at times [S5].
- **Nothing blocks it.** The live pages send no Content-Security-Policy and no Permissions-Policy [S6], and the site is HTTPS only (`site-template.yaml:74`), which a browser asks before it gives a page the camera (UNVERIFIED [S8]).

## Reading a barcode

One code path, the `BarcodeDetector` interface. `scan.js` uses the browser's own when `BarcodeDetector.getSupportedFormats()` includes `ean_13`: Chrome on Android has had one since 83, Chrome on a desktop on macOS and ChromeOS only, Safari only behind a preference [S1]. On Android it needs Google Play Services 19.7.42 or later, so the format list is the test, not the name's presence (UNVERIFIED [S7]). Otherwise `scan.js` loads the library and uses its `BarcodeDetector`. Three rules:

1. **The `.wasm`'s address is set before the detector is made.** Left alone, the library fetches `https://fastly.jsdelivr.net/npm/zxing-wasm@3.1.6/dist/reader/zxing_reader.wasm`, and its constructor starts that fetch at once [S3]. So `prepareZXingModule({overrides: {locateFile}})`, naming the site's own file, comes first. The wrong order is silent: the scanner works and the page calls a CDN.
2. **A built-in reader that throws on a read is replaced by the library's, once** [D16]. A second failure is "The scanner could not start."
3. **A switch for checks.** `?scan=library` in the page's address takes the library's path where the browser has its own, as the word index had a switch of its own, `?words=on`, until it became every visitor's search [D17].

It asks for EAN-13, EAN-8 and UPC-A, less any the detector does not list [D18]. Not UPC-E: its eight digits are a short form whose check digit belongs to the long form (GS1's format as remembered, not read for this design: UNVERIFIED).

**What counts as a read** [D19]. A wrong product's page is the failure to prevent, and the only accuracy figures found are vendors' own, for still photos (UNVERIFIED [S12]). Four guards, in order:

1. The digits pass `barcodeOf` (`search.js:127-131`) and the GS1 check digit: the script's twin of `basket.barcode.is_gs1` (`src/basket/barcode.py:29-36`), held to it by a shared test. A code that fails is dropped without a word. This loses no product: only GS1 barcodes have a page (`docs/shopper-site.md:60`).
2. It is the only valid code in the picture. Two different ones open nothing.
3. The same code comes from two attempts running. Anything else between them starts the count again.
4. The site has its page: the HEAD the typed search makes, through one function both now share. On 200 the camera stops and the page opens; typed search still shows its link, unchanged.

The whole picture is read, so the outline is an aiming aid, not a crop [D20]. One attempt at a time, at most one every 150 milliseconds [D21]. A code with no page is asked for once in each opening of the view [D22].

## The camera's life

The camera is asked for on the tap, with the library fetched at the same time [D23]: the back camera as a preference, not a demand (`facingMode` ideal `environment`), so that a laptop's one camera still opens, which the Mac check confirms; a 1920 by 1080 picture; no sound [D24]. The video element carries `playsinline` and `muted`, which an iPhone needs to play it in the page (UNVERIFIED [S8]). The request comes a moment after the tap, once the scanner's file has arrived; that no browser wants it inside the tap itself is UNVERIFIED, and the phone check shows it.

One function stops every track and clears every timer, and every way out calls it [D25]: "Close", Esc, a page opening, `pagehide`, the page going hidden (a tab switch, a locked phone), a minute since the view opened or the last read, and each failure. A hidden page closes the view; it never waits with the camera on. Coming back with the browser's Back finds the store page with the view closed.

## Holding it too close

iPhones from the 14 Pro blur a barcode held close; Apple's advice to app makers is to zoom, so that the phone is held further back (UNVERIFIED [S10]). Release one answers with words and pixels, not zoom [D26]: the first line names the distance, the larger picture keeps a barcode readable from there, and the 5-second line says to move back. Zoom is left out: Safari lists it among a camera's settings since 17, but nothing found shows it working in a page, and on a phone with three cameras it may change lens (UNVERIFIED [S10] [S11]). The phone check says whether it is needed.

## What the site check adds

`shopper.check` reads `href` and `src` only (`src/shopper/check.py:295`, `:314`) and refuses anything in `assets/` it does not know (`:430-432`). It gains [D27]:

- `assets/` also admits the scanner's six files, and the four hashed ones carry their bytes' hash in their names (`:442-444`).
- Every store page, every product page and the root hold exactly one scan button, `hidden`, whose `data-scan` is the build's scanner file at the page's depth; no other page holds one.
- The built `scan.js` names exactly its three files, each in `assets/`. `scan.js`, `scan.css` and `search.js` hold no `http:` or `https:` address (`search.js` holds none today), and `scan.css` no `url(` and no `@import`.

A page's one script tag stays `search.js` alone (`check.py:291-293`): the scanner's script element is made in the browser, on the tap.

## Tests, without a camera

`scan.js` is tested as `search.js` is: under Node (22.11.0 in CI, `.github/workflows/ci.yml:22`), in a fake page (`tests/search_harness.js:142-189`), from pytest. A second harness [D28] supplies what a camera view touches: a `getUserMedia` whose tracks count their `stop()`, or that fails by name; a built-in `BarcodeDetector` with a chosen format list and a script of frames; the library's global, recording the order of its calls; a dialog, a video, `location.assign`; timers the test steps by hand, so no clock is read; and the events `pagehide`, `visibilitychange` and Esc. A test gives frames and reads back what the view said, what was asked for, where the page went, and that every track stopped with no timer left.

One more test [D29] runs the real library and `.wasm` under Node on a barcode drawn from `shopper.bars`' own modules, with a `fetch` that serves the site's file and refuses any other address. Whether the library runs under Node 22.11.0 is UNVERIFIED; if it does not, the Mac check's Network read carries that proof alone.

Also: the scripts' words pass the pages' word rules (no NEVER phrase, no "we", "our" or "us"); the typed-barcode tests pass unchanged (`tests/test_search_js.py:138-178`; their sample code, 7290000000017, fails the check digit, so the scanner's tests take a valid one, such as 7290000000015); the stylesheet stays its design's appendix byte for byte (`tests/test_look_appendix.py:26-29`), so the button's rule lands in both; the golden pages are pinned anew, the reason in the commit (`tests/test_golden_90.py:16`). About 40 planted bugs named "(q35 scanner)", one for every rule: each guard of a read, each way the camera stops, each failure's words, the address set first, nothing asked before the tap, the button hidden without the script, both content types, each check rule, each pin.

## The Mac check and the phone check

**On the Mac, before merge**, on a build served as [operations.md](operations.md)'s "Review" serves it (`http://127.0.0.1:8000`; its Python 3.13 sends `.wasm` as `application/wasm`):

- Chrome, the built-in path (its format list read in the console first: that it holds `ean_13` on macOS is UNVERIFIED [S7]), at 390 pixels and at desktop width, light and dark. The Network panel shows no scanner file before the tap, and no library or `.wasm` after it.
- The library's path: Chrome with `?scan=library`, and Safari, which has no reader by default [S1] (whether Safari gives a page on plain `http://127.0.0.1` the camera is UNVERIFIED). The four files come from the Mac, and nothing is asked of another host.
- A real product read from the webcam; a book's barcode, for "no page"; the camera blocked in the browser's settings; the `.wasm` blocked in the developer tools; the network off after the camera starts. After Close, Esc, a read, a tab switch and a minute's wait, the Mac's camera light is off.

**On the phone, after the deploy**, on the live site. First, from the Mac, the four files' live headers: content type, compression, bytes. Then on the owner's iPhone, in Safari: the tap to a live picture, timed on mobile data, first use and second; a product read to its page, then the next product scanned from that page; whether a second scan asks for permission again (UNVERIFIED [S9]: it may); a refusal, then typing; a code with no page; the phone locked mid-scan; a barcode held close, then at a hand's length. Then the same link opened inside the LinkedIn app, the route a post's reader takes. On an Android phone, if one is at hand: no `.wasm` is fetched.

## Cost

Rates as [site-look.md](site-look.md)'s "Cost" takes them: $0.025 a GB-month of storage, $0.0055 for 1,000 writes; UNVERIFIED, not read from AWS's price list for this design.

- **Storage.** 946,860 + 43,758 + 12,426 of licences + about 9,500 of the site's two files + 21,980 of the stylesheet under its new name: about 1.03 MB, once. 0.001 GB × $0.025 = $0.00003 a month.
- **Writes.** Seven files, once, the six and the stylesheet under its new name: $0.00004. Every page and `search.js` go up every morning already, so the button adds no write. It adds about 2.6 MB to a morning's upload (about 25,000 product pages at about 105 bytes each), and the site bucket keeps each page's earlier versions for 30 days: about 78 MB more stored, about $0.002 a month.
- **Transfer.** A first scan on a phone with no reader of its own fetches about 0.34 to 0.43 MB, or 1.0 MB when CloudFront skips compression [S5]; a phone with its own, about 4 KB. A thousand first scans a month is 0.34 to 1.0 GB: inside CloudFront's free tier as before ([shopper-site.md](shopper-site.md), "Cost").
- **Lambda.** Each function's package carries about 1 MB more before compression (both take all of `src/`: `template.yaml:84`, `:576`). The run puts seven more files, once, the six and the stylesheet under its new name.
- **Total: under one cent a month.**

## Deploy

Before merge, `docs/README.md` gains this document's line and operations.md's "Review" gains the Mac check above. Then, on the owner's go, a deploy of its own [D30]. The collector's stack takes the new code (the build, and the upload's `.wasm` type); the site's stack does not change. The next site run puts seven assets, the six and the stylesheet under its new name, then the pages. A page or a `search.js` cached for its five minutes meets the other half safely in either order: an old script finds no button, and an old page has none to show. Then the phone check. Going back is a revert and a deploy: the next run writes the store pages without the button, and the assets stay, named by nothing, since nothing in the code deletes.

## Non-goals

- Scanning several products into a list (a later shopping-list agent's ground).
- QR codes, UPC-E, and every code but EAN-13, EAN-8 and UPC-A.
- A camera picker on laptops; a torch; zoom; reading a photo from the phone's library.
- A Content-Security-Policy, which would make an outside call impossible, not merely tested against: a later change to the site's stack [D31].

## Anti-goals

A failure even if the scanner works:

- A page asking any other site for anything, the library's default `.wasm` address above all.
- The camera on with no camera view open and in front.
- A wrong product's page opened.
- A scanner file fetched before a tap, or the stylesheet over its cap.
- Typed search changed in any way a shopper can see.
- A picture, a frame or a read code kept or sent: only the request for the product's page leaves the device, as when the digits are typed.
- A button that shows without the script, or a failure that says nothing.
- A morning's upload stopped by a file with no content type.

## Open points

1. **Settled by the owner (2026-11-27):** product pages and the root carry the button too ("Where the button sits").
2. **An iPhone may ask for the camera on every scan**, since each scan opens a new page (UNVERIFIED [S9]). If it does, the answer is words on the method page or a change of flow: the owner's choice.
3. **Close focus and lens switching** on Pro iPhones ("Holding it too close"). What the phone check can prove depends on the owner's phone.
4. **Inside an app's own browser** (LinkedIn's, from a post) the camera may not be offered. Safari's engine has given other iPhone browsers the camera since iOS 14.3 (UNVERIFIED [S13]); what LinkedIn's does was not found. The failure words must show there.
5. **What Emscripten links into the `.wasm`** (its runtime and C++ library) may carry notices the npm packages do not ship. Not read for this design.
6. **How many products carry UPC-E only** is not known.
7. **The built-in reader's misreads** are measured nowhere found; the four guards apply to both readers alike.

## Sources

Read for this design on 2026-11-27:

- [S1] MDN's compatibility data, `api/BarcodeDetector.json`: https://raw.githubusercontent.com/mdn/browser-compat-data/main/api/BarcodeDetector.json
- [S2] The npm registry (versions, dates, licences, dependencies, each tarball's integrity value): https://registry.npmjs.org/barcode-detector and https://registry.npmjs.org/zxing-wasm
- [S3] The library's `dist/iife/ponyfill.js`, `README.md` and `LICENSE` at 3.2.3, under https://cdn.jsdelivr.net/npm/barcode-detector@3.2.3/ , and jsDelivr's listings of both packages, with each file's size and SHA-256: https://data.jsdelivr.com/v1/packages/npm/barcode-detector@3.2.3 and https://data.jsdelivr.com/v1/packages/npm/zxing-wasm@3.1.6 . The files were read and measured, not run.
- [S4] zxing-cpp's `LICENSE` at the commit the library names: https://raw.githubusercontent.com/zxing-cpp/zxing-cpp/2c3dcfeffa7878950a58c1703c86774a428b0c91/LICENSE
- [S5] AWS, "Serve compressed files": https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/ServingCompressedFiles.html
- [S6] The live site's response headers for `/` and `/search.js`, read with curl.

The research's reading of 2026-11-27, not read again for this design, so UNVERIFIED:

- [S7] Chrome's article on the Shape Detection API, https://developer.chrome.com/docs/capabilities/shape-detection , and Chromium's `BarcodeDetectionProviderImpl.java`.
- [S8] MDN on `getUserMedia`, https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia ; WebKit, "New video policies for iOS", https://webkit.org/blog/6784/new-video-policies-for-ios/
- [S9] WebKit bug 280394, open: https://bugs.webkit.org/show_bug.cgi?id=280394
- [S10] Apple's developer forum, thread 715568: https://developer.apple.com/forums/thread/715568 ; Safari 17.0's release notes, on `zoom`.
- [S11] WebKit bug 262416, open: https://bugs.webkit.org/show_bug.cgi?id=262416
- [S12] Dynamsoft's two benchmark pages, a vendor's own: https://dynamsoft.com/codepool/barcode-scanning-accuracy-benchmark-and-comparison.html and https://www.dynamsoft.com/codepool/benchmark-barcode-reading-javascript-zxing-wasm-dynamsoft-barcode-reader.html
- [S13] WebKit bug 208667: https://bugs.webkit.org/show_bug.cgi?id=208667
