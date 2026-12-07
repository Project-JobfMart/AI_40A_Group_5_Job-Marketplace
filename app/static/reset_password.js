(function () {
  var email = document.getElementById("email");
  var update = PasswordRules.bind(
    document.getElementById("new_password"),
    function () { return email.value; },
    document.getElementById("pw-rules")
  );
  email.addEventListener("input", update);
})();
