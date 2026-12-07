// Small UI state for the reset form. The SERVER still checks everything;
// this only makes the page friendlier. It works without JavaScript too.
(function () {
    var form = document.getElementById("reset-form");
    var pw = document.getElementById("password");
    var confirmPw = document.getElementById("confirm_password");
    var hint = document.getElementById("match-hint");
    var toggle = document.getElementById("show-password");
    var button = document.getElementById("submit-btn");
    if (!form) { return; }

    function updateMatch() {
        if (!confirmPw.value) { hint.textContent = ""; return; }
        hint.textContent = (pw.value === confirmPw.value)
            ? "Passwords match." : "Passwords do not match yet.";
    }
    pw.addEventListener("input", updateMatch);
    confirmPw.addEventListener("input", updateMatch);

    toggle.addEventListener("change", function () {
        var type = toggle.checked ? "text" : "password";
        pw.type = type;
        confirmPw.type = type;
    });

    // Stop double submits (a second click would burn the single-use link).
    form.addEventListener("submit", function () {
        button.disabled = true;
        button.textContent = "Saving...";
    });
})();
