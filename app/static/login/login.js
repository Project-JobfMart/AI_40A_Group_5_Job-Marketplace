// GET ELEMENTS
const loginForm = document.getElementById("loginForm");

const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");

const emailField = document.getElementById("emailField");
const passwordField = document.getElementById("passwordField");

const togglePassword = document.getElementById("togglePassword");
const loginButton = document.getElementById("loginButton");


// SHOW / HIDE PASSWORD
togglePassword.addEventListener("click", function () {

    const isPassword = passwordInput.type === "password";

    passwordInput.type = isPassword ? "text" : "password";

    togglePassword.setAttribute(
        "aria-label",
        isPassword ? "Hide password" : "Show password"
    );

    togglePassword.innerHTML = isPassword
        ? "🙈"
        : `<svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.8">
             <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/>
             <circle cx="12" cy="12" r="3"/>
           </svg>`;
});


// EMAIL VALIDATION
function validateEmail() {

    const email = emailInput.value.trim();

    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailPattern.test(email)) {
        emailField.classList.add("invalid");
        return false;
    }

    emailField.classList.remove("invalid");
    return true;
}


// PASSWORD VALIDATION
function validatePassword() {

    const password = passwordInput.value;

    if (password.trim() === "") {
        passwordField.classList.add("invalid");
        return false;
    }

    passwordField.classList.remove("invalid");
    return true;
}


// REAL-TIME VALIDATION
emailInput.addEventListener("input", function () {
    if (emailField.classList.contains("invalid")) {
        validateEmail();
    }
});

passwordInput.addEventListener("input", function () {
    if (passwordField.classList.contains("invalid")) {
        validatePassword();
    }
});


// FORM SUBMISSION
loginForm.addEventListener("submit", function (event) {

    const emailValid = validateEmail();
    const passwordValid = validatePassword();

    if (!emailValid || !passwordValid) {
        event.preventDefault();
        return;
    }

    // Allow the form to submit to Flask.
    loginButton.disabled = true;
    loginButton.textContent = "Logging in...";
});


// SOCIAL LOGIN PLACEHOLDERS
document.querySelectorAll(".social-btn").forEach(function (button) {

    button.addEventListener("click", function () {

        const provider = button.dataset.provider;

        alert(
            provider +
            " login is not configured yet."
        );

    });

});