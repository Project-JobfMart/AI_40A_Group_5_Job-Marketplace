Feature: CV Upload, Applications, Discovery Search, Filters, Sort, and Saved Jobs (Stories 13 to 20)

  @story_13
  Scenario: Story 13 - Seeker uploads validated private PDF CV and rejects invalid types or unauthorized access
    Given a verified "seeker" user "cvowner@nepal.org" with password "Password123!"
    And a verified "seeker" user "other@nepal.org" with password "Password123!"
    When I log in with email "cvowner@nepal.org" and password "Password123!"
    And I save my seeker profile in "Kathmandu" with 1 year experience and "Bachelors"
    And I upload an invalid CV file "virus.exe"
    Then the response should contain "Invalid CV file type"
    When I upload a valid PDF CV "resume.pdf"
    Then the response should contain "Uploaded private CV"
    When I log in with email "other@nepal.org" and password "Password123!"
    And I try to download the CV of "cvowner@nepal.org"
    Then the response status should be 403

  @story_14
  Scenario: Story 14 - Seeker submits only one application per job
    Given an open job "Backend Intern" by "NepalTech" in "Kathmandu" requiring "Python"
    And a verified "seeker" user "dev@nepal.org" with password "Password123!"
    When I log in with email "dev@nepal.org" and password "Password123!"
    And I apply to the first job with cover note "Excited to contribute"
    Then the response should contain "Application submitted"
    When I apply to the first job with cover note "Duplicate attempt"
    Then the response should contain "already applied"

  @story_15
  Scenario: Story 15 - Employer sees applicants only for own jobs
    Given an open job "API Intern" by "Alpha Tech" in "Kathmandu" requiring "Python"
    And a verified "employer" user "otheremp@nepal.org" with password "Password123!"
    And a verified "seeker" user "applicant@nepal.org" with password "Password123!"
    When I log in with email "applicant@nepal.org" and password "Password123!"
    And I apply to the first job with cover note "Ready to build APIs"
    When I log in with email "alphatech@co.np" and password "Password123!"
    And I view applicants for the first job
    Then the response status should be 200
    And the response should contain "applicant@nepal.org"
    When I log in with email "otheremp@nepal.org" and password "Password123!"
    And I view applicants for the first job
    Then the response status should be 403

  @story_16
  Scenario: Story 16 - Employer updates application status and seeker sees timeline
    Given an open job "Fullstack Intern" by "Beta Works" in "Kathmandu" requiring "Python"
    And a verified "seeker" user "timeline@nepal.org" with password "Password123!"
    When I log in with email "timeline@nepal.org" and password "Password123!"
    And I apply to the first job with cover note "Hello Beta Works"
    When I log in with email "betaworks@co.np" and password "Password123!"
    And I update the first application status to "Shortlisted"
    Then the response should contain "Shortlisted"
    When I log in with email "timeline@nepal.org" and password "Password123!"
    And I visit "/seeker/applications"
    Then the response should contain "Shortlisted"

  @story_17
  Scenario: Story 17 - Keyword search finds jobs by title, required skill, or company name
    Given an open job "Data Engineer" by "Pokhara Analytics" in "Pokhara" requiring "PyTorch, SQL"
    When I visit "/jobs?q=PyTorch"
    Then the response should contain "Data Engineer"
    When I visit "/jobs?q=Pokhara Analytics"
    Then the response should contain "Data Engineer"

  @story_18
  Scenario: Story 18 - Location, job type, and experience filters combine cleanly
    Given an open job "ML Intern" by "Ktm AI" in "Kathmandu" requiring "Python"
    And an open job "Senior Architect" by "Pokhara Co" in "Pokhara" requiring "Java"
    When I visit "/jobs?location=Kathmandu&type=Full-time&max_exp=1"
    Then the response should contain "ML Intern"

  @story_19
  Scenario: Story 19 - Sort and pagination preserve active query filters
    Given an open job "Frontend Dev" by "Lalitpur Digital" in "Lalitpur" requiring "JavaScript"
    When I visit "/jobs?location=Lalitpur&sort=newest&page=1"
    Then the response status should be 200
    And the response should contain "location=Lalitpur"

  @story_20
  Scenario: Story 20 - Seeker saves, lists, and unsaves a job
    Given an open job "QA Analyst" by "Nepal QA" in "Kathmandu" requiring "Pytest"
    And a verified "seeker" user "saver@nepal.org" with password "Password123!"
    When I log in with email "saver@nepal.org" and password "Password123!"
    And I toggle save on the first job
    And I visit "/seeker/saved"
    Then the response should contain "QA Analyst"
    When I toggle save on the first job
    And I visit "/api/seeker/saved"
    Then the JSON saved jobs count should be 0
