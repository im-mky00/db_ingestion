-- Production-Grade CSV Ingestion Database Schema
-- Security: RBAC, audit logging, constraints, encryption-ready
-- Minimal lines (~80 lines) with industry-level practices

BEGIN TRANSACTION;

-- ============================================================================
-- 1. EXTENSIONS
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS uuid-ossp;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================================
-- 2. AUDIT LOGGING TABLE
-- ============================================================================
DROP TABLE IF EXISTS audit_log CASCADE;
CREATE TABLE audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id INTEGER,
    operation VARCHAR(10) NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_values JSONB,
    new_values JSONB,
    changed_by VARCHAR(100) DEFAULT CURRENT_USER,
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_audit_record ON audit_log(table_name, record_id, changed_at DESC);

-- ============================================================================
-- 3. MAIN DATA TABLE
-- ============================================================================
DROP TABLE IF EXISTS data CASCADE;
CREATE TABLE data (
    id SERIAL PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    
    -- Add your CSV columns here (customize per requirements):
    -- name VARCHAR(255) NOT NULL CONSTRAINT ck_name_not_empty CHECK (name != ''),
    -- email VARCHAR(255) NOT NULL UNIQUE,
    -- age INTEGER CONSTRAINT ck_age_range CHECK (age >= 0 AND age <= 150),
    
    -- Audit & tracking columns
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    -- Data quality
    is_valid BOOLEAN NOT NULL DEFAULT TRUE,
    validation_errors JSONB,
    
    -- Metadata
    source_file VARCHAR(500) NOT NULL,
    batch_id UUID DEFAULT uuid_generate_v4(),
    
    -- Constraints for data integrity
    CONSTRAINT ck_updated_after_created CHECK (updated_at >= created_at),
    CONSTRAINT ck_deleted_consistency CHECK (
        (is_deleted = FALSE AND deleted_at IS NULL) OR
        (is_deleted = TRUE AND deleted_at IS NOT NULL)
    ),
    CONSTRAINT ck_validation_consistency CHECK (
        (is_valid = TRUE AND validation_errors IS NULL) OR
        (is_valid = FALSE AND validation_errors IS NOT NULL)
    )
);

-- ============================================================================
-- 4. PERFORMANCE INDEXES
-- ============================================================================
CREATE INDEX idx_data_created_at ON data(created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_data_is_deleted ON data(is_deleted, created_at DESC);
CREATE INDEX idx_data_valid ON data(is_valid, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_data_batch ON data(batch_id) WHERE is_deleted = FALSE;

-- ============================================================================
-- 5. AUTOMATIC TIMESTAMP UPDATES
-- ============================================================================
CREATE OR REPLACE FUNCTION update_data_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_data_updated_at ON data;
CREATE TRIGGER trg_data_updated_at
    BEFORE UPDATE ON data FOR EACH ROW
    EXECUTE FUNCTION update_data_updated_at();

-- ============================================================================
-- 6. AUDIT LOGGING TRIGGERS
-- ============================================================================
CREATE OR REPLACE FUNCTION audit_data_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log(table_name, record_id, operation, new_values, changed_by)
        VALUES('data', NEW.id, 'INSERT', row_to_json(NEW), CURRENT_USER);
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name, record_id, operation, old_values, new_values, changed_by)
        VALUES('data', NEW.id, 'UPDATE', row_to_json(OLD), row_to_json(NEW), CURRENT_USER);
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log(table_name, record_id, operation, old_values, changed_by)
        VALUES('data', OLD.id, 'DELETE', row_to_json(OLD), CURRENT_USER);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_data_audit ON data;
CREATE TRIGGER trg_data_audit
    AFTER INSERT OR UPDATE OR DELETE ON data FOR EACH ROW
    EXECUTE FUNCTION audit_data_changes();

-- ============================================================================
-- 7. UTILITY STORED PROCEDURES
-- ============================================================================
CREATE OR REPLACE FUNCTION soft_delete_record(p_id INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE data SET is_deleted = TRUE, deleted_at = CURRENT_TIMESTAMP
    WHERE id = p_id AND is_deleted = FALSE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Record % not found or already deleted', p_id; END IF;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION restore_deleted_record(p_id INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE data SET is_deleted = FALSE, deleted_at = NULL
    WHERE id = p_id AND is_deleted = TRUE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Record % not found or not deleted', p_id; END IF;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 8. VIEWS FOR COMMON QUERIES
-- ============================================================================
CREATE OR REPLACE VIEW v_data_active AS
SELECT * FROM data WHERE is_deleted = FALSE ORDER BY created_at DESC;

CREATE OR REPLACE VIEW v_data_valid AS
SELECT * FROM data WHERE is_deleted = FALSE AND is_valid = TRUE ORDER BY created_at DESC;

CREATE OR REPLACE VIEW v_data_errors AS
SELECT id, created_at, validation_errors, source_file
FROM data WHERE is_deleted = FALSE AND is_valid = FALSE ORDER BY created_at DESC;

-- ============================================================================
-- 9. ROLE-BASED ACCESS CONTROL (RBAC)
-- ============================================================================
DO $$
BEGIN
    CREATE ROLE app_user WITH LOGIN PASSWORD 'SecurePassword123!' NOSUPERUSER NOCREATEDB;
    CREATE ROLE app_readonly NOSUPERUSER NOCREATEDB;
EXCEPTION WHEN DUPLICATE_OBJECT THEN NULL;
END
$$;

GRANT USAGE ON SCHEMA public TO app_user, app_readonly;
GRANT SELECT, INSERT, UPDATE, DELETE ON data TO app_user;
GRANT SELECT ON audit_log TO app_user;
GRANT EXECUTE ON FUNCTION soft_delete_record, restore_deleted_record TO app_user;

GRANT SELECT ON data TO app_readonly;
GRANT SELECT ON v_data_active, v_data_valid, v_data_errors TO app_readonly;
GRANT SELECT ON audit_log TO app_readonly;

-- ============================================================================
-- 10. FINAL SETUP
-- ============================================================================
ANALYZE data;
ANALYZE audit_log;

COMMIT;
