-- Job reporting migration for JobMart Nepal.
-- Run manually; this script does not execute automatically.

CREATE TABLE IF NOT EXISTS job_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    employer_id INT NOT NULL,
    reporter_id INT NOT NULL,
    reason VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    evidence_url VARCHAR(500) NOT NULL DEFAULT '',
    status ENUM('pending','investigating','resolved','dismissed') NOT NULL DEFAULT 'pending',
    admin_notes TEXT NULL,
    reviewed_by INT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_job_reports_job_reporter_status (job_id, reporter_id, status),
    INDEX idx_job_reports_status_created (status, created_at),
    INDEX idx_job_reports_reason_status (reason, status),
    INDEX idx_job_reports_employer (employer_id),
    CONSTRAINT fk_job_reports_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    CONSTRAINT fk_job_reports_employer FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_job_reports_reporter FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_job_reports_reviewer FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Existing installations that already have the older job_reports table can
-- add the new columns with these non-destructive statements.
-- NOTE: `ADD COLUMN IF NOT EXISTS` works on MariaDB/TiDB but NOT MySQL 8.0.
-- Prefer running `python migrate_db.py` which checks information_schema first
-- and is safe on MySQL 8, MariaDB, and TiDB Cloud.
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS employer_id INT NULL;
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS reporter_id INT NULL;
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS description TEXT NULL;
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS evidence_url VARCHAR(500) NOT NULL DEFAULT '';
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS admin_notes TEXT NULL;
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS reviewed_by INT NULL;
ALTER TABLE job_reports ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- For legacy tables with a required user_id column, copy the reporter to the
-- new column and allow new reports to omit the legacy column. Run only if
-- user_id exists.
UPDATE job_reports
SET reporter_id = user_id
WHERE reporter_id IS NULL AND user_id IS NOT NULL;
ALTER TABLE job_reports MODIFY COLUMN user_id INT NULL;
