CREATE TABLE IF NOT EXISTS admin_alerts (
    id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(150) NOT NULL,
    message     VARCHAR(500) NOT NULL,
    category    VARCHAR(30)  NOT NULL,
    priority    ENUM('high','medium','low') NOT NULL DEFAULT 'low',
    link        VARCHAR(255) NULL,
    is_read     TINYINT(1)   NOT NULL DEFAULT 0,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Stops one-off events being recorded twice. NULL for repeatable events.
    dedupe_key  VARCHAR(191) NULL,
    UNIQUE KEY uq_admin_alerts_dedupe (dedupe_key),
    KEY idx_admin_alerts_created (created_at),
    KEY idx_admin_alerts_read (is_read, created_at),
    KEY idx_admin_alerts_priority (priority, created_at),
    KEY idx_admin_alerts_category (category, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;