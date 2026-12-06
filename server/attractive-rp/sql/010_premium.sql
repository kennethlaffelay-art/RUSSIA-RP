-- RUSSIA RP / separate Attractive RP premium profile, schema version 1.
-- OFFLINE ONLY. Apply to the isolated project database after making a backup.
-- No ALTER/UPDATE of legacy accounts, wallets, ownership or inventory.
-- No FK: the legacy accounts table may use MyISAM. Both new tables MUST use
-- InnoDB. The runtime validates tables/keys and fails closed if they are absent.
-- CP1251 source file; SQL identifiers and literals below are ASCII.

CREATE TABLE IF NOT EXISTS rrp_premium (
    account_id INT UNSIGNED NOT NULL,
    coins INT UNSIGNED NOT NULL DEFAULT 0,
    revision INT UNSIGNED NOT NULL DEFAULT 0,
    vip TINYINT UNSIGNED NOT NULL DEFAULT 0,
    titles INT UNSIGNED NOT NULL DEFAULT 0,
    active_title TINYINT UNSIGNED NOT NULL DEFAULT 0,
    colors INT UNSIGNED NOT NULL DEFAULT 0,
    active_color TINYINT UNSIGNED NOT NULL DEFAULT 0,
    wardrobe INT UNSIGNED NOT NULL DEFAULT 0,
    active_skin INT UNSIGNED NOT NULL DEFAULT 0,
    garage INT UNSIGNED NOT NULL DEFAULT 0,
    claims INT UNSIGNED NOT NULL DEFAULT 0,
    season INT UNSIGNED NOT NULL DEFAULT 0,
    season_xp INT UNSIGNED NOT NULL DEFAULT 0,
    season_free INT UNSIGNED NOT NULL DEFAULT 0,
    season_paid INT UNSIGNED NOT NULL DEFAULT 0,
    season_pass TINYINT UNSIGNED NOT NULL DEFAULT 0,
    daily_day INT UNSIGNED NOT NULL DEFAULT 0,
    daily_minutes INT UNSIGNED NOT NULL DEFAULT 0,
    daily_claim INT UNSIGNED NOT NULL DEFAULT 0,
    total_minutes INT UNSIGNED NOT NULL DEFAULT 0,
    daily_drive INT UNSIGNED NOT NULL DEFAULT 0,
    daily_walk INT UNSIGNED NOT NULL DEFAULT 0,
    quests INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (account_id),
    CHECK (account_id > 0),
    CHECK (coins <= 1000000000),
    CHECK (revision <= 1000000000),
    CHECK (vip <= 3),
    CHECK (active_title <= 30 AND active_color <= 30 AND active_skin <= 20000),
    CHECK (titles <= 1073741823 AND colors <= 1073741823 AND wardrobe <= 1073741823 AND garage <= 1073741823),
    CHECK (claims <= 1073741823 AND season_free <= 1073741823 AND season_paid <= 1073741823 AND daily_claim <= 1073741823 AND quests <= 1073741823),
    CHECK (season <= 1000000000 AND season_xp <= 1000000000 AND season_pass <= 1),
    CHECK (daily_day <= 1000000000 AND daily_minutes <= 1000000000 AND total_minutes <= 1000000000),
    CHECK (daily_drive <= 1000000000 AND daily_walk <= 1000000000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS rrp_premium_ledger (
    op_key VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    account_id INT UNSIGNED NOT NULL,
    actor_id INT UNSIGNED NOT NULL,
    kind TINYINT UNSIGNED NOT NULL,
    amount INT NOT NULL,
    wallet_before INT UNSIGNED NOT NULL,
    wallet_after INT UNSIGNED NOT NULL,
    revision_before INT UNSIGNED NOT NULL,
    revision_after INT UNSIGNED NOT NULL,
    profile_state VARCHAR(350) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    reason VARCHAR(95) NOT NULL,
    created_at INT UNSIGNED NOT NULL,
    PRIMARY KEY (op_key),
    KEY account_revision (account_id, revision_after),
    CHECK (account_id > 0 AND actor_id > 0),
    CHECK (kind IN (1, 2)),
    CHECK (amount BETWEEN -1000000000 AND 1000000000),
    CHECK (wallet_before <= 1000000000 AND wallet_after <= 1000000000),
    CHECK (revision_before < 1000000000 AND revision_after = revision_before + 1),
    CHECK (kind <> 2 OR amount > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- kind 1 = full profile mutation; key profile:<account>:<new revision>.
-- kind 2 = manual RCON credit; key credit:<positive numeric receipt>.
-- Keep receipt numbers globally unique. Repeating the same account/amount is
-- idempotent; reusing the receipt for a different account/amount is rejected.
-- coins are NEW R-Coins, not pCash/pDonatemoney2/pDonateadm/pRealdonate.
-- Masks use bits 0..29. daily_minutes/total_minutes are active whole minutes;
-- daily_drive/daily_walk are active whole metres. daily_claim is a bit mask.
-- season is Unix epoch / 2592000; daily_day is (Unix epoch + 10800) / 86400.
-- No payment processor or automatic top-up import is included.
