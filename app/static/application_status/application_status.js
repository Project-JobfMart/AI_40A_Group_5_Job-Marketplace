const message = document.getElementById("message");
const csrf = document.querySelector('meta[name="csrf-token"]');

document.querySelectorAll("[data-status]").forEach((button) => {
  button.addEventListener("click", async () => {
    const card = button.closest(".card");
    const status = button.dataset.status;

    if (status === "Rejected" && !confirm(`Reject ${card.dataset.name}?`)) return;

    const buttons = card.querySelectorAll("[data-status]");
    const wasDisabled = [...buttons].map((b) => b.disabled);
    buttons.forEach((b) => (b.disabled = true));
    message.hidden = true;

    try {
      const headers = { "Content-Type": "application/json" };
      if (csrf) headers["X-CSRFToken"] = csrf.content;

      const response = await fetch(card.dataset.url, {
        method: "POST",
        headers,
        body: JSON.stringify({ status }),
      });
      if (!response.ok) throw new Error("Request failed");
      const data = await response.json();

      const label = card.querySelector(".status");
      label.textContent = data.status;
      label.className = `status status-${data.status.toLowerCase()}`;
      card.querySelector(".updated").textContent = `Updated ${data.updated_at}`;
      buttons.forEach((b) => (b.disabled = b.dataset.status === data.status));
    } catch (error) {
      buttons.forEach((b, i) => (b.disabled = wasDisabled[i]));
      message.textContent = "Could not update the status. Please try again.";
      message.hidden = false;
    }
  });
});