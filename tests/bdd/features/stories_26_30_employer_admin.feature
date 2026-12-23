@story_27
  Scenario: Story 27 - Employer ranks applicants sorted by match score with reasons
    Given an open job "Python Backend" by "Rank Labs" in "Kathmandu" requiring "Python, Flask"
    And a verified "seeker" user "strong@nepal.org" with password "Password123!"
    And a verified "seeker" user "weak@nepal.org" with password "Password123!"
    When I log in with email "weak@nepal.org" and password "Password123!"
    And I save my seeker profile in "Pokhara" with 0 year experience and "High School"
    And I apply to the first job with cover note "Weak fit"
    When I log in with email "strong@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 2 year experience and "Bachelors"
    And I add skill "Python" at level "Advanced"
    And I add skill "Flask" at level "Advanced"
    And I apply to the first job with cover note "Strong fit"
    When I log in with email "ranklabs@co.np" and password "Password123!"
    And I request ranked applicants API for the first job
    Then the top ranked applicant should be "strong@nepal.org" with reasons
