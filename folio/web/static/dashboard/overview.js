import { request } from "../store.js";
const $ = (id) => document.getElementById(id);
const money = (n) =>
  n.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
const node = (tag, text) => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
export function stats(data) {
  $("potential").textContent = money(data.potential);
  $("awarded").textContent = money(data.awarded);
  $("pending").textContent = data.counts.Submitted;
  $("rate").textContent = data.rate == null ? "—" : data.rate + "%";
  $("bars").replaceChildren();
  const total = Object.values(data.counts).reduce((sum, n) => sum + n, 0);
  for (const [label, n] of Object.entries(data.counts)) {
    const row = node("div", ""),
      bar = node("progress", "");
    bar.max = total || 1;
    bar.value = n;
    bar.setAttribute("aria-label", label);
    row.append(node("span", label), bar, node("strong", n));
    $("bars").append(row);
  }
}

export function discover(profile, save, flush, getItems, open) {
  let listings = [],
    initialized = false,
    lastProfile = "",
    loading = false;
  function render() {
    const query = $("query").value.trim().toLowerCase();
    const sample = $("source").value === "sample";
    const results = listings.filter(
      (r) =>
        (r.source === "sample") === sample &&
        (!$("fit").value || $("fit").value === r.fit) &&
        [r.title, r.source, ...r.overlap]
          .join(" ")
          .toLowerCase()
          .includes(query),
    );
    if ($("order").value === "date")
      results.sort((a, b) =>
        (a.date || "9999").localeCompare(b.date || "9999"),
      );
    if ($("order").value === "amount")
      results.sort((a, b) => (b.amount || 0) - (a.amount || 0));
    $("found").textContent = results.length + " results";
    const container = $("results");
    container.replaceChildren();
    if (!results.length)
      container.append(
        node(
          "p",
          sample
            ? "No sample matches."
            : "No matches yet. Update matches after the first local import, or adjust the filters.",
        ),
      );
    const tracked = new Set(
      getItems().flatMap((a) => [a.key, a.url].filter(Boolean)),
    );
    let shown = 0;
    function more() {
      for (const r of results.slice(shown, shown + 20)) {
        const card = node("section", "");
        card.className = "card";
        card.append(
          node("b", r.source + " · " + r.score + " priority points"),
          node("h2", r.title),
          node("strong", r.fit),
          node("div", r.missing.join(" · ")),
        );
        card.append(
          node(
            "p",
            [
              r.amount ? money(r.amount) : "Amount unknown",
              r.date ? "Due " + r.date : "Date unknown",
              ...r.checks,
            ].join(" · "),
          ),
        );
        if (r.overlap.length)
          card.append(node("small", "Shared topics · " + r.overlap.join(", ")));
        const actions = node("div", "");
        actions.className = "row";
        const button = node(
          "button",
          tracked.has(r.key) || (r.url && tracked.has(r.url))
            ? "Open application"
            : "Track award",
        );
        button.onclick = () => open(r);
        if (r.url) {
          const link = node("a", "Check source ↗");
          link.href = r.url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          actions.append(link);
        }
        actions.append(button);
        card.append(actions);
        container.append(card);
      }
      shown += 20;
      if (shown < results.length) {
        const next = node("button", "Show more");
        next.onclick = () => {
          next.remove();
          more();
        };
        container.append(next);
      }
    }
    more();
  }
  async function refresh() {
    if (loading) return;
    if (
      initialized &&
      document.body.dataset.uid === "0" &&
      lastProfile === JSON.stringify(profile)
    ) {
      render();
      return;
    }
    loading = true;
    $("match").disabled = true;
    try {
      if (!(await flush())) return;

      const guest = document.body.dataset.uid === "0";
      const signature = JSON.stringify(profile);
      const data = guest
        ? await request("/demo/matches", profile)
        : await request("/matches");
      listings = data.listings;
      lastProfile = signature;
      if (!guest) {
        $("sync").textContent =
          Object.entries(data.feeds)
            .map(
              ([source, stamp]) =>
                source + " · " + new Date(stamp).toLocaleDateString(),
            )
            .join("   /   ") ||
          "Waiting for the first import. Update matches to reload the local catalog.";
      }
      if (guest && !initialized) $("source").value = "sample";
      initialized = true;
      render();
    } catch (e) {
      $("found").textContent = e.message;
    } finally {
      loading = false;
      $("match").disabled = false;
    }
  }
  for (const key of ["level", "gpa", "interests"]) {
    $(key).value = profile[key] || "";
    $(key).oninput = () => {
      profile[key] = $(key).value;
      save();
    };
  }
  $("match").onclick = refresh;
  $("query").oninput = render;
  for (const id of ["source", "fit", "order"]) $(id).onchange = render;
  return refresh;
}
