Feature: Email verification and employer posting management

  Scenario: Unverified account cannot sign in
    Given a registered account that has not verified its email
    When the account owner signs in
    Then the sign-in page asks them to verify their email

  Scenario: Employer closes their own posting
    Given an employer has an open job posting
    When the employer closes that posting
    Then the posting is shown as closed
