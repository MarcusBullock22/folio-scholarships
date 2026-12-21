// These functions run only on the active tab after a toolbar click.
function capture() {
  const panel = document.querySelector("#handoff");
  if (!panel || panel.dataset.ready !== "true" || panel.closest("[hidden]"))
    return null;
  const values = { essay: document.querySelector("#essay").value };
  for (const key of ["fullName", "email", "major", "degree", "school", "gpa"])
    values[key] = document.querySelector('[data-profile="' + key + '"]').value;
  return {
    origin: new URL(document.querySelector("#apply").href).origin,
    values,
    expires: Date.now() + 600000,
  };
}
function formFields(origin, assignments = []) {
  if (location.origin !== origin || location.protocol !== "https:") return [];
  const fields = [...document.querySelectorAll("input,textarea")];
  const options = [];
  fields.forEach((field, index) => {
    if (
      !["text", "email", "textarea"].includes(field.type) ||
      field.value ||
      field.disabled ||
      field.readOnly ||
      !field.checkVisibility({
        opacityProperty: true,
        visibilityProperty: true,
      }) ||
      !field.getClientRects().length
    )
      return;
    const name =
      field.labels?.[0]?.innerText ||
      field.getAttribute("aria-label") ||
      field.placeholder ||
      field.name;
    if (!name) return;
    const chosen = assignments.find(
      (x) => x.index === index && x.name === name,
    );
    if (!chosen) {
      options.push({ name, index });
      return;
    }
    if (field.maxLength >= 0 && chosen.value.length > field.maxLength) return;
    field.value = chosen.value;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
    options.push({ filled: true });
  });
  return options;
}
