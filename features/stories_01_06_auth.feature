Feature: User Accounts, Verification, Login, Reset, RBAC, and Password Change (Stories 1 to 6)

  @story_01
  Scenario: Story 1 - Registration creates hashed password account and rejects duplicates
    When I register as "Aakash" with email "aakash@student.np", password "Password123!", and role "seeker"
    Then the response should contain "Account created"
    And user "aakash@student.np" should have a non-plain password hash in the database
    When I register as "Aakash Dup" with email "aakash@student.np", password "Password123!", and role "seeker"
    Then the response should contain "already exists"

  @story_02
  Scenario: Story 2 - Expiring single-use verification link verifies account
    When I register as "Rachana" with email "rachana@student.np", password "Password123!", and role "seeker"
    And I visit my verification link
    Then the response should contain "verified"
    When I visit my verification link
    Then the response should contain "invalid or has expired"

  @story_03
  Scenario: Story 3 - Login starts session on valid credentials and reveals nothing on errors
    Given a verified "seeker" user "ribisha@student.np" with password "OldPassword1!"
    When I log in with email "ribisha@student.np" and password "WrongPassword!"
    Then the response should contain "Invalid email or password"
    When I log in with email "unknown@student.np" and password "WrongPassword!"
    Then the response should contain "Invalid email or password"
    When I log in with email "ribisha@student.np" and password "OldPassword1!"
    Then the response status should be 200
    And the JSON session API should show authenticated email "ribisha@student.np"

  @story_04
  Scenario: Story 4 - Forgot password token resets password securely
    Given a verified "seeker" user "safalb@student.np" with password "OldPassword1!"
    When I request a password reset for "safalb@student.np"
    And I reset my password using the reset token to "ResetPass99!"
    Then the response should contain "Password updated"
    When I log in with email "safalb@student.np" and password "ResetPass99!"
    Then the JSON session API should show authenticated email "safalb@student.np"

  @story_05
  Scenario: Story 5 - Role-based access restricts cross-role routes
    Given a verified "seeker" user "safalk@student.np" with password "Password123!"
    When I log in with email "safalk@student.np" and password "Password123!"
    And I visit "/employer/dashboard"
    Then the response status should be 403
    When I visit "/admin/users"
    Then the response status should be 403

  @story_06
  Scenario: Story 6 - Change password verifies old password before saving new one
    Given a verified "seeker" user "pwuser@student.np" with password "OldPassword1!"
    When I log in with email "pwuser@student.np" and password "OldPassword1!"
    And I change my password from "WrongOld1!" to "NewPassword2!"
    Then the response should contain "Current password is incorrect"
    When I change my password from "OldPassword1!" to "NewPassword2!"
    Then the response should contain "updated"
