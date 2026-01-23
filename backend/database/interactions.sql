CREATE TABLE interactions (
    id INT AUTO_INCREMENT PRIMARY KEY,

    from_user_id INT NOT NULL,
    from_role ENUM('startup', 'investor') NOT NULL,

    to_user_id INT NOT NULL,
    to_role ENUM('startup', 'investor') NOT NULL,

    action ENUM('interested', 'skipped', 'saved') NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uniq_interaction (
        from_user_id, from_role,
        to_user_id, to_role,
        action
    )
);
