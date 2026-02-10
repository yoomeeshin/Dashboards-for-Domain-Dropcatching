-- Table: attempts with composite primary key
CREATE TABLE IF NOT EXISTS attempts (
    id SERIAL PRIMARY KEY,
    ts DOUBLE PRECISION,
    date DATE NOT NULL,
    hours_from_opening DOUBLE PRECISION,
    rtt DOUBLE PRECISION,
    bot VARCHAR(100) NOT NULL,
    UNIQUE (ts, bot, date)  
);

-- Table: success with composite primary key
CREATE TABLE IF NOT EXISTS success (
    id SERIAL PRIMARY KEY,
    ts DOUBLE PRECISION,
    date DATE NOT NULL,
    hours_from_opening DOUBLE PRECISION,
    bot VARCHAR(100) NOT NULL,
    UNIQUE (ts, bot, date)
);

-- Table: audit
CREATE TABLE IF NOT EXISTS audit (
    date DATE NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    bot VARCHAR(100) NOT NULL,
    PRIMARY KEY (file_path)
);

-- Table: error
CREATE TABLE IF NOT EXISTS error (
    id SERIAL PRIMARY KEY,                        -- unique identifier for each row
    error_id BIGINT DEFAULT -1,                      -- store -1 if no error
    latest_timestamp TIMESTAMP NOT NULL,          -- last time this error occurred
    date DATE NOT NULL,
    count INT NOT NULL,                           -- number of errors for the domain
    description TEXT,                             -- details about the error
    bot VARCHAR(100) NOT NULL,
    UNIQUE (description, date, bot)               -- ensures uniqueness per day/bot/error_id
);

-- Table: domain
CREATE TABLE IF NOT EXISTS domain (
    domain VARCHAR(255) NOT NULL,
    attempts INT NOT NULL,                          -- number of create commands sent
    is_success BOOLEAN NOT NULL,                    -- success (TRUE) or failure (FALSE)
    date DATE NOT NULL,
    bot VARCHAR(100) NOT NULL,
    available_timestamp DOUBLE PRECISION,
    PRIMARY KEY (domain, date, bot)                 -- ensures uniqueness per day/bot/domain
);

-- Table: domain event
CREATE TABLE IF NOT EXISTS domain_event (
    domain VARCHAR(255) NOT NULL,
    command_type VARCHAR(100) NOT NULL,             -- type of command (e.g., create, delete)
    date DATE NOT NULL,
    count INT NOT NULL,                             -- number of events for the domain
    bot VARCHAR(100) NOT NULL,
    PRIMARY KEY (domain, date, bot, command_type)   -- ensures uniqueness per day/bot/domain
);

-- Table: worker
CREATE TABLE IF NOT EXISTS workers (
    date DATE NOT NULL,
    bot VARCHAR(100) NOT NULL,
    mean_rtt DOUBLE PRECISION,                      -- store average RTT with precision
    worker VARCHAR(100) NOT NULL,                   -- worker identifier
    PRIMARY KEY (date, bot, worker)                 -- ensures uniqueness per day/bot/worker
);

-- Table: successful creations by worker
CREATE TABLE IF NOT EXISTS successful_creations_by_worker (
    date DATE NOT NULL,
    bot VARCHAR(100) NOT NULL,
    worker INT,
    first_success_rank INT,
    PRIMARY KEY (date, bot, worker)
);

-- Table: create
CREATE TABLE IF NOT EXISTS "create" (
    date DATE NOT NULL,
    bot VARCHAR(100) NOT NULL,
    first_successful_create DOUBLE PRECISION,        -- timestamp of first successful create
    first_create_delta DOUBLE PRECISION,             -- seconds from registry opening (or other ref point)
    last_successful_create DOUBLE PRECISION,         -- timestamp of last successful create
    last_create_delta DOUBLE PRECISION,              -- seconds from registry opening (or other ref point)
    PRIMARY KEY (date, bot)
);

-- Table: domain_log
CREATE TABLE IF NOT EXISTS domain_log (
    name VARCHAR(255) NOT NULL,
    output_file_path TEXT,
    PRIMARY KEY (name, output_file_path)
);

-- Table: success_fail_drop_time
CREATE TABLE IF NOT EXISTS success_fail_drop_time (
    event_id CHAR(32) PRIMARY KEY,                  -- unique identifier for the event
    bot VARCHAR(100) NOT NULL,                      -- bot identifier
    is_success BOOLEAN NOT NULL,                    -- domain's success status of send create command
    ts_diff_drop_time DOUBLE PRECISION,             -- time difference to drop time
    date DATE NOT NULL
);

-- Table: domain_drop_time
CREATE TABLE IF NOT EXISTS domain_drop_time (
    domain VARCHAR(255) PRIMARY KEY,                -- domain name
    bot VARCHAR(100) NOT NULL,                      -- bot identifier
    droptime DOUBLE PRECISION NOT NULL              -- drop time timestamp
);

-- Table: date_table
CREATE TABLE IF NOT EXISTS date_table (
    date DATE NOT NULL,                             -- date
    bot VARCHAR(100) NOT NULL,                      -- bot identifier
    average_whois DOUBLE PRECISION NOT NULL,        -- average whois duration
    success_rate DOUBLE PRECISION NOT NULL,         -- success rate for the day    
    PRIMARY KEY (date, bot)
);

-- Table: whois
CREATE TABLE IF NOT EXISTS whois (
    bot VARCHAR(100) NOT NULL,                      -- bot identifier
    drop_time_date DATE NOT NULL,                   -- drop date
    domain VARCHAR(100) NOT NULL,                   -- domain name
    drop_time TIME NOT NULL,                        -- drop time of domain
    whois_sent_time TIME NOT NULL,                  -- time of whois command sent  
    outcome BOOLEAN NOT NULL,                       -- outcome of availability
    PRIMARY KEY (domain, drop_time_date)
);