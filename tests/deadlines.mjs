import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const code = readFileSync("folio/web/static/dashboard/deadlines.js");
const { timeline, calendar } = await import(
  "data:text/javascript;base64," + code.toString("base64")
);
const item = { title: "Study, math", date: "2027-03-14", status: "Drafting" };
const rows = timeline(
  [item, { ...item, source: "sample" }, { ...item, status: "Submitted" }],
  new Date(2027, 2, 13),
);
assert.equal(rows.length, 1);
assert.equal(rows[0].days, 1);
const text = calendar(rows);
assert.ok(text.includes("DTSTART;VALUE=DATE:20270314"));
assert.ok(text.includes("Study\\, math"));
assert.equal(text.match(/BEGIN:VALARM/g).length, 2);
console.log("Deadline, filtering and calendar checks passed");
