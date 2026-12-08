document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("company-form");
  if (!form) return;

  const FIELDS = ["name", "industry", "size", "location", "website", "description"];
  const inputs = Object.fromEntries(FIELDS.map((f) => [f, form.elements[f]]));
  const editBtn = document.getElementById("edit-btn");
  const saveBtn = document.getElementById("save-btn");
  const message = document.getElementById("form-message");
  const avatar = document.getElementById("avatar");
  const title = document.getElementById("profile-title");
  const subtitle = document.getElementById("profile-subtitle");
  const csrf = document.querySelector('meta[name="csrf"]').content;

  let hasProfile = form.dataset.hasProfile === "true";
  let editing = false;
  let saved = readValues();

  function readValues() {
    return Object.fromEntries(FIELDS.map((f) => [f, inputs[f].value]));
  }

  function writeValues(values) {
    FIELDS.forEach((f) => { inputs[f].value = values[f] || ""; });
  }

  function setEditing(on) {
    editing = on;
    FIELDS.forEach((f) => { inputs[f].disabled = !on; });
    saveBtn.disabled = !on;
    editBtn.textContent = on ? "Cancel" : "Edit";
    if (on) inputs.name.focus();
  }

  function showMessage(text, type) {
    message.textContent = text;
    message.className = "message " + type;
    message.hidden = false;
  }

  function clearErrors() {
    message.hidden = true;
    form.querySelectorAll(".field").forEach((field) => field.classList.remove("invalid"));
    form.querySelectorAll(".field-error").forEach((p) => { p.textContent = ""; });
  }

  function showErrors(errors) {
    Object.entries(errors).forEach(([name, text]) => {
      const holder = form.querySelector(`[data-error-for="${name}"]`);
      if (holder) {
        holder.textContent = text;
        holder.closest(".field").classList.add("invalid");
      }
    });
  }

  function updateHeader(profile, initials) {
    avatar.textContent = initials;
    title.textContent = profile.name;
    subtitle.textContent = `${profile.industry} \u2022 ${profile.size} employees`;
  }

  editBtn.addEventListener("click", () => {
    clearErrors();
    if (editing) writeValues(saved); 
    setEditing(!editing);
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!editing) return;
    clearErrors();
    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";

    try {
      const response = await fetch("/api/company-profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify(readValues()),
      });
      const data = await response.json().catch(() => ({}));

      if (response.status === 422) {
        showErrors(data.errors || {});
        showMessage("Please fix the highlighted fields.", "error");
      } else if (!response.ok) {
        showMessage("Could not save. Please reload the page and try again.", "error");
      } else {
        saved = data.profile;
        writeValues(saved);
        updateHeader(saved, data.initials);
        hasProfile = true;
        editBtn.hidden = false;
        setEditing(false);
        showMessage("Company profile saved.", "success");
      }
    } catch (error) {
      showMessage("Network problem. Please try again.", "error");
    } finally {
      saveBtn.textContent = "Save Changes";
      saveBtn.disabled = !editing;
    }
  });

  setEditing(!hasProfile);
});
