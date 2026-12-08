document.addEventListener("DOMContentLoaded", () => {
  const inputs = Array.from(document.querySelectorAll(".otp-input"));
  const form = document.getElementById("otp-form");
  const errorMessage = document.getElementById("error-message");
  const verifyButton = document.getElementById("verify-btn");
  const buttonText = document.getElementById("btn-text");
  const spinner = document.getElementById("btn-spinner");
  const resendButton = document.getElementById("resend-btn");
  const verifyView = document.getElementById("verify-view");
  const successView = document.getElementById("success-view");
  const endpoints = document.querySelector(".container").dataset;
  const csrf = document.querySelector('meta[name="csrf"]').content;
  let countdown = 30;
  let timer;

  inputs[0].focus();

  inputs.forEach((input, index) => {
    input.addEventListener("input", () => {
      clearError();
      input.value = input.value.replace(/\D/g, "").slice(-1);
      if (input.value && index < inputs.length - 1) inputs[index + 1].focus();
    });

    input.addEventListener("keydown", (event) => {
      if (event.key === "Backspace" && !input.value && index > 0) inputs[index - 1].focus();
      if (event.key === "ArrowLeft" && index > 0) inputs[index - 1].focus();
      if (event.key === "ArrowRight" && index < inputs.length - 1) inputs[index + 1].focus();
    });

    input.addEventListener("paste", (event) => {
      event.preventDefault();
      const pasted = event.clipboardData.getData("text").replace(/\D/g, "").slice(0, inputs.length);
      pasted.split("").forEach((digit, digitIndex) => {
        inputs[digitIndex].value = digit;
      });
      inputs[Math.min(pasted.length, inputs.length - 1)].focus();
      clearError();
    });
  });

  async function post(url, body) {
    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Verify-CSRF": csrf,
      },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Request failed. Please try again.");
    return data;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const code = inputs.map((input) => input.value).join("");
    if (!/^\d{6}$/.test(code)) {
      showError("Enter all 6 digits.");
      return;
    }

    setLoading(true);
    try {
      await post(endpoints.verifyUrl, { code });
      verifyView.classList.add("hidden");
      successView.classList.remove("hidden");
    } catch (error) {
      showError(error.message);
    } finally {
      setLoading(false);
    }
  });

  function startTimer() {
    countdown = 30;
    resendButton.disabled = true;
    resendButton.innerHTML = `Resend in <span id="timer">${countdown}</span>s`;
    clearInterval(timer);
    timer = setInterval(() => {
      countdown -= 1;
      const timerElement = document.getElementById("timer");
      if (timerElement) timerElement.textContent = countdown;
      if (countdown <= 0) {
        clearInterval(timer);
        resendButton.disabled = false;
        resendButton.textContent = "Resend code";
      }
    }, 1000);
  }

  resendButton.addEventListener("click", async () => {
    resendButton.disabled = true;
    try {
      await post(endpoints.resendUrl, {});
      clearError();
      inputs.forEach((input) => { input.value = ""; });
      inputs[0].focus();
    } catch (error) {
      showError(error.message);
    } finally {
      startTimer();
    }
  });

  function showError(message) {
    errorMessage.textContent = message;
    inputs.forEach((input) => input.classList.add("invalid"));
  }

  function clearError() {
    errorMessage.textContent = "";
    inputs.forEach((input) => input.classList.remove("invalid"));
  }

  function setLoading(loading) {
    verifyButton.disabled = loading;
    buttonText.textContent = loading ? "Verifying..." : "Verify email";
    spinner.classList.toggle("hidden", !loading);
  }

  startTimer();
});
