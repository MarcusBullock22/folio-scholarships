export function handoff(item, profile) {
  const fields = {
    name: profile.fullName,
    email: profile.email,
    school: profile.school,
    major: profile.major,
    degree: profile.degree,
    gpa: profile.gpa,
    essay: item.essay,
  };
  const notes = [];
  const count = (item.essay.match(/\S+/g) || []).length;
  if (item.source === "sample") notes.push("Fictional award");
  if (!item.title.trim()) notes.push("Missing award name");
  if (item.prompt.trim() && !count) notes.push("Essay missing");
  if (count && (!Number(item.limit) || count > Number(item.limit)))
    notes.push("Check word limit");
  if (/\[[^\]]+\]/.test(item.essay)) notes.push("Unfinished essay prompts");
  if (item.date && new Date(item.date + "T23:59:59") < new Date())
    notes.push("Past deadline");
  if (!item.date) notes.push("Deadline unknown");
  let url;
  try {
    const link = new URL(item.portal);
    if (link.protocol === "https:" && !link.username && !link.password)
      url = link;
  } catch {}
  if (!url) notes.push("Missing valid application URL");
  return { notes, url, fields };
}

export function review(current, profile, update, save) {
  const $ = (id) => document.getElementById(id);
  $("submitted").onclick = () => {
    if (
      !confirm(
        "Have you already submitted this application on the sponsor site? This only updates Folio.",
      )
    )
      return;
    current().status = $("status").value = "Submitted";
    update();
    save();
  };
  $("packet").onclick = () => {
    const item = current();
    const { notes, fields } = handoff(item, profile);
    const body = [
      item.title,
      item.portal || item.url,
      item.date,
      item.prompt,
      ...notes,
      ...Object.entries(fields)
        .filter(([, v]) => v)
        .map(([k, v]) => k + "\n" + v),
    ].join("\n\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([body], { type: "text/plain" }));
    link.download = "Folio-review.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  };
  return () => {
    const item = current(),
      { notes, url } = handoff(item, profile);
    $("review").textContent =
      notes.join(" · ") ||
      "Ready for your final review. Sponsor requirements may differ.";
    $("apply").hidden = !url || item.source === "sample";
    $("apply").href = url?.href || "#";
    $("submitted").disabled =
      item.source === "sample" || item.status === "Submitted";
    $("handoff").dataset.ready = String(!notes.length);
  };
}
