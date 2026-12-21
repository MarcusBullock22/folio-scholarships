// Keep only one write in flight. New input waits for the previous revision.
const uid = Number(document.body.dataset.uid);
export async function request(path, data) {
  const form = data instanceof FormData;
  const headers = { "X-Workspace": "1", "X-Account": String(uid) };
  if (data && !form) headers["Content-Type"] = "application/json";
  const res = await fetch(path, {
    method: data ? "POST" : "GET",
    headers,
    body: data ? (form ? data : JSON.stringify(data)) : undefined,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw Error(
      error.error ||
        (res.status === 429
          ? "Rate limit reached. Please wait a minute."
          : "Request failed. Check file size and server settings."),
    );
  }
  return path === "/export" ? res.blob() : res.json();
}

export function autosave(initial, snapshot, onStats) {
  let revision = initial.revision,
    pending = false,
    active = null,
    timer;
  let previous = initial.items.map((item) => JSON.stringify(item));
  const status = document.querySelector("#saved");
  async function commit() {
    while (pending) {
      pending = false;
      const { profile, items } = snapshot();
      const serialized = items.map((item) => JSON.stringify(item));
      const changes = {};
      serialized.forEach((text, i) => {
        if (previous[i] !== text) changes[i] = items[i];
      });
      try {
        const result = await request("/state", {
          uid,
          revision,
          profile,
          size: items.length,
          changes,
        });
        previous = serialized;
        revision = result.revision;
        onStats(result.stats);
        status.textContent = "✓ Saved";
      } catch (e) {
        pending = true;
        status.textContent = "Unsaved";
        alert(e.message);
        return false;
      }
    }
    return true;
  }
  function flush() {
    clearTimeout(timer);
    if (!active) active = commit().finally(() => (active = null));
    return active;
  }
  function schedule() {
    pending = true;
    status.textContent = "Saving…";
    clearTimeout(timer);
    timer = setTimeout(flush, 600);
  }
  window.addEventListener("beforeunload", (e) => {
    if (pending || active) {
      e.preventDefault();
      e.returnValue = true;
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && pending) flush();
  });
  return { schedule, flush };
}
