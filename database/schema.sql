-- Banking Assistant Database Schema

-- Create database
CREATE DATABASE IF NOT EXISTS banking_assistant;

-- Use the database
\c banking_assistant;

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    credit_score INTEGER CHECK (credit_score >= 300 AND credit_score <= 850),
    income DECIMAL(12, 2) NOT NULL,
    employment_status VARCHAR(50) NOT NULL,
    employment_length_months INTEGER DEFAULT 0,
    spending_pattern VARCHAR(20) DEFAULT 'moderate',
    account_created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    amount DECIMAL(10, 2) NOT NULL,
    category VARCHAR(50) NOT NULL,
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT
);

-- Create credit_cards table
CREATE TABLE IF NOT EXISTS credit_cards (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    card_type VARCHAR(20) NOT NULL,
    credit_limit DECIMAL(10, 2) NOT NULL,
    current_balance DECIMAL(10, 2) DEFAULT 0.00,
    issue_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active'
);

-- Insert sample users
INSERT INTO users (name, email, credit_score, income, employment_status, employment_length_months, spending_pattern) VALUES
('John Doe', 'john.doe@email.com', 780, 120000.00, 'full-time', 36, 'high'),
('Jane Smith', 'jane.smith@email.com', 720, 85000.00, 'full-time', 24, 'moderate'),
('Mike Johnson', 'mike.johnson@email.com', 680, 45000.00, 'part-time', 18, 'low'),
('Sarah Wilson', 'sarah.wilson@email.com', 820, 150000.00, 'self-employed', 48, 'high'),
('David Brown', 'david.brown@email.com', 650, 35000.00, 'full-time', 12, 'low'),
('Emily Davis', 'emily.davis@email.com', 750, 95000.00, 'full-time', 30, 'moderate'),
('Chris Lee', 'chris.lee@email.com', 800, 110000.00, 'full-time', 42, 'high'),
('Lisa Taylor', 'lisa.taylor@email.com', 690, 55000.00, 'contract', 20, 'moderate'),
('Robert Garcia', 'robert.garcia@email.com', 760, 80000.00, 'full-time', 28, 'moderate'),
('Amanda Martinez', 'amanda.martinez@email.com', 810, 130000.00, 'full-time', 36, 'high');

-- Insert sample transactions
INSERT INTO transactions (user_id, amount, category, description) VALUES
(1, 1250.00, 'travel', 'Flight booking'),
(1, 85.50, 'dining', 'Restaurant dinner'),
(1, 320.00, 'groceries', 'Weekly shopping'),
(2, 45.20, 'gas', 'Gas station'),
(2, 125.00, 'entertainment', 'Movie tickets and snacks'),
(3, 35.80, 'groceries', 'Local market'),
(3, 25.00, 'coffee', 'Coffee shop'),
(4, 2500.00, 'business', 'Equipment purchase'),
(4, 180.00, 'dining', 'Client dinner'),
(5, 55.00, 'utilities', 'Phone bill'),
(6, 450.00, 'shopping', 'Clothing'),
(7, 890.00, 'travel', 'Hotel booking'),
(8, 75.25, 'groceries', 'Supermarket'),
(9, 120.00, 'gas', 'Fuel'),
(10, 1100.00, 'travel', 'Vacation expenses');

-- Insert sample credit cards
INSERT INTO credit_cards (user_id, card_type, credit_limit, current_balance) VALUES
(1, 'Platinum', 25000.00, 3200.50),
(2, 'Gold', 12000.00, 1850.75),
(4, 'Elite', 50000.00, 5420.30),
(6, 'Platinum', 20000.00, 2100.00),
(7, 'Elite', 45000.00, 4800.25),
(9, 'Gold', 15000.00, 1950.80),
(10, 'Platinum', 30000.00, 3750.60);

-- Create indexes for better performance
CREATE INDEX idx_users_credit_score ON users(credit_score);
CREATE INDEX idx_users_income ON users(income);
CREATE INDEX idx_users_employment ON users(employment_status);
CREATE INDEX idx_transactions_user_id ON transactions(user_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date);
CREATE INDEX idx_credit_cards_user_id ON credit_cards(user_id);

-- Create view for user eligibility analysis
CREATE VIEW user_eligibility AS
SELECT 
    u.id,
    u.name,
    u.email,
    u.credit_score,
    u.income,
    u.employment_status,
    u.employment_length_months,
    u.spending_pattern,
    COALESCE(SUM(t.amount), 0) as total_spending,
    COUNT(t.id) as transaction_count,
    CASE 
        WHEN u.credit_score >= 780 AND u.income >= 100000 THEN 'Elite'
        WHEN u.credit_score >= 750 AND u.income >= 75000 THEN 'Platinum'
        WHEN u.credit_score >= 700 AND u.income >= 50000 THEN 'Gold'
        WHEN u.credit_score >= 650 AND u.income >= 25000 THEN 'Classic'
        ELSE 'Not Eligible'
    END as recommended_card
FROM users u
LEFT JOIN transactions t ON u.id = t.user_id
GROUP BY u.id, u.name, u.email, u.credit_score, u.income, u.employment_status, u.employment_length_months, u.spending_pattern; 