Feature: CV upload
  Scenario: Job seeker uploads a PDF
    Given I am a logged in job seeker
    When I upload "cv.pdf"
    Then my profile shows "cv.pdf"
