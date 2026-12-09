const form = document.getElementById("loginForm");
const email = document.getElementById("email");
const password = document.getElementById("password");
const toggle = document.getElementById("toggle");
const submitBtn = document.getElementById("submitBtn");

// Show / hide password
toggle.addEventListener("click", () => {
  const show = password.type === "password";
  password.type = show ? "text" : "password";
  toggle.classList.toggle("on", show);
  toggle.setAttribute("aria-pressed", String(show));
  toggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
});

// Show or clear an error under a field
function setError(input, errId, message) {
  const el = document.getElementById(errId);
  el.textContent = message;
  el.hidden = !message;
  input.closest(".field").classList.toggle("bad", Boolean(message));
}

function validate() {
  let ok = true;
  const value = email.value.trim();
  if (!value) { setError(email, "emailErr", "Enter your email address."); ok = false; }
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) { setError(email, "emailErr", "Enter a valid email address."); ok = false; }
  else setError(email, "emailErr", "");

  if (!password.value) { setError(password, "passErr", "Enter your password."); ok = false; }
  else setError(password, "passErr", "");
  return ok;
}

// Clear an error as soon as the person starts fixing it
email.addEventListener("input", () => setError(email, "emailErr", ""));
password.addEventListener("input", () => setError(password, "passErr", ""));

// The server still does the real login check; this only catches obvious mistakes early
form.addEventListener("submit", (e) => {
  if (!validate()) {
    e.preventDefault();
    (email.value.trim() && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim()) ? password : email).focus();
    return;
  }
  submitBtn.disabled = true;
  submitBtn.textContent = "Signing in...";
});

// Re-enable the button if the person returns with the browser Back button
window.addEventListener("pageshow", () => {
  submitBtn.disabled = false;
  submitBtn.textContent = "Login";
});