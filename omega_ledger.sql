--
-- PostgreSQL database dump
--

\restrict 2XK3ZCW5iqFcfu8fbSd6p0xkappdZ9Qog3MEFebbZENyHq3ZGE52nUiaz2qvLDM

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
-- Name: fx_logs; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.fx_logs (
    id integer NOT NULL,
    from_currency text,
    to_currency text,
    rate numeric,
    amount numeric,
    converted_amount numeric,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.fx_logs OWNER TO u0_a253;

--
-- Name: fx_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: u0_a253
--

CREATE SEQUENCE public.fx_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fx_logs_id_seq OWNER TO u0_a253;

--
-- Name: fx_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: u0_a253
--

ALTER SEQUENCE public.fx_logs_id_seq OWNED BY public.fx_logs.id;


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
-- Name: fx_logs id; Type: DEFAULT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.fx_logs ALTER COLUMN id SET DEFAULT nextval('public.fx_logs_id_seq'::regclass);


--
-- Data for Name: accounts; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.accounts (id, name, type, created_at) FROM stdin;
treasury_001	Omega Treasury	treasury	2026-06-01 23:51:05.940431
merchant_001	Merchant Pool	merchant	2026-06-01 23:51:05.952536
\.


--
-- Data for Name: fx_logs; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.fx_logs (id, from_currency, to_currency, rate, amount, converted_amount, created_at) FROM stdin;
\.


--
-- Data for Name: ledger_entries; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.ledger_entries (id, debit_account, credit_account, amount, memo, event_type, hash, created_at) FROM stdin;
026f6f3f-a0aa-4c20-98a5-4cf73616381c	GENESIS	2db2e016-f6a1-4086-bec2-363edfb1c26b	995000125.25	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	987003ae54e331c0a67b74bf4a30801a	2026-06-02 11:17:51.43144
41e92613-8610-4100-918d-38ce244a96aa	GENESIS	fe881e17-8b24-42f4-ba4f-c1ce38770b51	999874.25	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	8810db680f9e4af0556369d3b958caac	2026-06-02 11:17:51.43144
f4ec819e-3b9a-4f00-ac36-0e61ed38c433	GENESIS	70e8cdae-983c-4392-a97a-4ae06217b303	999950.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	a5752ed4755ea306191370eb11464046	2026-06-02 11:17:51.43144
f15e007b-a001-49db-ba7c-61db84c07601	GENESIS	2ac05c75-c429-4550-b7c9-1a9bce3a17e7	1000.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	9cb0c59cd852c504b29f580329c94f91	2026-06-02 11:17:51.43144
eff17bf2-d1fd-44e3-9ae3-c03857f7d06d	GENESIS	8fcaf9c3-24d1-4c4b-ad88-856576b8b6e9	1626038.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	5a829c1705052ddee340f15e97a64800	2026-06-02 11:17:51.43144
3ae4e121-bbdf-43e3-bd42-f374769a95c9	GENESIS	7597e069-65bc-4b55-b420-a2a2682f53e0	1372487.5	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	4a5295188bf93a4a34d7a6b8178a9ccb	2026-06-02 11:17:51.43144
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
-- Name: fx_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: u0_a253
--

SELECT pg_catalog.setval('public.fx_logs_id_seq', 1, false);


--
-- Name: accounts accounts_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.accounts
    ADD CONSTRAINT accounts_pkey PRIMARY KEY (id);


--
-- Name: fx_logs fx_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.fx_logs
    ADD CONSTRAINT fx_logs_pkey PRIMARY KEY (id);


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

\unrestrict 2XK3ZCW5iqFcfu8fbSd6p0xkappdZ9Qog3MEFebbZENyHq3ZGE52nUiaz2qvLDM

