# The barcode scanner's library

The files for the shopper site's barcode scanner, for a phone whose browser has no barcode reader of its own: barcode-detector 3.2.3's one-file build, zxing-wasm 3.1.6's reader and the two licences. They are committed byte for byte as published, as the fonts are, so the site's build needs no Node and no npm; none of them is ever edited, and `tests/test_scanner_files.py` holds each to the table below. The design: `docs/barcode-scanner.md`, "The library: pinned, checked, licensed".

| File | Bytes | SHA-256 |
|---|---|---|
| `barcode-detector.js` | 43,758 | `915a6febe3edd6dab6a7c5a21f69cadd54e1d095cdde9a3eb62605b3db71bf60` |
| `zxing_reader.wasm` | 946,860 | `5003fb4b88c4fbd1fd518a2fd8c8ad365c519e183a08c03a322dddfea3cea84e` |
| `LICENSE-barcode-detector.txt` | 1,068 | `fb506e4ade12d7a9efa67c9d76a9a28c8e15d347ca49a69e48e29b40b34ad2ab` |
| `LICENSE-zxing-cpp.txt` | 11,358 | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` |

What each file is:

- `barcode-detector.js`: the library, which gives a browser without its own reader the Barcode Detection API's `BarcodeDetector`. It is the one-file build: a classic script, loaded by a script element, whose one top-level name is `BarcodeDetectionAPI`. It names the `.wasm` it goes with by that file's SHA-256, as `ZXING_WASM_SHA256`, and the zxing-cpp commit behind it, as `ZXING_CPP_COMMIT`. Its one outside address is jsDelivr's copy of zxing-wasm 3.1.6, where its default settings fetch the `.wasm` from.
- `zxing_reader.wasm`: zxing-cpp's barcode reader compiled to WebAssembly, the file whose SHA-256 the library names.
- `LICENSE-barcode-detector.txt`: the MIT License both packages ship.
- `LICENSE-zxing-cpp.txt`: zxing-cpp's Apache License 2.0.

## Sources

Both packages come from the npm registry, both under the MIT License; barcode-detector 3.2.3 names zxing-wasm 3.1.6, exactly, as its one dependency (each package's `package.json`). An integrity value is `sha512-` and the tarball's SHA-512 in base64, the value the registry records as each version's `dist.integrity`:

| Package | Tarball | Integrity value |
|---|---|---|
| barcode-detector 3.2.3 | https://registry.npmjs.org/barcode-detector/-/barcode-detector-3.2.3.tgz | `sha512-PLinpWGiOQoQH4X+YObWZ6iXeffXKDM3d4vnOD86481SvukIfvkf7jEE/tud9oI4HTDxtDdlHaFilA5Kn7Xa7A==` |
| zxing-wasm 3.1.6 | https://registry.npmjs.org/zxing-wasm/-/zxing-wasm-3.1.6.tgz | `sha512-mU7UNuvl+hOT+nlSOQTMHZ2tM8lRMsbjDIp5IO/+HmBl/FOq77q0OSZPJ3cm42A9c1MKU6Uve67FiGdkhsrT9g==` |

| File | Taken from |
|---|---|
| `barcode-detector.js` | barcode-detector 3.2.3's tarball, `package/dist/iife/ponyfill.js` |
| `zxing_reader.wasm` | zxing-wasm 3.1.6's tarball, `package/dist/reader/zxing_reader.wasm` |
| `LICENSE-barcode-detector.txt` | barcode-detector 3.2.3's tarball, `package/LICENSE`; zxing-wasm 3.1.6's `package/LICENSE` is the same bytes |
| `LICENSE-zxing-cpp.txt` | zxing-cpp's `LICENSE` at commit `2c3dcfeffa7878950a58c1703c86774a428b0c91`: https://raw.githubusercontent.com/zxing-cpp/zxing-cpp/2c3dcfeffa7878950a58c1703c86774a428b0c91/LICENSE |

All four were fetched from these addresses on 2026-11-27, each tarball checked against its integrity value and each file against the first table's SHA-256.

## Licences

Both packages are under the MIT License and ship the same `LICENSE` text, "Copyright (c) 2023 Ze-Zheng Wu", their only licence file. `LICENSE-barcode-detector.txt` is that text, unchanged.

The `.wasm` is zxing-cpp compiled, and zxing-cpp is under the Apache License 2.0, which neither package ships. So `LICENSE-zxing-cpp.txt` adds it: zxing-cpp's `LICENSE`, unchanged, at commit `2c3dcfeffa7878950a58c1703c86774a428b0c91`, the commit the library names as `ZXING_CPP_COMMIT`. Asked on 2026-11-27 for `NOTICE` at that commit, raw.githubusercontent.com answered 404 (not found): the commit's root has no NOTICE file to ship beside the licence.

zxing-wasm's own README, in its tarball, lists four licences for the code the project holds: zxing-cpp's Apache License 2.0, the Apache License 2.0 of its C++ binding (`src/cpp/ZXingWasm.cpp`), zint's BSD 3-Clause License and the MIT License of the rest. The binding's own licence file is not in the tarball and was not fetched. The reader seems to hold no zint: a byte search on 2026-11-27, ignoring case, found "zint" 71 times in each of the package's `writer` and `full` `.wasm` files and none in the `reader` one taken here.

The `.wasm` also holds what Emscripten, the compiler zxing-wasm's README names for its build, links in: its runtime and C++ library. That part was not read for notices of its own (`docs/barcode-scanner.md`, "Open points", 5).

## Fetching them again

With curl, openssl, tar and shasum, from the repository's root:

```sh
WORK=$(mktemp -d)
curl -sS --fail -o "$WORK/barcode-detector.tgz" https://registry.npmjs.org/barcode-detector/-/barcode-detector-3.2.3.tgz
curl -sS --fail -o "$WORK/zxing-wasm.tgz" https://registry.npmjs.org/zxing-wasm/-/zxing-wasm-3.1.6.tgz
curl -sS --fail -o "$WORK/LICENSE-zxing-cpp.txt" https://raw.githubusercontent.com/zxing-cpp/zxing-cpp/2c3dcfeffa7878950a58c1703c86774a428b0c91/LICENSE
openssl dgst -sha512 -binary "$WORK/barcode-detector.tgz" | openssl base64 -A; echo
openssl dgst -sha512 -binary "$WORK/zxing-wasm.tgz" | openssl base64 -A; echo
```

The last two lines print each tarball's integrity value without its `sha512-`: compare each with its integrity value in the table above, and stop if one differs. Then unpack both, each into a new empty folder, and print each file's SHA-256:

```sh
mkdir "$WORK/barcode-detector" "$WORK/zxing-wasm"
tar -xzf "$WORK/barcode-detector.tgz" -C "$WORK/barcode-detector"
tar -xzf "$WORK/zxing-wasm.tgz" -C "$WORK/zxing-wasm"
shasum -a 256 "$WORK/barcode-detector/package/dist/iife/ponyfill.js" "$WORK/zxing-wasm/package/dist/reader/zxing_reader.wasm" "$WORK/barcode-detector/package/LICENSE" "$WORK/zxing-wasm/package/LICENSE" "$WORK/LICENSE-zxing-cpp.txt"
```

Compare each with the first table's SHA-256 (both `LICENSE` files print the same one), and stop if one differs. Then copy them here under the table's names:

```sh
cp "$WORK/barcode-detector/package/dist/iife/ponyfill.js" src/shopper/static/scanner/barcode-detector.js
cp "$WORK/zxing-wasm/package/dist/reader/zxing_reader.wasm" src/shopper/static/scanner/zxing_reader.wasm
cp "$WORK/barcode-detector/package/LICENSE" src/shopper/static/scanner/LICENSE-barcode-detector.txt
cp "$WORK/LICENSE-zxing-cpp.txt" src/shopper/static/scanner/LICENSE-zxing-cpp.txt
```

Nothing from the tarballs is run.
