-- Dungeon Codex — MariaDB schema
-- Runs automatically on first container start via docker-entrypoint-initdb.d

CREATE DATABASE IF NOT EXISTS dungeoncodex
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE dungeoncodex;

-- ── Users ─────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    user_id          VARCHAR(16)  PRIMARY KEY,
    access_code_hash VARCHAR(255) NOT NULL,
    display_name     VARCHAR(64)  NOT NULL,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at     DATETIME,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE
);

-- ── Sessions ──────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS sessions (
    token        VARCHAR(64)  PRIMARY KEY,
    user_id      VARCHAR(16)  NOT NULL,
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at   DATETIME     NOT NULL,
    INDEX idx_sessions_user (user_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- ── Leaderboard ───────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS leaderboard (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id         VARCHAR(16)  NOT NULL,
    player_name     VARCHAR(64)  NOT NULL,
    locale          VARCHAR(10)  NOT NULL,
    race            VARCHAR(32)  NOT NULL,
    class           VARCHAR(32)  NOT NULL,
    score           INT          NOT NULL,
    floor_reached   TINYINT      NOT NULL,
    enemies_killed  INT          NOT NULL,
    boss_kills      TINYINT      NOT NULL,
    gold_collected  INT          NOT NULL,
    turns_survived  INT          NOT NULL,
    death_cause     VARCHAR(128),
    run_duration_s  INT          NOT NULL,
    submitted_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_leaderboard_score  (score DESC),
    INDEX idx_leaderboard_user   (user_id),
    INDEX idx_leaderboard_class  (class),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
