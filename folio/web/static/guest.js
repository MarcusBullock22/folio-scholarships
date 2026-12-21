// Nothing in this workspace is persisted. Each tab gets its own fictional records.
function sample(title, amount, status, offset) {
  const due = new Date();
  due.setDate(due.getDate() + offset);
  return {
    title,
    amount: String(amount),
    status,
    date: due.toISOString().slice(0, 10),
    limit: "500",
    prompt:
      "How would you use technology to improve a service in your community?",
    essay:
      status === "Drafting"
        ? "The sign-up sheet at our library had a problem. By the time we called families to offer a tutoring slot, most had already made other plans."
        : "",
    story: "",
    goals: "",
    previous: null,
  };
}

export function totals(items) {
  const counts = {
    Researching: 0,
    Drafting: 0,
    Submitted: 0,
    Awarded: 0,
    Declined: 0,
  };
  let awarded = 0,
    potential = 0;
  for (const item of items) {
    if (!item.title.trim()) continue;
    counts[item.status]++;
    const amount = Math.max(0, Number(item.amount) || 0);
    if (item.status === "Awarded") awarded += amount;
    else if (item.status !== "Declined") potential += amount;
  }
  const decisions = counts.Awarded + counts.Declined;
  return {
    counts,
    awarded,
    potential,
    rate: decisions
      ? Math.round((1000 * counts.Awarded) / decisions) / 10
      : null,
  };
}

export function startDemo() {
  const items = [
    sample("Library Fellowship", 1200, "Drafting", 8),
    sample("Civic Innovation Grant", 4000, "Submitted", 17),
    sample("Regional Scholars Fund", 2500, "Awarded", -19),
  ];
  return {
    items,
    profile: {
      level: "Graduate",
      gpa: "3.7",
      interests: "Python, analytics and community service",
    },
    stats: totals(items),
  };
}
