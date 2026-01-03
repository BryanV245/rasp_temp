-- Create application user
CREATE USER IF NOT EXISTS 'bme_user'@'localhost' IDENTIFIED BY 'bme_pass_123';

-- Grant minimum required privileges
GRANT INSERT, SELECT ON bme_db.* TO 'bme_user'@'localhost';

FLUSH PRIVILEGES;