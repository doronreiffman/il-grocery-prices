"use strict";
/* The marking on the two local pages, the read's and the review list's (offline/names/read.py; docs/product-names.md
   sections 1 and 6), set inline in each page when it is made, so a page is one file with nothing fetched.

   The page. `main` names the key its marks are kept under (data-key), the CSV's columns (data-columns), the column that
   tells a row is done (data-done) and the word for that ("read" or "decided", data-word). Each product is an `article`
   with its n and barcode as attributes, the only things read from it, and a control named as each other column: a tick
   box, which is "x" or empty in the CSV, a menu or a text box. A pair's menu (select[data-pair], the review page's)
   sets that section's rows that are still empty, leaves a decided one alone, and goes back to its first choice, so it
   never shows a decision its rows do not hold.

   The CSV: the header, then every row in the page's order, a field quoted when it holds a comma, a quote or a line
   break (a line feed: a text box holds no other), as Python's csv module reads it. The button puts it in the box and on
   the clipboard.

   The marks are kept in localStorage as they are made, {barcode: {column: value}}, and put back when the page opens.
   Each change reads what is kept again and writes that row alone over it, so a second tab's rows stay.

   Text goes on the page through textContent and value alone. tests/test_names_read.py runs this under Node. */
const NUMBERS = ["n", "barcode"];
const KEPT = "Marks are kept in this browser as they are made, and put back when this page opens again.";
const NOT_KEPT = "This browser refuses to keep marks: they will not survive a reload. Copy the CSV before closing it.";
const COPIED = "Copied. It is in the box too.";
const NOT_COPIED = "The browser refused to copy. The whole CSV is in the box: select it and copy it from there.";

function field(value) {
  return /[",\n]/.test(value) ? '"' + value.replaceAll('"', '""') + '"' : value;
}

function control(row, column) {
  return row.querySelector('[name="' + column + '"]');
}

function valueOf(row, column) {
  if (NUMBERS.includes(column)) return row.getAttribute("data-" + column);
  const found = control(row, column);
  if (found.type === "checkbox") return found.checked ? "x" : "";
  return found.value;
}

function putBack(row, column, value) {
  const found = control(row, column);
  if (found.type === "checkbox") found.checked = value === "x";
  else found.value = value;
}

function start() {
  const main = document.querySelector("main");
  const key = main.getAttribute("data-key");
  const columns = main.getAttribute("data-columns").split(",");
  const marks = columns.filter((column) => !NUMBERS.includes(column));
  const done = main.getAttribute("data-done");
  const rows = Array.from(document.querySelectorAll("article"));
  const kept = document.getElementById("kept");

  function count() {
    const read = rows.filter((row) => valueOf(row, done) !== "").length;
    const line = read + " of " + rows.length + " " + main.getAttribute("data-word");
    document.getElementById("progress").textContent = line;
  }
  function stored() {
    return JSON.parse(localStorage.getItem(key) || "{}");
  }
  function keep(changed) {
    try {
      const all = stored();
      for (const row of changed) {
        all[valueOf(row, "barcode")] = Object.fromEntries(marks.map((column) => [column, valueOf(row, column)]));
      }
      localStorage.setItem(key, JSON.stringify(all));
      kept.textContent = KEPT;
    } catch (error) {
      kept.textContent = NOT_KEPT;
    }
    count();
  }
  function open() {
    try {
      const all = stored();
      for (const row of rows) {
        const found = all[valueOf(row, "barcode")];
        if (found) for (const column of marks) putBack(row, column, found[column]);
      }
    } catch (error) {
      // the same refusal meets `keep`, which tells it
    }
    keep([]);   // nothing changed: whether the browser keeps marks is told before any is made
  }

  for (const row of rows) row.addEventListener("input", () => keep([row]));
  for (const menu of document.querySelectorAll("select[data-pair]")) {
    menu.addEventListener("input", () => {
      const pair = Array.from(menu.closest("section").querySelectorAll("article"));
      const empty = pair.filter((row) => valueOf(row, done) === "");
      for (const row of empty) putBack(row, done, menu.value);
      menu.value = "";
      keep(empty);
    });
  }
  document.getElementById("copy").addEventListener("click", async () => {
    const lines = [columns, ...rows.map((row) => columns.map((column) => valueOf(row, column)))];
    const text = lines.map((line) => line.map(field).join(",") + "\n").join("");
    document.getElementById("csv").value = text;
    let told = COPIED;
    try {
      await navigator.clipboard.writeText(text);
    } catch (error) {
      told = NOT_COPIED;
    }
    document.getElementById("told").textContent = told;
  });
  open();
}

start();
