  @story_21
  Scenario: Story 21 - Rule-based match computes five weighted scores totaling 0 to 100
    Given an open job "ML Engineer" by "AI Works" in "Kathmandu" requiring "Python, Flask"
    And a verified "seeker" user "rule@nepal.org" with password "Password123!"
    When I log in with email "rule@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 2 year experience and "Bachelors"
    And I add skill "Python" at level "Advanced"
    And I add skill "Flask" at level "Intermediate"
    And I request the match API for the first job in "rules" mode
    Then the JSON match response should return a total between 0 and 100
    And the JSON match response should have 5 weighted dimensions totaling total