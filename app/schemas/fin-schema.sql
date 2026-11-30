--
-- PostgreSQL database dump
--

\restrict L8BCgWzHIdHiT3SCh5QS9VkgZnM2Jp0NICiHx84Hq85VwwskSfWtqS6fCu3W8kq

-- Dumped from database version 16.16 (Debian 16.16-1.pgdg13+1)
-- Dumped by pg_dump version 16.16 (Debian 16.16-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: customers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.customers (
    customer_id integer NOT NULL,
    meter_id text NOT NULL,
    city text,
    state text,
    latitude numeric(9,6),
    longitude numeric(9,6),
    timezone text
);


--
-- Name: ingestion_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ingestion_runs (
    id bigint NOT NULL,
    ingestion_date date NOT NULL,
    status character varying(20) DEFAULT 'running'::character varying NOT NULL,
    CONSTRAINT ingestion_runs_status_check CHECK (((status)::text = ANY (ARRAY[('running'::character varying)::text, ('completed'::character varying)::text, ('failed'::character varying)::text])))
);


--
-- Name: ingestion_runs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.ingestion_runs ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.ingestion_runs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: meter_reads; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.meter_reads (
    meter_id text NOT NULL,
    interval_start timestamp with time zone NOT NULL,
    kwh double precision NOT NULL,
    revision integer NOT NULL
);


--
-- Name: meter_reads_ingestion_status; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.meter_reads_ingestion_status (
    ingestion_run_id bigint NOT NULL,
    customer_id integer NOT NULL,
    status character varying(20) NOT NULL,
    reads_ingested integer DEFAULT 0,
    missing_intervals integer DEFAULT 0 NOT NULL,
    negative_reads integer DEFAULT 0 NOT NULL,
    error_message text,
    CONSTRAINT meter_reads_ingestion_status_status_check CHECK (((status)::text = ANY (ARRAY[('completed'::character varying)::text, ('failed'::character varying)::text])))
);


--
-- Name: weather_reads; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.weather_reads (
    latitude numeric(9,6) NOT NULL,
    longitude numeric(9,6) NOT NULL,
    observed_at timestamp with time zone NOT NULL,
    temperature_2m_c numeric(9,6),
    relative_humidity_2m numeric(5,2),
    precipitation_mm numeric(7,2),
    wind_speed_10m_kmh numeric(10,6),
    cloud_cover_percent numeric(5,1)
);


--
-- Name: customers customers_meter_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_meter_id_key UNIQUE (meter_id);


--
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);


--
-- Name: ingestion_runs ingestion_runs_ingestion_date_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_runs
    ADD CONSTRAINT ingestion_runs_ingestion_date_key UNIQUE (ingestion_date);


--
-- Name: ingestion_runs ingestion_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_runs
    ADD CONSTRAINT ingestion_runs_pkey PRIMARY KEY (id);


--
-- Name: meter_reads_ingestion_status meter_reads_ingestion_status_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meter_reads_ingestion_status
    ADD CONSTRAINT meter_reads_ingestion_status_pkey PRIMARY KEY (ingestion_run_id, customer_id);


--
-- Name: meter_reads meter_reads_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meter_reads
    ADD CONSTRAINT meter_reads_pkey PRIMARY KEY (meter_id, interval_start);


--
-- Name: weather_reads weather_observations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.weather_reads
    ADD CONSTRAINT weather_observations_pkey PRIMARY KEY (latitude, longitude, observed_at);


--
-- Name: meter_reads_ingestion_status meter_reads_ingestion_status_ingestion_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meter_reads_ingestion_status
    ADD CONSTRAINT meter_reads_ingestion_status_ingestion_run_id_fkey FOREIGN KEY (ingestion_run_id) REFERENCES public.ingestion_runs(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict L8BCgWzHIdHiT3SCh5QS9VkgZnM2Jp0NICiHx84Hq85VwwskSfWtqS6fCu3W8kq

