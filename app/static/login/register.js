// Register page: show the company field for employers and the live password checklist.
(function () {
  var role = document.getElementById("role");
  var company = document.getElementById("company-field");
  var email = document.getElementById("email");

  role.addEventListener("change", function () { company.hidden = role.value !== "employer"; });

  var update = PasswordRules.bind(
    document.getElementById("password"),
    function () { return email.value; },
    document.getElementById("pw-rules")
  );
  email.addEventListener("input", update);
})();
