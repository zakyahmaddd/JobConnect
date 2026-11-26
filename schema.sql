CREATE DATABASE IF NOT EXISTS jobconnect CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE jobconnect;

CREATE TABLE users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(120) NOT NULL,
 email VARCHAR(160) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('candidate','company','admin') NOT NULL DEFAULT 'candidate',
 company_name VARCHAR(160),
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE jobs (
 id INT AUTO_INCREMENT PRIMARY KEY,
 company_id INT NOT NULL,
 title VARCHAR(180) NOT NULL,
 category VARCHAR(100) NOT NULL,
 location VARCHAR(140) NOT NULL,
 job_type ENUM('Full-time','Part-time','Internship','Freelance','Contract') DEFAULT 'Full-time',
 salary VARCHAR(100),
 description TEXT NOT NULL,
 requirements TEXT,
 deadline DATE NOT NULL,
 status ENUM('active','closed') DEFAULT 'active',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(company_id) REFERENCES users(id) ON DELETE CASCADE,
 INDEX idx_jobs_search(status,category,location)
);

CREATE TABLE applications (
 id INT AUTO_INCREMENT PRIMARY KEY,
 job_id INT NOT NULL,
 candidate_id INT NOT NULL,
 cv_filename VARCHAR(255),
 cover_letter TEXT,
 status ENUM('review','shortlisted','rejected','accepted') DEFAULT 'review',
 applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY unique_application(job_id,candidate_id),
 FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE,
 FOREIGN KEY(candidate_id) REFERENCES users(id) ON DELETE CASCADE
);
