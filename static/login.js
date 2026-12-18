document.querySelector("#auth").onsubmit = async (event) => {
  event.preventDefault();
  try {
    const response = await fetch("/" + event.submitter.value, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Workspace": "1" },
      body: JSON.stringify({
        name: document.querySelector("#name").value,
        password: document.querySelector("#password").value,
      }),
    });
    if (response.ok) return location.reload();
    document.querySelector("#message").textContent =
      response.status === 429
        ? "Too many attempts. Try again in a minute."
        : (await response.json()).error;
  } catch {
    document.querySelector("#message").textContent =
      "Unable to connect. Check the server.";
  }
};
