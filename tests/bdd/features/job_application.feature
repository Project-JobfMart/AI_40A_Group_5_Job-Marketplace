Feature: Apply to a job and track my applications
  As a job seeker
  I need to apply to a job and track the status of my applications
  So that I know where I stand in each hiring process

  Background:
    Given an open job "Junior Python Developer" at "Himal Tech"

  Scenario: The job detail page offers an Apply button
    Given I am logged in as a job seeker
    When I open the job detail page for "Junior Python Developer"
    Then I see an Apply button
    And I do not see "Applied on"

  Scenario: Applying shows a confirmation
    Given I am logged in as a job seeker
    When I apply to "Junior Python Developer" with the note "I love Python"
    Then I am taken to My Applications
    And I see the text "Application submitted for Junior Python Developer at Himal Tech."
    And "Junior Python Developer" is listed with the status "Submitted"

  Scenario: Applying twice to the same job is prevented
    Given I am logged in as a job seeker
    And I have applied to "Junior Python Developer"
    When I apply to "Junior Python Developer" with the note ""
    Then I see the text "already applied"
    And I have exactly 1 application

  Scenario: After applying the job page shows my application instead of the Apply button
    Given I am logged in as a job seeker
    And I have applied to "Junior Python Developer"
    When I open the job detail page for "Junior Python Developer"
    Then I do not see an Apply button
    And I see the text "Applied on"

  Scenario Outline: My Applications shows the current status of every application
    Given I am logged in as a job seeker
    And I have applied to "Junior Python Developer"
    When the employer changes my application status to "<status>"
    And I open My Applications
    Then "Junior Python Developer" is listed with the status "<label>"

    Examples:
      | status      | label       |
      | submitted   | Submitted   |
      | in_review   | In review   |
      | shortlisted | Shortlisted |
      | interview   | Interview   |
      | rejected    | Rejected    |
      | hired       | Hired       |

  Scenario: My Applications can be filtered by status
    Given I am logged in as a job seeker
    And I have applied to "Junior Python Developer"
    When the employer changes my application status to "hired"
    And I open My Applications filtered by "submitted"
    Then I see the text "No applications with this status yet."

  Scenario: A new job seeker sees an empty state
    Given I am logged in as a job seeker
    When I open My Applications
    Then I see the text "You haven't applied to any jobs yet."

  Scenario: A closed job cannot be applied to
    Given a closed job "Old Role" at "Koshi Analytics"
    And I am logged in as a job seeker
    When I apply to "Old Role" with the note ""
    Then I see the text "no longer accepting applications"
    And I have exactly 0 applications

  Scenario: Visitors must log in to apply
    Given I am not logged in
    When I apply to "Junior Python Developer" with the note ""
    Then I am sent to the login page

  Scenario: Employers cannot apply
    Given I am logged in as an employer
    When I apply to "Junior Python Developer" with the note ""
    Then I see the text "403"
