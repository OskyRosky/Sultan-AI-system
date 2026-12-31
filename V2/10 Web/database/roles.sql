-- V2.7: the two roles of the web. NOT for the owner's server yet: it needs his own words. Only tried on disposable servers.
-- sultan_web        logs in, and can only execute the functions of schema web.
-- sultan_web_owner  owns those functions and cannot log in. It reads what they need and writes nothing.
DO $$
BEGIN
    IF to_regrole('sultan_web_owner') IS NULL THEN
        CREATE ROLE sultan_web_owner NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
    END IF;
    IF to_regrole('sultan_web') IS NULL THEN
        CREATE ROLE sultan_web LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5;      -- its password is given apart, never here
    END IF;
END $$;
ALTER ROLE sultan_web SET default_transaction_read_only = on;      -- against mistakes. What protects is that it has no permission
ALTER ROLE sultan_web SET statement_timeout = '5s';
ALTER ROLE sultan_web SET jit = off;
ALTER ROLE sultan_web SET lock_timeout = '2s';
ALTER ROLE sultan_web SET idle_in_transaction_session_timeout = '10s';
ALTER ROLE sultan_web SET idle_session_timeout = '60s';
ALTER ROLE sultan_web SET timezone = 'UTC';
