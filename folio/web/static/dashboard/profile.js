import { request } from "../store.js";

export function connectProfile(profile, save) {
  for (const field of document.querySelectorAll("[data-profile]")) {
    const key = field.dataset.profile;
    field.value = profile[key] || "";
    field.oninput = () => {
      profile[key] = field.value;
      save();
    };
  }
  const input = document.querySelector("#profileFile");
  const message = document.querySelector("#profileMessage");
  const target = document.querySelector('[data-profile="background"]');
  input.onchange = async () => {
    const file = input.files[0];
    if (!file) return;
    const data = new FormData();
    data.append("resume", file);
    input.disabled = true;
    try {
      const { text } = await request("/resume", data);
      if (text.length > target.maxLength)
        throw Error("Use a shorter résumé excerpt.");
      if (
        !confirm(
          "Save this document's text in your profile and replace any saved résumé excerpts?",
        )
      )
        return;
      target.value = text;
      target.oninput();
      message.textContent = "Résumé imported. You can edit the text above.";
    } catch (e) {
      message.textContent = e.message;
    } finally {
      input.disabled = false;
      input.value = "";
    }
  };
}
