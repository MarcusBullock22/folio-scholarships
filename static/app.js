"use strict";
const $ = (id) => document.getElementById(id);
import { request as post, autosave } from "./store.js";
import { discover, stats } from "./overview.js";
const fields = [
  "title",
  "amount",
  "date",
  "status",
  "limit",
  "prompt",
  "story",
  "goals",
  "essay",
];
const blank = () => ({
  title: "",
  amount: "",
  status: "Researching",
  limit: "500",
  date: "",
  prompt: "",
  story: "",
  goals: "",
  essay: "",
  previous: null,
});
import { startDemo, totals } from "./guest.js";
const guest = document.body.dataset.uid === "0";
const state = guest
  ? startDemo()
  : await post("/state").catch((error) => {
      $("saved").textContent = "Unable to load workspace";
      alert(error.message);
      throw error;
    });
import { writingTools } from "./writing.js";
import { connectProfile } from "./profile.js";
const profile = state.profile;
let items = state.items.length ? [...state.items] : [blank()];
let current = items[0];
const { schedule: save, flush } = guest
  ? { schedule: () => stats(totals(items)), flush: async () => true }
  : autosave(state, () => ({ items, profile }), stats);
import { review } from "./handoff.js";
if (!guest) fields.push("portal", "receipt");
const reviewPanel = guest ? null : review(() => current, profile, update, save);
const suggest = guest
  ? null
  : writingTools(profile, () => current, update, save);
if (!guest) connectProfile(profile, save);
stats(state.stats);
$("saved").textContent = guest ? "Preview" : "✓ Connected";
function due(item) {
  if (!item.date) return "No deadline";
  const today = new Date();
  const days = Math.round(
    (Date.parse(item.date) -
      Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())) /
      86400000,
  );
  if (["Submitted", "Awarded", "Declined"].includes(item.status))
    return item.date;
  if (days < 0) return "Deadline passed";
  return days === 0
    ? "Due today"
    : days === 1
      ? "Due tomorrow"
      : "Due in " + days + " days";
}
function list() {
  const nav = $("list");
  nav.replaceChildren();
  items
    .filter((item) =>
      item.title.toLowerCase().includes($("search").value.toLowerCase()),
    )
    .forEach((item) => {
      const btn = document.createElement("button");
      btn.textContent = item.title || "Untitled application";
      const meta = document.createElement("small");
      meta.textContent = item.status + " · " + due(item);
      btn.append(meta);
      btn.setAttribute("aria-current", item === current);
      btn.onclick = () => {
        select(item);
      };
      nav.append(btn);
    });
  if (!nav.childElementCount) nav.textContent = "No matches";
}
function update(refreshList = true) {
  reviewPanel?.();
  if (refreshList) list();
  $("heading").textContent = current.title || "Untitled application";
  $("timing").textContent =
    (current.source === "sample" ? "SAMPLE · " : "") +
    due(current).toUpperCase();
  $("summary").textContent =
    current.status + " · " + (current.date || "Set a deadline below");
  const count = (current.essay.match(/\S+/g) || []).length;
  const limit = Number(current.limit);
  const valid = Number.isInteger(limit) && limit >= 1 && limit <= 3000;
  $("words").textContent = valid
    ? count +
      " / " +
      limit +
      " words" +
      (count > limit ? " · " + (count - limit) + " over" : "")
    : count + " words · set limit 1–3,000";
  $("words").classList.toggle("over", !valid || count > limit);
  $("meter").max = valid ? limit : 1;
  $("meter").value = valid ? count : 0;
  $("undo").hidden = current.previous == null;
  for (const id of ["docx", "txt"]) $(id).disabled = !count;
}
function select(item) {
  $("overview").hidden = true;
  $("editor").hidden = false;
  $("visit").hidden = !item.url;
  $("visit").href = item.url || "#";
  window.scrollTo(0, 0);
  current = item;
  suggest?.();
  if (!guest) $("writingNote").textContent = "";
  $("resume").value = $("file").value = $("search").value = "";
  for (const field of fields) $(field).value = item[field] || "";
  update();
}
function add(data) {
  const entry = { ...blank(), ...data };
  if (
    items.length === 1 &&
    JSON.stringify(items[0]) === JSON.stringify(blank())
  )
    items[0] = entry;
  else items.push(entry);
  select(entry);
  save();
  $("title").focus();
}
$("add").onclick = () => add({});
$("example").onclick = () =>
  add({
    source: "sample",
    title: "Community Scholars Award",
    status: "Drafting",
    date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
    prompt:
      "Describe a time you used your skills to solve a problem in your community.",
    essay:
      "Every Saturday, the first hour of our food drive went to counting boxes. I wondered what we could do with that hour if we tracked donations as they arrived.",
  });
$("remove").onclick = () => {
  if (!confirm("Delete this application and its drafts?")) return;
  items = items.filter((x) => x !== current);
  if (!items.length) items.push(blank());
  select(items[0]);
  save();
};
$("search").oninput = list;
for (const field of fields)
  $(field).oninput = () => {
    current[field] = $(field).value;
    update(["title", "date", "status"].includes(field));
    save();
  };
$("undo").onclick = () => {
  [current.previous, current.essay] = [current.essay, current.previous];
  $("essay").value = current.essay;
  save();
  update();
};
$("file").onchange = async () => {
  const file = $("file").files[0];
  if (!file) return;
  const data = new FormData();
  data.append("resume", file);
  try {
    const result = await post("/resume", data);
    if ($("file").files[0] === file) $("resume").value = result.text;
  } catch (e) {
    alert(e.message);
  }
};
if ($("generate"))
  $("generate").onclick = async () => {
    if (
      !confirm(
        "Send the listed fields to OpenAI for a draft? Your current essay will be kept as the previous draft.",
      )
    )
      return;
    const target = current;
    const before = JSON.stringify(target);
    const resume = $("resume").value;
    $("generate").disabled = true;
    $("generate").textContent = "Drafting…";
    try {
      const { title, prompt, goals, story, limit } = target;
      const result = await post("/draft", {
        title,
        prompt,
        goals,
        story,
        limit: Number(limit),
        resume,
        consent: true,
      });
      if (
        current !== target ||
        before !== JSON.stringify(current) ||
        resume !== $("resume").value
      )
        return alert(
          "Application changed. Draft discarded to protect your edits.",
        );
      current.previous = current.essay;
      current.essay = $("essay").value = result.text;
      save();
      update();
      $("essay").focus();
    } catch (e) {
      alert(e.message);
    } finally {
      $("generate").disabled = false;
      $("generate").textContent = "Generate a draft";
    }
  };
for (const ext of ["txt", "docx"])
  $(ext).onclick = async () => {
    const { title, essay } = current;
    try {
      const blob =
        ext === "txt"
          ? new Blob([essay], { type: "text/plain" })
          : await post("/export", { essay });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download =
        (title.replace(/[^a-z0-9_-]+/gi, "-").slice(0, 80) || "essay") +
        "." +
        ext;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (e) {
      alert(e.message);
    }
  };

const refresh = discover(
  profile,
  save,
  flush,
  () => items,
  (r) => {
    const found = items.find(
      (a) => a.key === r.key || (r.url && a.url === r.url),
    );
    if (found) return select(found);
    const { key, title, date, prompt, source, url } = r;
    add({
      key,
      title,
      date,
      prompt,
      source,
      url,
      amount: String(r.amount || ""),
    });
  },
);
import { renderDeadlines } from "./deadlines.js";
function home() {
  if (!guest) renderDeadlines(items, select);
  $("overview").hidden = false;
  $("editor").hidden = true;
  const next = items
    .filter(
      (a) =>
        a.date &&
        a.source !== "sample" &&
        ["Researching", "Drafting"].includes(a.status) &&
        !due(a).includes("passed"),
    )
    .sort((a, b) => a.date.localeCompare(b.date))[0];
  $("next").textContent = next
    ? next.title + " · " + due(next)
    : "Track your next deadline and compare awards.";
  refresh();
}
$("home").onclick = home;
$("logout").onclick = async () => {
  if (guest) return location.reload();
  if (await flush()) {
    await post("/logout", {});
    location.reload();
  }
};
if (!guest && localStorage.getItem("folio-v1")) {
  $("import").hidden = false;
  $("import").onclick = () => {
    if (
      !confirm(
        "Copy the old drafts from this browser to your signed-in account? Only import your own drafts.",
      )
    )
      return;
    const legacy = JSON.parse(localStorage.getItem("folio-v1"));
    items = [...legacy.map((x) => ({ ...blank(), ...x, url: "" })), ...items];
    save();
    list();
    $("import").hidden = true;
  };
}
if (!guest)
  setInterval(() => {
    if (!$("overview").hidden) renderDeadlines(items, select);
  }, 60000);
list();
home();
