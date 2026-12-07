Feature: Browse Jobs
  As any visitor
  I want to browse and search open jobs
  So that I can find a job that suits me

  Scenario: A guest can see the job list
    Given I am not logged in
    When I open the jobs page
    Then I see the job "Data Analyst"
    And I see the message "Browsing as a guest"

  Scenario: A job seeker can see the job list
    Given I am logged in as "job_seeker"
    When I open the jobs page
    Then I see the job "Data Analyst"

  Scenario: An employer can see the job list
    Given I am logged in as "employer"
    When I open the jobs page
    Then I see the job "Data Analyst"

  Scenario: Search by keyword
    Given I am not logged in
    When I search for "python"
    Then I see the job "Python Developer"
    And I do not see the job "Accountant"

  Scenario: Filter by job type
    Given I am not logged in
    When I filter by job type "internship"
    Then I see the job "Marketing Intern"
    And I do not see the job "Python Developer"

  Scenario: No results
    Given I am not logged in
    When I search for "nothingmatches"
    Then I see the message "No jobs found"

  Scenario: Closed jobs are never shown
    Given I am not logged in
    When I open the jobs page
    Then I do not see the job "Old Closed Job"

  Scenario: Opening a job shows its details
    Given I am not logged in
    When I open the job number 1
    Then I see the message "Flask web applications"

  Scenario: A job seeker can apply from the detail page
    Given I am logged in as "job_seeker"
    When I open the job number 1
    Then I see the message "Apply"
