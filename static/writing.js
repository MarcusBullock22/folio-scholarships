// Rank only the applicant's own lines. The local planner never invents a claim.
export function evidence(profile, question) {
  const words = new Set(question.toLowerCase().match(/[a-z]{4,}/g) || []);
  const lines = [profile.achievements, profile.background]
    .filter(Boolean)
    .join("\n")
    .split(/\n+|(?<=\.)\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const weight = (line) =>
    [...new Set(line.toLowerCase().match(/[a-z]{4,}/g) || [])].filter((word) =>
      words.has(word),
    ).length;
  return [...new Set(lines)].sort((a, b) => weight(b) - weight(a)).slice(0, 5);
}

export function writingTools(profile, current, refresh, save) {
  const $ = (id) => document.getElementById(id);
  function suggest() {
    const facts = evidence(profile, current().prompt);
    $("facts").replaceChildren();
    if (!facts.length)
      $("facts").textContent =
        "Add achievements or résumé excerpts in your applicant profile.";
    for (const fact of facts) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = fact;
      label.append(input, document.createTextNode(fact));
      $("facts").append(label);
    }
  }
  $("useFacts").onclick = () => {
    const selected = [...$("facts").querySelectorAll(":checked")].map(
      (el) => el.value,
    );
    $("resume").value = [
      ...new Set([...$("resume").value.split("\n"), ...selected]),
    ]
      .filter(Boolean)
      .join("\n");
    if (profile.objective && !current().goals) {
      current().goals = $("goals").value = profile.objective;
      save();
    }
    $("writingNote").textContent =
      "The excerpts below are the only résumé text included in optional AI drafting.";
  };
  $("outline").onclick = () => {
    const item = current();
    if (!item.prompt.trim())
      return alert("Add the sponsor’s essay question first.");
    if (
      item.essay &&
      !confirm(
        "Replace this essay with a guided draft? Restore previous draft will undo it.",
      )
    )
      return;
    const question = item.prompt.toLowerCase();
    const focus = /leader|team/.test(question)
      ? "Describe the decision you led and who benefited"
      : /financial|need|cost/.test(question)
        ? "Describe the specific expense and its effect on your studies"
        : /challenge|overcome/.test(question)
          ? "Describe a setback and the choice you made"
          : "Open with a specific moment that answers the prompt";
    item.previous = item.essay;
    item.essay = $("essay").value = [
      item.story || "[" + focus + ".]",
      $("resume").value || "[Give one example from your experience.]",
      "[Explain the outcome and what you learned.]",
      item.goals || "[State your next academic or career goal.]",
      "[Explain how " +
        (item.title || "this award") +
        " would help you reach that goal.]",
    ].join("\n\n");
    refresh();
    save();
    $("essay").focus();
  };
  $("prompt").addEventListener("change", suggest);
  return suggest;
}
