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

CREATE TABLE IF NOT EXISTS risks (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    threat_id INTEGER NOT NULL REFERENCES threats(id),
    vulnerability_id INTEGER REFERENCES vulnerabilities(id),
    probability INTEGER NOT NULL CHECK (probability BETWEEN 1 AND 5),
    impact INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 5),
    treatment VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL,
    owner_id INTEGER REFERENCES users(id),
    review_date DATE
);

CREATE TABLE IF NOT EXISTS controls (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL,
    name VARCHAR(250) NOT NULL,
    control_type VARCHAR(50) NOT NULL,
    cost NUMERIC(12, 2) NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL
);

CREATE TABLE IF NOT EXISTS risk_controls (
    id SERIAL PRIMARY KEY,
    risk_id INTEGER NOT NULL REFERENCES risks(id) ON DELETE CASCADE,
    control_id INTEGER NOT NULL REFERENCES controls(id),
    residual_probability INTEGER NOT NULL
        CHECK (residual_probability BETWEEN 1 AND 5),
    residual_impact INTEGER NOT NULL CHECK (residual_impact BETWEEN 1 AND 5)
);

CREATE TABLE IF NOT EXISTS incidents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(250) NOT NULL,
    description TEXT,
    asset_id INTEGER REFERENCES assets(id),
    reported_by INTEGER REFERENCES users(id),
    detected_at DATE NOT NULL,
    severity VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL,
    resolved_at DATE,
    resolution TEXT
);

CREATE TABLE IF NOT EXISTS attachments (
    id SERIAL PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
    file_name VARCHAR(250) NOT NULL,
    file_data BYTEA NOT NULL,
    uploaded_by INTEGER REFERENCES users(id),
    uploaded_at DATE
);

CREATE TABLE IF NOT EXISTS audits (
    id SERIAL PRIMARY KEY,
    title VARCHAR(250) NOT NULL,
    planned_date DATE NOT NULL,
    auditor_id INTEGER REFERENCES users(id),
    scope TEXT,
    status VARCHAR(30) NOT NULL,
    result TEXT
);

CREATE TABLE IF NOT EXISTS audit_findings (
    id SERIAL PRIMARY KEY,
    audit_id INTEGER NOT NULL REFERENCES audits(id) ON DELETE CASCADE,
    finding TEXT NOT NULL,
    control_id INTEGER REFERENCES controls(id),
    deadline DATE,
    status VARCHAR(30) NOT NULL
);

CREATE TABLE IF NOT EXISTS action_log (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    action VARCHAR(100) NOT NULL,
    details TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key VARCHAR(50) PRIMARY KEY,
    value VARCHAR(250) NOT NULL,
    description VARCHAR(250)
);
