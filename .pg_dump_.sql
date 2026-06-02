--
-- PostgreSQL database dump
--

\restrict UM86kxkNrsvQS34jR1IOlfqObRiOS5wToi6UA4Qq9VsV2bc2sguOcfWN1qqhTK6

-- Dumped from database version 18.2
-- Dumped by pg_dump version 18.2

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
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
-- Name: accounts; Type: TABLE; Schema: public; Owner: omega
--

CREATE TABLE public.accounts (
    id text NOT NULL,
    name text NOT NULL,
    type text NOT NULL,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.accounts OWNER TO omega;

--
-- Name: ledger_entries; Type: TABLE; Schema: public; Owner: omega
--

CREATE TABLE public.ledger_entries (
    id text NOT NULL,
    debit_account text,
    credit_account text,
    amount numeric,
    memo text,
    event_type text,
    hash text,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.ledger_entries OWNER TO omega;

--
-- Name: transactions; Type: TABLE; Schema: public; Owner: omega
--

CREATE TABLE public.transactions (
    id text NOT NULL,
    wallet_id text,
    type text,
    amount numeric,
    status text,
    raw_event jsonb,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.transactions OWNER TO omega;

--
-- Name: wallets; Type: TABLE; Schema: public; Owner: omega
--

CREATE TABLE public.wallets (
    id text NOT NULL,
    account_id text,
    address text,
    balance numeric DEFAULT 0,
    currency text DEFAULT 'USD'::text,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.wallets OWNER TO omega;

--
-- Data for Name: accounts; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.accounts (id, name, type, created_at) FROM stdin;
treasury_001	Omega Treasury	treasury	2026-06-01 23:51:05.940431
merchant_001	Merchant Pool	merchant	2026-06-01 23:51:05.952536
\.


--
-- Data for Name: ledger_entries; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.ledger_entries (id, debit_account, credit_account, amount, memo, event_type, hash, created_at) FROM stdin;
\.


--
-- Data for Name: transactions; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.transactions (id, wallet_id, type, amount, status, raw_event, created_at) FROM stdin;
\.


--
-- Data for Name: wallets; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.wallets (id, account_id, address, balance, currency, created_at) FROM stdin;
\.


--
-- Name: accounts accounts_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.accounts
    ADD CONSTRAINT accounts_pkey PRIMARY KEY (id);


--
-- Name: ledger_entries ledger_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.ledger_entries
    ADD CONSTRAINT ledger_entries_pkey PRIMARY KEY (id);


--
-- Name: transactions transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_pkey PRIMARY KEY (id);


--
-- Name: wallets wallets_address_key; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.wallets
    ADD CONSTRAINT wallets_address_key UNIQUE (address);


--
-- Name: wallets wallets_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.wallets
    ADD CONSTRAINT wallets_pkey PRIMARY KEY (id);


--
-- PostgreSQL database dump complete
--

\unrestrict UM86kxkNrsvQS34jR1IOlfqObRiOS5wToi6UA4Qq9VsV2bc2sguOcfWN1qqhTK6

