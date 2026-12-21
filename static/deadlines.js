const day = 86400000;
function localDay(now) {
  return Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
}

export function timeline(items, now = new Date()) {
  return items
    .filter(
      (a) =>
        a.title.trim() &&
        a.source !== "sample" &&
        a.date &&
        ["Researching", "Drafting"].includes(a.status),
    )
    .map((item) => ({
      item,
      days: Math.round((Date.parse(item.date) - localDay(now)) / day),
    }))
    .sort((a, b) => a.days - b.days);
}

export function calendar(rows, stamp = new Date()) {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Folio//Scholarships//EN",
  ];
  const clean = (s) =>
    s
      .replace(/\\/g, "\\\\")
      .replace(/[\r\n]+/g, " ")
      .replace(/[,;]/g, "\\$&");
  for (const { item } of rows) {
    const date = item.date.replaceAll("-", "");
    const uid = Array.from(
      new TextEncoder().encode(item.key || item.title + date),
      (b) => b.toString(16).padStart(2, "0"),
    ).join("");
    lines.push(
      "BEGIN:VEVENT",
      "UID:" + uid + "@folio.local",
      "DTSTAMP:" + stamp.toISOString().replace(/[-:]/g, "").split(".")[0] + "Z",
      "DTSTART;VALUE=DATE:" + date,
      "SUMMARY:" + clean("Due: " + item.title),
    );
    for (const n of [7, 1])
      lines.push(
        "BEGIN:VALARM",
        "TRIGGER:-P" + n + "D",
        "ACTION:DISPLAY",
        "DESCRIPTION:Scholarship deadline",
        "END:VALARM",
      );
    lines.push("END:VEVENT");
  }
  lines.push("END:VCALENDAR", "");
  return lines
    .map((line) => {
      let out = "",
        size = 0;
      for (const char of line) {
        const bytes = new TextEncoder().encode(char).length;
        if (size + bytes > 75) {
          out += "\r\n ";
          size = 1;
        }
        out += char;
        size += bytes;
      }
      return out;
    })
    .join("\r\n");
}

export function renderDeadlines(items, open) {
  const rows = timeline(items);
  const future = rows.filter((r) => r.days >= 0);
  const urgent = rows.filter((r) => r.days <= 7);
  const section = document.getElementById("dueList");
  section.replaceChildren();
  for (const { item, days } of rows) {
    const button = document.createElement("button");
    button.className = "deadline";
    button.textContent =
      (days < 0 ? "Overdue" : days === 0 ? "Today" : days + "d") +
      " · " +
      item.title +
      " · " +
      item.date;
    button.onclick = () => open(item);
    section.append(button);
  }
  document.getElementById("urgent").textContent =
    urgent.length + " overdue or due within 7 days";
  const download = document.getElementById("calendar");
  download.disabled = !future.length;
  download.onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([calendar(future)], { type: "text/calendar" }),
    );
    link.download = "Folio-deadlines.ics";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  };
}
