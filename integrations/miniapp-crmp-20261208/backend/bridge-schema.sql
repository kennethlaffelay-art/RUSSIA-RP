-- Apply ONLY inside a NEW dedicated bridge database, never the game schema.
-- Migration/admin role only. Game role: INSERT requests; SELECT responses.
-- Backend queue role: SELECT/DELETE requests; SELECT/INSERT/DELETE responses.
-- No role below needs gameplay table writes, DDL, GRANT OPTION or global rights.
CREATE TABLE miniapp_game_requests (
  queue_seq BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  request_id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
  server_id VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  boot_id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  session_epoch INT UNSIGNED NOT NULL,
  account_id INT UNSIGNED NOT NULL,
  action VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  argument VARCHAR(130) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  issued_at BIGINT UNSIGNED NOT NULL,
  mac CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX server_queue(server_id, queue_seq)
) ENGINE=InnoDB;

CREATE TABLE miniapp_game_responses (
  request_id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL PRIMARY KEY,
  server_id VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  boot_id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  session_epoch INT UNSIGNED NOT NULL,
  account_id INT UNSIGNED NOT NULL,
  action VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  status VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  claim_id VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  telegram_id VARCHAR(20) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  confirmation_nonce VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  expires_at BIGINT UNSIGNED NOT NULL,
  issued_at BIGINT UNSIGNED NOT NULL,
  mac CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  INDEX response_expiration(expires_at)
) ENGINE=InnoDB;
