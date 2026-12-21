import { request as post } from "../store.js";
const $ = (id) => document.getElementById(id);

// Resolve the current application again after asynchronous requests. A delayed
// response must never replace edits or move an essay into a different record.
export function connectDocuments(selected, save, update) {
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
      const target = selected();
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
          selected() !== target ||
          before !== JSON.stringify(target) ||
          resume !== $("resume").value
        )
          return alert(
            "Application changed. Draft discarded to protect your edits.",
          );
        target.previous = target.essay;
        target.essay = $("essay").value = result.text;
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
      const { title, essay } = selected();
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
}
