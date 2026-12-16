Feature: Profiles, Skills, Company Profiles, and Job Postings (Stories 7 to 12)

  @story_07
  Scenario: Story 7 - Seeker creates and edits candidate profile
    Given a verified "seeker" user "seeker@nepal.org" with password "Password123!"
    When I log in with email "seeker@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 1 year experience and "Bachelors"
    Then the response should contain "Candidate profile saved"
    When I save my seeker profile in "Lalitpur" with 2 year experience and "Masters"
    And I visit "/api/seeker/profile"
    Then the response should contain "Lalitpur"

  @story_08
  Scenario: Story 8 - Seeker adds and removes skills without duplicates
    Given a verified "seeker" user "skills@nepal.org" with password "Password123!"
    When I log in with email "skills@nepal.org" and password "Password123!"
    And I add skill "Python" at level "Advanced"
    Then the response should contain "Added skill"
    When I add skill "python" at level "Beginner"
    Then the response should contain "already in your skill list"
    When I remove skill "Python"
    Then the response should contain "Removed skill"

  @story_09
  Scenario: Story 9 - Employer creates and edits company profile
    Given a verified "employer" user "hr@company.np" with password "Password123!"
    When I log in with email "hr@company.np" and password "Password123!"
    And I save company "Himalaya AI" in "Kathmandu"
    Then the response should contain "Company profile saved"
    When I save company "Himalaya AI Labs" in "Pokhara"
    And I visit "/api/employer/company"
    Then the response should contain "Himalaya AI Labs"

  @story_10
  Scenario: Story 10 - Employer publishes validated job with required skills
    Given a verified "employer" user "poster@company.np" with password "Password123!"
    When I log in with email "poster@company.np" and password "Password123!"
    And I save company "Everest Software" in "Kathmandu"
    And I publish job "Junior Flask Developer" in "Kathmandu" requiring "Python, Flask"
    Then the response should contain "published"
    And browsing "/jobs" should contain "Junior Flask Developer"

  @story_11
  Scenario: Story 11 - Employer edits, closes, and deletes own job postings
    Given a verified "employer" user "owner@company.np" with password "Password123!"
    When I log in with email "owner@company.np" and password "Password123!"
    And I save company "Patan Labs" in "Lalitpur"
    And I publish job "Backend Engineer" in "Lalitpur" requiring "Python, MySQL"
    And I edit the first job title to "Senior Backend Engineer"
    Then the response should contain "Job posting updated"
    When I close the first job
    Then the response should contain "closed"
    When I delete the first job
    Then the response should contain "deleted"

  @story_12
  Scenario: Story 12 - Seeker browses open jobs and opens detail page
    Given an open job "Cloud Intern" by "Nepal Cloud" in "Kathmandu" requiring "Python, Docker"
    When I visit "/jobs"
    Then the response should contain "Cloud Intern"
    When I open the first job detail page
    Then the response should contain "Nepal Cloud"
    And the response should contain "Docker"
