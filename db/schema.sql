-- Структура базы данных АИС «СМИБ-Витте» (PostgreSQL 17)
-- Для SQLite скрипт адаптируется автоматически модулем app/db.py

CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    head VARCHAR(150),
    phone VARCHAR(30),
    location VARCHAR(200)
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    position VARCHAR(150),
    email VARCHAR(100),
    department_id INTEGER REFERENCES departments(id),
    role_id INTEGER NOT NULL REFERENCES roles(id),
    is_active INTEGER NOT NULL DEFAULT 1,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    created_at DATE
);

CREATE TABLE IF NOT EXISTS asset_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS assets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category_id INTEGER NOT NULL REFERENCES asset_categories(id),
    department_id INTEGER REFERENCES departments(id),
    owner_id INTEGER REFERENCES users(id),
    confidentiality INTEGER NOT NULL CHECK (confidentiality BETWEEN 1 AND 3),
    integrity INTEGER NOT NULL CHECK (integrity BETWEEN 1 AND 3),
    availability INTEGER NOT NULL CHECK (availability BETWEEN 1 AND 3),
    location VARCHAR(200),
    description TEXT
);

CREATE TABLE IF NOT EXISTS threats (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(250) NOT NULL,
    source VARCHAR(100),
    description TEXT
);

CREATE TABLE IF NOT EXISTS vulnerabilities (
    id SERIAL PRIMARY KEY,
    name VARCHAR(250) NOT NULL,
    category_id INTEGER REFERENCES asset_categories(id),
    severity INTEGER NOT NULL CHECK (severity BETWEEN 1 AND 3),
    description TEXT
);

