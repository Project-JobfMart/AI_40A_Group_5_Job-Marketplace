Feature: Keyword search
  Scenario: Search by required skill
    When I search for "NLP"
    Then I see 1 job

  Scenario: Nothing matches
    When I search for "plumber"
    Then I see 0 job
