Feature: Keyword search

  Scenario: Matching jobs are returned
    Given a job titled "Python Developer"
    When the user searches for "python"
    Then 1 job is returned
