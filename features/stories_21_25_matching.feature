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