// Change Password page: live checklist for the new password (the email comes from the server).
(function () {
  var form = document.getElementById("change-password-form");
  PasswordRules.bind(
    document.getElementById("new_password"),
    function () { return form.dataset.email || ""; },
    document.getElementById("pw-rules")
  );
})();
