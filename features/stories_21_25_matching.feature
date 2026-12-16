Feature: Explainable 5-Dimension Matching, Notifications, Semantic Credit, and Skill Guidance (Stories 21 to 25)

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

  @story_22
  Scenario: Story 22 - Application status changes notify seeker and notifications mark as read
    Given an open job "Backend Dev" by "Notify Tech" in "Kathmandu" requiring "Python"
    And a verified "seeker" user "notif@nepal.org" with password "Password123!"
    When I log in with email "notif@nepal.org" and password "Password123!"
    And I apply to the first job with cover note "Notify me"
    When I log in with email "notifytech@co.np" and password "Password123!"
    And I update the first application status to "Interview"
    When I log in with email "notif@nepal.org" and password "Password123!"
    And I visit "/api/notifications"
    Then the response should contain "Interview"
    When I mark all notifications read via API
    And I visit "/api/notifications"
    Then the JSON unread notification count should be 0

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

  @story_24
  Scenario: Story 24 - Match explanation lists matched, partial, and missing skills clearly
    Given an open job "Platform Dev" by "Explain Tech" in "Kathmandu" requiring "Python, Docker"
    And a verified "seeker" user "exp@nepal.org" with password "Password123!"
    When I log in with email "exp@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 1 year experience and "Bachelors"
    And I add skill "Python" at level "Advanced"
    And I request the match API for the first job in "rules" mode
    Then the JSON match explanation should list "Python" as matched and "Docker" as missing

  @story_25
  Scenario: Story 25 - Skill guidance recommends missing high-impact skills for target jobs
    Given an open job "Cloud ML Intern" by "Guide Labs" in "Kathmandu" requiring "Python, PyTorch, Docker"
    And a verified "seeker" user "guide@nepal.org" with password "Password123!"
    When I log in with email "guide@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 1 year experience and "Bachelors"
    And I add skill "Python" at level "Intermediate"
    And I visit "/seeker/guidance"
    Then the response should contain "PyTorch"
    And the response should contain "Docker"
