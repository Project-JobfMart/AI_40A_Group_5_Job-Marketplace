-- User Story #14: Job application. Safe to run many times (CREATE IF NOT EXISTS).
-- Needs the existing tables `jobs` (id) and `users` (id), both InnoDB.
CREATE TABLE IF NOT EXISTS applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  job_id INT NOT NULL,
  candidate_id INT NOT NULL,
  cover_note VARCHAR(1000) NULL,
  status ENUM('submitted','in_review','shortlisted','interview','rejected','hired') NOT NULL DEFAULT 'submitted',
  applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_application (job_id, candidate_id),          -- the duplicate-application guard
  INDEX idx_candidate_status (candidate_id, status),
  CONSTRAINT fk_app_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
  CONSTRAINT fk_app_candidate FOREIGN KEY (candidate_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
