// Live password checklist shared by the Register and Change Password pages.
// Progressive enhancement only: the server validates everything.
(function () {
  function checks(p, e) {
    var local = e.indexOf("@") > -1 ? e.split("@")[0].toLowerCase() : "";
    return {
      length: p.length >= 8 && p.length <= 128,
      uppercase: /[A-Z]/.test(p),
      lowercase: /[a-z]/.test(p),
      digit: /\d/.test(p),
      not_email: !(local.length >= 3 && p.toLowerCase().indexOf(local) > -1)
    };
  }

  function bind(input, getEmail, list) {
    function update() {
      list.hidden = input.value.length === 0;
      var result = checks(input.value, getEmail());
      Array.prototype.forEach.call(list.querySelectorAll("li"), function (li) {
        var met = result[li.dataset.rule];
        li.className = met ? "met" : "";
        li.textContent = (met ? "✓ " : "○ ") + li.textContent.replace(/^[✓○] /, "");
      });
    }
    input.addEventListener("input", update);
    update();
    return update;
  }

  window.PasswordRules = { checks: checks, bind: bind };
})();
