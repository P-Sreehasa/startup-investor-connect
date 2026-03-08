-- backend/database/schema.sql

DROP TABLE IF EXISTS interactions;
DROP TABLE IF EXISTS startups;
DROP TABLE IF EXISTS investors;
DROP TABLE IF EXISTS users;

-- Users Table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('startup', 'investor', 'admin') NOT NULL,
    reset_requested BOOLEAN DEFAULT 0,
    is_temporary_password BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Startups Table
CREATE TABLE startups (
    id INT PRIMARY KEY,
    Name VARCHAR(255) NOT NULL,
    Email VARCHAR(255) NOT NULL,
    Sector VARCHAR(100),
    Funding_stage VARCHAR(50),
    Location VARCHAR(100),
    Funding_needed BIGINT,
    Team_size VARCHAR(50),
    Revenue BIGINT DEFAULT 0,
    Customer_segment VARCHAR(100),
    Pitch_text TEXT,
    FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
);

-- Investors Table
CREATE TABLE investors (
    id INT PRIMARY KEY,
    Name VARCHAR(255) NOT NULL,
    Email VARCHAR(255) NOT NULL,
    Location VARCHAR(100),
    Preferred_sectors TEXT,
    Stage_preference VARCHAR(50),
    Min_investment BIGINT,
    Max_investment BIGINT,
    Risk_tolerance VARCHAR(50),
    Preferred_team_size VARCHAR(50),
    Past_investments TEXT,
    FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
);

-- Interactions Table (for future proofing / tracking views/likes)
CREATE TABLE interactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    from_user_id INT NOT NULL,
    from_role ENUM('startup', 'investor') NOT NULL,
    to_user_id INT NOT NULL,
    to_role ENUM('startup', 'investor') NOT NULL,
    action ENUM('interested', 'skipped', 'saved') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (from_user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (to_user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uniq_interaction (from_user_id, from_role, to_user_id, to_role, action)
);


-- Support Tickets Table
CREATE TABLE support_tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    admin_response TEXT,
    status ENUM('open', 'resolved') DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
