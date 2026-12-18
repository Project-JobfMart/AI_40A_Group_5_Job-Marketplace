document.addEventListener("DOMContentLoaded", () => {
  const password = document.getElementById("password");
  const confirm = document.getElementById("confirm_password");
  const show = document.getElementById("show-password");
  const hint = document.getElementById("match-hint");

  if (!password || !confirm) return;

  function updateMatch() {
    if (!confirm.value) {
      if (hint) hint.textContent = "";
      return;
    }
    if (hint) {
      const ok = password.value === confirm.value;
      hint.textContent = ok ? "Passwords match." : "Passwords do not match.";
      hint.style.color = ok ? "#059669" : "#dc2626";
    }
  }

  password.addEventListener("input", updateMatch);
  confirm.addEventListener("input", updateMatch);

  if (show) {
    show.addEventListener("change", () => {
      const type = show.checked ? "text" : "password";
      password.type = type;
      confirm.type = type;
    });
  }
});
