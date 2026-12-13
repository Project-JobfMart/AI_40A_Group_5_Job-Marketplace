Feature: CV upload

  Scenario: Candidate uploads a valid CV
    Given a logged in candidate
    When they upload "resume.pdf"
    Then the response status is 201

  Scenario: Candidate uploads an unsupported file
    Given a logged in candidate
    When they upload "photo.png"
    Then the response status is 400
