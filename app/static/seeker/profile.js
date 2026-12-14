(() => {
    const form = document.getElementById("candidate-profile-form");
    const editButton = document.getElementById("edit-profile");
    const saveButton = document.getElementById("save-profile");
    const nameInput = document.getElementById("candidate-name");
    const avatar = document.getElementById("profile-avatar");
    const completionValue = document.getElementById("completion-value");
    const completionProgress = document.getElementById("completion-progress");
    const completionBar = document.getElementById("completion-bar");
    if (!form || !editButton || !saveButton || !nameInput) return;

    const editableFields = [...form.querySelectorAll("[data-profile-field]")];
    let editing = false;

    function updateCompletion() {
        const values = [
            nameInput.value.trim(),
            form.elements.headline.value.trim(),
            form.elements.phone.value.trim(),
            form.elements.location.value.trim(),
            form.elements.education.value.trim(),
            form.elements.bio.value.trim(),
            Number(form.elements.experience_years.value) > 0,
            form.dataset.hasSkills === "true",
        ];
        const percentage = Math.round(values.filter(Boolean).length / values.length * 100);
        completionValue.textContent = `${percentage}%`;
        completionProgress.setAttribute("aria-valuenow", String(percentage));
        completionBar.style.width = `${percentage}%`;

        const initials = nameInput.value.trim().split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join("");
        avatar.textContent = initials.toUpperCase() || "?";
    }

    function setEditing(enabled) {
        editing = enabled;
        editableFields.forEach(field => { field.disabled = !enabled; });
        editButton.textContent = enabled ? "Cancel" : "Edit Profile";
        saveButton.disabled = !enabled;
        if (enabled) nameInput.focus();
    }

    editButton.addEventListener("click", () => {
        if (editing) {
            form.reset();
            updateCompletion();
        }
        setEditing(!editing);
    });

    form.addEventListener("input", updateCompletion);
    form.addEventListener("submit", event => {
        if (!editing) {
            event.preventDefault();
            return;
        }
        if (!form.reportValidity()) {
            event.preventDefault();
            return;
        }
        saveButton.disabled = true;
        saveButton.textContent = "Saving...";
    });

    form.dataset.hasSkills = form.querySelector(".skill-item") ? "true" : "false";
    setEditing(false);
    updateCompletion();
})();
