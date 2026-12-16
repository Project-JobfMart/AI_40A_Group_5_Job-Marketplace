Feature: Employer Dashboard, Applicant Ranking, Evaluation, User Management, and Moderation (Stories 26 to 30)

  @story_26
  Scenario: Story 26 - Employer dashboard displays accurate counts of jobs and applicants
    Given an open job "Data Engineer" by "Metrics Nepal" in "Kathmandu" requiring "Python, SQL"
    And a verified "seeker" user "cand@nepal.org" with password "Password123!"
    When I log in with email "cand@nepal.org" and password "Password123!"
    And I apply to the first job with cover note "Applying"
    When I log in with email "metricsnepal@co.np" and password "Password123!"
    And I visit "/api/employer/dashboard"
    Then the JSON employer summary should show open_jobs 1 and total_applicants 1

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

  @story_28
  Scenario: Story 28 - Admin imports team CSV pairs and computes Precision@K, NDCG@K, and ablation
    Given an open job "Data Analyst" by "Cloud Nepal" in "Kathmandu" requiring "Python, SQL"
    And a verified "seeker" user "analyst@nepal.org" with password "Password123!"
    When I log in with email "admin@jobmart.np" and password "AdminPass123!"
    And I import team evaluation pairs CSV for the first job and "analyst@nepal.org"
    Then the response should contain "Imported 1"
    When I visit "/api/admin/evaluation/report"
    Then the response should contain "precision@3"
    And the response should contain "ndcg@3"

  @story_29
  Scenario: Story 29 - Admin searches users and activates or deactivates accounts
    Given a verified "seeker" user "targetuser@nepal.org" with password "Password123!"
    When I log in with email "admin@jobmart.np" and password "AdminPass123!"
    And I visit "/api/admin/users?q=targetuser"
    Then the response should contain "targetuser@nepal.org"
    When I toggle user "targetuser@nepal.org" active state to false
    Then the response should contain "deactivated"
    When I log in with email "targetuser@nepal.org" and password "Password123!"
    Then the response should contain "deactivated"

  @story_30
  Scenario: Story 30 - Admin moderates jobs and records audit logs
    Given an open job "Spam Role" by "Spam Corp" in "Kathmandu" requiring "Python"
    When I log in with email "admin@jobmart.np" and password "AdminPass123!"
    And I moderate the first job to "removed" with reason "Policy violation"
    Then the response should contain "moderate_job_removed"
    And browsing "/jobs" should not contain "Spam Role"
