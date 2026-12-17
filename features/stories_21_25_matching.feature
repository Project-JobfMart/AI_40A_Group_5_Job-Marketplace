 @story_23
  Scenario: Story 23 - Semantic and ESCO/ONET matching awards partial credit to similar skills
    Given an open job "Django Developer" by "Sem Labs" in "Kathmandu" requiring "Django"
    And a verified "seeker" user "sem@nepal.org" with password "Password123!"
    When I log in with email "admin@jobmart.np" and password "AdminPass123!"
    And I import ESCO taxonomy CSV mapping "Flask" to "Django" with weight "0.80"
    When I log in with email "sem@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 1 year experience and "Bachelors"
    And I add skill "Flask" at level "Intermediate"
    And I request the match API for the first job in "hybrid" mode
    Then the JSON match explanation should list "Django" as a partial match
