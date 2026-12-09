// Put your backend signup endpoint here, e.g. "/api/auth/register"
const REGISTER_URL = "";

const tabs = document.querySelectorAll(".tab");
const panels = document.querySelectorAll(".panel");
const registerForm = document.getElementById("registerForm");

// ---------- Tab switching ----------
tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabs.forEach((t) => t.classList.toggle("active", t === tab));
    panels.forEach((p) => (p.hidden = p.id !== tab.dataset.panel));
  });
});

// ---------- Helpers ----------
function setError(input, text) {
  const field = input.closest(".field");
  field.classList.toggle("invalid", Boolean(text));
  field.querySelector(".error").textContent = text;
  input.setAttribute("aria-invalid", Boolean(text));
  return !text;
}

const isEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

// Clear a field's error as soon as the user edits it
document.querySelectorAll(".field input").forEach((input) => {
  input.addEventListener("input", () => setError(input, ""));
});

// ---------- Registration ----------
registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const { fullName, email, password, confirmPassword, terms } = registerForm.elements;
  const message = registerForm.querySelector(".message");
  const button = registerForm.querySelector(".btn");
  message.textContent = "";

  const checks = [
    setError(fullName, fullName.value.trim().length >= 2 ? "" : "Enter your full name."),
    setError(email, isEmail(email.value.trim()) ? "" : "Enter a valid email address."),
    setError(password, password.value.length >= 8 ? "" : "Use at least 8 characters."),
    setError(
      confirmPassword,
      confirmPassword.value && confirmPassword.value === password.value ? "" : "Passwords do not match."
    ),
    setError(terms, terms.checked ? "" : "Please accept the terms to continue."),
  ];

  if (checks.includes(false)) return;

  if (!REGISTER_URL) {
    message.textContent = "Form is valid. Backend is not connected yet, so no account was created.";
    return;
  }

  button.disabled = true;
  try {
    const response = await fetch(REGISTER_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        role: registerForm.elements.role.value,
        fullName: fullName.value.trim(),
        email: email.value.trim(),
        password: password.value,
      }),
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.message || "Registration failed.");

    registerForm.reset();
    document.querySelector('[data-panel="verify"]').click();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

// ---------- Other tabs (front-end checks only) ----------
document.querySelectorAll(".simple-form").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const inputs = [...form.querySelectorAll("input")];

    const checks = inputs.map((input) => {
      let error = "";
      if (input.id === "code" && !/^\d{6}$/.test(input.value)) error = "Enter the 6-digit code.";
      if (input.type === "email" && !isEmail(input.value.trim())) error = "Enter a valid email address.";
      if (input.id === "newPassword" && input.value.length < 8) error = "Use at least 8 characters.";
      if (input.id === "confirmNewPassword" && (!input.value || input.value !== inputs[0].value)) {
        error = "Passwords do not match.";
      }
      return setError(input, error);
    });

    form.querySelector(".message").textContent = checks.includes(false)
      ? ""
      : "Looks good. Backend is not connected yet.";
  });
});