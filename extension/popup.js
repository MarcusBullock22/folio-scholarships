const message = document.querySelector("#message"),
  action = document.querySelector("#action");
const clear = () => chrome.storage.session.remove("packet");
document.querySelector("#clear").onclick = async () => {
  await clear();
  window.close();
};
async function start() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  const run = async (func, ...args) =>
    (
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func,
        args,
      })
    )[0].result;
  const url = new URL(tab.url);
  if (url.origin === "http://127.0.0.1:5055") {
    const packet = await run(capture);
    if (!packet) {
      message.textContent =
        "Open a tracked award and resolve the review notes first.";
      return;
    }
    message.textContent =
      "Keep name, email, school, degree, major, GPA and essay in browser session memory for up to 10 minutes of use on " +
      packet.origin +
      "?";
    action.textContent = "Prepare packet";
    action.onclick = async () => {
      await chrome.storage.session.set({ packet });
      window.close();
    };
  } else {
    const { packet } = await chrome.storage.session.get("packet");
    if (!packet || Date.now() > packet.expires) {
      await clear();
      message.textContent = "Prepare a packet on local Folio first.";
      return;
    }
    if (url.origin !== packet.origin) {
      message.textContent =
        "This site does not match the saved application origin.";
      return;
    }
    message.textContent =
      "Select fields for " +
      url.origin +
      ". The site can read text immediately. Only fill where permitted.";
    const options = await run(formFields, packet.origin);
    const choices = [];
    for (const field of options) {
      const label = document.createElement("label"),
        select = document.createElement("select");
      label.textContent = field.name;
      select.add(new Option("Leave empty", ""));
      for (const [key, value] of Object.entries(packet.values))
        if (value) select.add(new Option(key, key));
      label.append(select);
      document.querySelector("#choices").append(label);
      choices.push({ select, field });
    }
    action.textContent = "Fill selected fields";
    action.onclick = async () => {
      if (Date.now() > packet.expires) {
        await clear();
        window.close();
        return;
      }
      const selected = choices
        .filter((x) => x.select.value)
        .map((x) => ({ ...x.field, value: packet.values[x.select.value] }));
      if (!selected.length) return;
      action.disabled = true;
      const result = await run(formFields, packet.origin, selected);
      await clear();
      message.textContent =
        result.filter((x) => x.filled).length +
        " fields filled. Review and submit directly on the site.";
    };
  }
  action.hidden = false;
}
start().catch(() => {
  message.textContent =
    "This page cannot use the helper. Use the review packet instead.";
});
