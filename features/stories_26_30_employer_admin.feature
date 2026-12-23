Feature: Admin evaluation and moderation workflows

  Scenario: Story 28 - Admin imports team CSV pairs and computes Precision@K, NDCG@K, and ablation
    Given an open job "Data Analyst" by "Cloud Nepal" in "Kathmandu" requiring "Python, SQL"
    And a verified "seeker" user "analyst@nepal.org" with password "Password123!"
    When I log in with email "admin@jobmart.np" and password "AdminPass123!"
    And I import team evaluation pairs CSV for the first job and "analyst@nepal.org"
    Then the response should contain "Imported 1"
    When I visit "/api/admin/evaluation/report"
    Then the response should contain "precision@3"
    And the response should contain "ndcg@3"

 