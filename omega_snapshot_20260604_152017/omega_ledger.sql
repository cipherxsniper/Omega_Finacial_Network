--
-- PostgreSQL database dump
--

\restrict FOwS55eWO5N3jQTqjp8Uw87kar9Ai0VLysb5VApEq5drRXwlXDv9QS1cy0fW5gz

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

--
-- Name: assign_global_sequence(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.assign_global_sequence() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.global_sequence := nextval('ledger_sequence');
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.assign_global_sequence() OWNER TO u0_a253;

--
-- Name: block_ledger_mutation(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.block_ledger_mutation() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    RAISE EXCEPTION 'LEDGER IS IMMUTABLE (WAL SOURCE ONLY)';
END;
$$;


ALTER FUNCTION public.block_ledger_mutation() OWNER TO u0_a253;

--
-- Name: enforce_projection_integrity(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.enforce_projection_integrity() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    -- block direct modification patterns (defensive safety)
    IF TG_OP = 'UPDATE' THEN
        RAISE EXCEPTION 'Direct UPDATE on ledger_entries is forbidden';
    END IF;

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'DELETE on ledger_entries is forbidden (event-sourcing enforced)';
    END IF;

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.enforce_projection_integrity() OWNER TO u0_a253;

--
-- Name: ledger_outbox_emit(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.ledger_outbox_emit() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO ledger_outbox (
        id,
        global_sequence,
        event_type,
        payload
    )
    VALUES (
        NEW.id,
        NEW.global_sequence,
        NEW.event_type,
        jsonb_build_object(
            'debit', NEW.debit_account,
            'credit', NEW.credit_account,
            'amount', NEW.amount,
            'created_at', NEW.created_at
        )
    );

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.ledger_outbox_emit() OWNER TO u0_a253;

--
-- Name: ledger_outbox_writer(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.ledger_outbox_writer() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO ledger_outbox (
        id,
        global_sequence,
        event_hash,
        processed
    )
    VALUES (
        NEW.id,
        NEW.global_sequence,
        NEW.hash,
        false
    );

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.ledger_outbox_writer() OWNER TO u0_a253;

--
-- Name: ledger_to_wal(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.ledger_to_wal() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO ledger_wal_stream (
        ledger_id,
        debit_account,
        credit_account,
        amount,
        created_at
    )
    VALUES (
        NEW.id,
        NEW.debit_account,
        NEW.credit_account,
        NEW.amount,
        NEW.created_at
    );

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.ledger_to_wal() OWNER TO u0_a253;

--
-- Name: refresh_ledger_balances_mv(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.refresh_ledger_balances_mv() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY ledger_balances_mv;
    RETURN NULL;
END;
$$;


ALTER FUNCTION public.refresh_ledger_balances_mv() OWNER TO u0_a253;

--
-- Name: replay_balances(); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.replay_balances() RETURNS TABLE(account text, balance numeric)
    LANGUAGE plpgsql
    AS $$
BEGIN
    RETURN QUERY
    SELECT
        account,
        SUM(delta) AS balance
    FROM (
        SELECT credit_account AS account, amount AS delta
        FROM ledger_replay

        UNION ALL

        SELECT debit_account AS account, -amount AS delta
        FROM ledger_replay
    ) t
    GROUP BY account;
END;
$$;


ALTER FUNCTION public.replay_balances() OWNER TO u0_a253;

--
-- Name: wal_hash(text, text, text, numeric, timestamp without time zone, text); Type: FUNCTION; Schema: public; Owner: u0_a253
--

CREATE FUNCTION public.wal_hash(ledger_id text, debit text, credit text, amount numeric, created_at timestamp without time zone, prev_hash text) RETURNS text
    LANGUAGE plpgsql
    AS $$
BEGIN
    RETURN encode(
        digest(
            ledger_id || debit || credit || amount::text || created_at::text || COALESCE(prev_hash,''),
            'sha256'
        ),
        'hex'
    );
END;
$$;


ALTER FUNCTION public.wal_hash(ledger_id text, debit text, credit text, amount numeric, created_at timestamp without time zone, prev_hash text) OWNER TO u0_a253;

SET default_tablespace = '';

SET default_table_access_method = heap;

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
    created_at timestamp without time zone DEFAULT now(),
    direction text,
    global_sequence bigint NOT NULL,
    CONSTRAINT ledger_direction_check CHECK ((direction = ANY (ARRAY['DEBIT'::text, 'CREDIT'::text])))
);


ALTER TABLE public.ledger_entries OWNER TO omega;

--
-- Name: account_balance_snapshot; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.account_balance_snapshot AS
 SELECT account,
    (sum(
        CASE
            WHEN (side = 'CREDIT'::text) THEN amount
            ELSE (0)::numeric
        END) - sum(
        CASE
            WHEN (side = 'DEBIT'::text) THEN amount
            ELSE (0)::numeric
        END)) AS balance
   FROM ( SELECT ledger_entries.credit_account AS account,
            ledger_entries.amount,
            'CREDIT'::text AS side
           FROM public.ledger_entries
        UNION ALL
         SELECT ledger_entries.debit_account AS account,
            ledger_entries.amount,
            'DEBIT'::text AS side
           FROM public.ledger_entries) t
  GROUP BY account;


ALTER VIEW public.account_balance_snapshot OWNER TO u0_a253;

--
-- Name: account_balances_mv; Type: MATERIALIZED VIEW; Schema: public; Owner: u0_a253
--

CREATE MATERIALIZED VIEW public.account_balances_mv AS
 SELECT account,
    (sum(credit) - sum(debit)) AS balance
   FROM ( SELECT ledger_entries.credit_account AS account,
            ledger_entries.amount AS credit,
            (0)::numeric AS debit
           FROM public.ledger_entries
          WHERE (ledger_entries.credit_account IS NOT NULL)
        UNION ALL
         SELECT ledger_entries.debit_account AS account,
            (0)::numeric AS credit,
            ledger_entries.amount AS debit
           FROM public.ledger_entries
          WHERE (ledger_entries.debit_account IS NOT NULL)) t
  GROUP BY account
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.account_balances_mv OWNER TO u0_a253;

--
-- Name: account_ledger_map; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.account_ledger_map (
    account_id text NOT NULL,
    ledger_account text NOT NULL
);


ALTER TABLE public.account_ledger_map OWNER TO u0_a253;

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
-- Name: debit_balances; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.debit_balances AS
 SELECT debit_account AS account,
    sum(amount) AS debit
   FROM public.ledger_entries
  GROUP BY debit_account;


ALTER VIEW public.debit_balances OWNER TO u0_a253;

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
-- Name: ledger_anomalies; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.ledger_anomalies (
    id integer NOT NULL,
    account text,
    drift numeric,
    severity text,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.ledger_anomalies OWNER TO u0_a253;

--
-- Name: ledger_anomalies_id_seq; Type: SEQUENCE; Schema: public; Owner: u0_a253
--

CREATE SEQUENCE public.ledger_anomalies_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ledger_anomalies_id_seq OWNER TO u0_a253;

--
-- Name: ledger_anomalies_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: u0_a253
--

ALTER SEQUENCE public.ledger_anomalies_id_seq OWNED BY public.ledger_anomalies.id;


--
-- Name: ledger_balance_stream; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.ledger_balance_stream AS
 SELECT account,
    delta
   FROM ( SELECT ledger_entries.credit_account AS account,
            ledger_entries.amount AS delta
           FROM public.ledger_entries
        UNION ALL
         SELECT ledger_entries.debit_account AS account,
            (- ledger_entries.amount) AS delta
           FROM public.ledger_entries) t;


ALTER VIEW public.ledger_balance_stream OWNER TO u0_a253;

--
-- Name: ledger_wal_stream; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.ledger_wal_stream (
    global_sequence bigint NOT NULL,
    ledger_id text NOT NULL,
    debit_account text,
    credit_account text,
    amount numeric NOT NULL,
    created_at timestamp without time zone DEFAULT now(),
    prev_hash text
);


ALTER TABLE public.ledger_wal_stream OWNER TO u0_a253;

--
-- Name: ledger_balances; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.ledger_balances AS
 SELECT account,
    sum(delta) AS balance
   FROM ( SELECT ledger_wal_stream.credit_account AS account,
            ledger_wal_stream.amount AS delta
           FROM public.ledger_wal_stream
        UNION ALL
         SELECT ledger_wal_stream.debit_account AS account,
            (- ledger_wal_stream.amount) AS delta
           FROM public.ledger_wal_stream) t
  GROUP BY account;


ALTER VIEW public.ledger_balances OWNER TO u0_a253;

--
-- Name: ledger_balances_mv; Type: MATERIALIZED VIEW; Schema: public; Owner: u0_a253
--

CREATE MATERIALIZED VIEW public.ledger_balances_mv AS
 SELECT account,
    balance
   FROM public.ledger_balances
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.ledger_balances_mv OWNER TO u0_a253;

--
-- Name: ledger_entries_global_sequence_seq; Type: SEQUENCE; Schema: public; Owner: omega
--

CREATE SEQUENCE public.ledger_entries_global_sequence_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ledger_entries_global_sequence_seq OWNER TO omega;

--
-- Name: ledger_entries_global_sequence_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: omega
--

ALTER SEQUENCE public.ledger_entries_global_sequence_seq OWNED BY public.ledger_entries.global_sequence;


--
-- Name: ledger_outbox; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.ledger_outbox (
    id uuid DEFAULT gen_random_uuid(),
    ledger_id text,
    created_at timestamp without time zone DEFAULT now(),
    processed boolean DEFAULT false,
    global_sequence bigint,
    event_hash text,
    event_type text,
    payload jsonb
);


ALTER TABLE public.ledger_outbox OWNER TO u0_a253;

--
-- Name: ledger_replay; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.ledger_replay AS
 SELECT id,
    debit_account,
    credit_account,
    amount,
    memo,
    event_type,
    hash,
    created_at,
    direction,
    global_sequence
   FROM public.ledger_entries
  ORDER BY global_sequence;


ALTER VIEW public.ledger_replay OWNER TO u0_a253;

--
-- Name: ledger_sequence; Type: SEQUENCE; Schema: public; Owner: u0_a253
--

CREATE SEQUENCE public.ledger_sequence
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ledger_sequence OWNER TO u0_a253;

--
-- Name: ledger_snapshots; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.ledger_snapshots (
    account text NOT NULL,
    global_sequence bigint NOT NULL,
    balance numeric,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.ledger_snapshots OWNER TO u0_a253;

--
-- Name: ledger_state_hashes; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.ledger_state_hashes (
    node_id text NOT NULL,
    global_sequence bigint NOT NULL,
    state_hash text,
    created_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.ledger_state_hashes OWNER TO u0_a253;

--
-- Name: ledger_wal_stream_global_sequence_seq; Type: SEQUENCE; Schema: public; Owner: u0_a253
--

CREATE SEQUENCE public.ledger_wal_stream_global_sequence_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ledger_wal_stream_global_sequence_seq OWNER TO u0_a253;

--
-- Name: ledger_wal_stream_global_sequence_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: u0_a253
--

ALTER SEQUENCE public.ledger_wal_stream_global_sequence_seq OWNED BY public.ledger_wal_stream.global_sequence;


--
-- Name: reserve_accounts; Type: VIEW; Schema: public; Owner: u0_a253
--

CREATE VIEW public.reserve_accounts AS
 SELECT a.id,
    a.name,
    a.type,
    m.ledger_account,
    lb.balance
   FROM ((public.accounts a
     JOIN public.account_ledger_map m ON ((a.id = m.account_id)))
     LEFT JOIN public.ledger_balances lb ON ((lb.account = m.ledger_account)))
  WHERE (a.type = 'reserve'::text);


ALTER VIEW public.reserve_accounts OWNER TO u0_a253;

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
-- Name: wal_node_state; Type: TABLE; Schema: public; Owner: u0_a253
--

CREATE TABLE public.wal_node_state (
    node_id text NOT NULL,
    last_sequence bigint,
    last_hash text,
    updated_at timestamp without time zone DEFAULT now()
);


ALTER TABLE public.wal_node_state OWNER TO u0_a253;

--
-- Name: wallet_balances_mv; Type: MATERIALIZED VIEW; Schema: public; Owner: u0_a253
--

CREATE MATERIALIZED VIEW public.wallet_balances_mv AS
 SELECT account,
    balance
   FROM public.account_balances_mv
  WHERE (account <> ALL (ARRAY['GENESIS'::text, 'SYSTEM'::text]))
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.wallet_balances_mv OWNER TO u0_a253;

--
-- Name: wallets; Type: TABLE; Schema: public; Owner: omega
--

CREATE TABLE public.wallets (
    id text NOT NULL,
    account_id text,
    address text,
    balance numeric DEFAULT 0,
    currency text DEFAULT 'USD'::text,
    created_at timestamp without time zone DEFAULT now(),
    available_balance numeric DEFAULT 0
);


ALTER TABLE public.wallets OWNER TO omega;

--
-- Name: fx_logs id; Type: DEFAULT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.fx_logs ALTER COLUMN id SET DEFAULT nextval('public.fx_logs_id_seq'::regclass);


--
-- Name: ledger_anomalies id; Type: DEFAULT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_anomalies ALTER COLUMN id SET DEFAULT nextval('public.ledger_anomalies_id_seq'::regclass);


--
-- Name: ledger_entries global_sequence; Type: DEFAULT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.ledger_entries ALTER COLUMN global_sequence SET DEFAULT nextval('public.ledger_entries_global_sequence_seq'::regclass);


--
-- Name: ledger_wal_stream global_sequence; Type: DEFAULT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_wal_stream ALTER COLUMN global_sequence SET DEFAULT nextval('public.ledger_wal_stream_global_sequence_seq'::regclass);


--
-- Data for Name: account_ledger_map; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.account_ledger_map (account_id, ledger_account) FROM stdin;
ofn_primary_reserve	2109a4cc-a066-4698-a478-a786bf096318
treasury_001	SYSTEM
merchant_001	GENESIS
\.


--
-- Data for Name: accounts; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.accounts (id, name, type, created_at) FROM stdin;
treasury_001	Omega Treasury	treasury	2026-06-01 23:51:05.940431
merchant_001	Merchant Pool	merchant	2026-06-01 23:51:05.952536
ofn_primary_reserve	OFN Primary Reserve	reserve	2026-06-04 14:41:45.152789
\.


--
-- Data for Name: fx_logs; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.fx_logs (id, from_currency, to_currency, rate, amount, converted_amount, created_at) FROM stdin;
\.


--
-- Data for Name: ledger_anomalies; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.ledger_anomalies (id, account, drift, severity, created_at) FROM stdin;
\.


--
-- Data for Name: ledger_entries; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.ledger_entries (id, debit_account, credit_account, amount, memo, event_type, hash, created_at, direction, global_sequence) FROM stdin;
026f6f3f-a0aa-4c20-98a5-4cf73616381c	GENESIS	2db2e016-f6a1-4086-bec2-363edfb1c26b	995000125.25	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	987003ae54e331c0a67b74bf4a30801a	2026-06-02 11:17:51.43144	\N	1
41e92613-8610-4100-918d-38ce244a96aa	GENESIS	fe881e17-8b24-42f4-ba4f-c1ce38770b51	999874.25	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	8810db680f9e4af0556369d3b958caac	2026-06-02 11:17:51.43144	\N	2
f4ec819e-3b9a-4f00-ac36-0e61ed38c433	GENESIS	70e8cdae-983c-4392-a97a-4ae06217b303	999950.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	a5752ed4755ea306191370eb11464046	2026-06-02 11:17:51.43144	\N	3
f15e007b-a001-49db-ba7c-61db84c07601	GENESIS	2ac05c75-c429-4550-b7c9-1a9bce3a17e7	1000.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	9cb0c59cd852c504b29f580329c94f91	2026-06-02 11:17:51.43144	\N	4
eff17bf2-d1fd-44e3-9ae3-c03857f7d06d	GENESIS	8fcaf9c3-24d1-4c4b-ad88-856576b8b6e9	1626038.0	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	5a829c1705052ddee340f15e97a64800	2026-06-02 11:17:51.43144	\N	5
3ae4e121-bbdf-43e3-bd42-f374769a95c9	GENESIS	7597e069-65bc-4b55-b420-a2a2682f53e0	1372487.5	GENESIS BOOTSTRAP FROM BANK STATE	GENESIS	4a5295188bf93a4a34d7a6b8178a9ccb	2026-06-02 11:17:51.43144	\N	6
7e5f96ee-2934-47ec-8bd2-e3b4ef54670f	GENESIS	2109a4cc-a066-4698-a478-a786bf096318	1000000.00	SETTLEMENT: Omega Ledger → Thomas Lee Harvey Wallet	SETTLEMENT	b1386e8fb5f53e27c8be8a696e8ab022	2026-06-03 23:23:59.010326	\N	7
538cf31e-f1df-46ed-a6bc-4d67a9a6d9d9	SYSTEM	2109a4cc-a066-4698-a478-a786bf096318	123.45	LIVE TEST - v5.2.1 HARDENED CORE	TRANSFER	\N	2026-06-04 02:16:32.345756	CREDIT	8
7c9a4317-c587-441f-b96f-8207e8d5dacf	SYSTEM	TEST_ACCOUNT_A	1000.00	v5.3 LIVE TEST	TRANSFER	\N	2026-06-04 02:20:00.889004	\N	9
f0215ffa-74ea-4a0d-9a31-1713dc2ad3b5	SYSTEM	TEST_ACCOUNT_B	2500.00	v5.3 LIVE TEST	TRANSFER	\N	2026-06-04 02:20:00.889004	\N	10
\.


--
-- Data for Name: ledger_outbox; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.ledger_outbox (id, ledger_id, created_at, processed, global_sequence, event_hash, event_type, payload) FROM stdin;
\.


--
-- Data for Name: ledger_snapshots; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.ledger_snapshots (account, global_sequence, balance, created_at) FROM stdin;
\.


--
-- Data for Name: ledger_state_hashes; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.ledger_state_hashes (node_id, global_sequence, state_hash, created_at) FROM stdin;
\.


--
-- Data for Name: ledger_wal_stream; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.ledger_wal_stream (global_sequence, ledger_id, debit_account, credit_account, amount, created_at, prev_hash) FROM stdin;
\.


--
-- Data for Name: transactions; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.transactions (id, wallet_id, type, amount, status, raw_event, created_at) FROM stdin;
\.


--
-- Data for Name: wal_node_state; Type: TABLE DATA; Schema: public; Owner: u0_a253
--

COPY public.wal_node_state (node_id, last_sequence, last_hash, updated_at) FROM stdin;
\.


--
-- Data for Name: wallets; Type: TABLE DATA; Schema: public; Owner: omega
--

COPY public.wallets (id, account_id, address, balance, currency, created_at, available_balance) FROM stdin;
\.


--
-- Name: fx_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: u0_a253
--

SELECT pg_catalog.setval('public.fx_logs_id_seq', 1, false);


--
-- Name: ledger_anomalies_id_seq; Type: SEQUENCE SET; Schema: public; Owner: u0_a253
--

SELECT pg_catalog.setval('public.ledger_anomalies_id_seq', 1, false);


--
-- Name: ledger_entries_global_sequence_seq; Type: SEQUENCE SET; Schema: public; Owner: omega
--

SELECT pg_catalog.setval('public.ledger_entries_global_sequence_seq', 10, true);


--
-- Name: ledger_sequence; Type: SEQUENCE SET; Schema: public; Owner: u0_a253
--

SELECT pg_catalog.setval('public.ledger_sequence', 1, false);


--
-- Name: ledger_wal_stream_global_sequence_seq; Type: SEQUENCE SET; Schema: public; Owner: u0_a253
--

SELECT pg_catalog.setval('public.ledger_wal_stream_global_sequence_seq', 1, false);


--
-- Name: account_ledger_map account_ledger_map_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.account_ledger_map
    ADD CONSTRAINT account_ledger_map_pkey PRIMARY KEY (account_id);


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
-- Name: ledger_anomalies ledger_anomalies_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_anomalies
    ADD CONSTRAINT ledger_anomalies_pkey PRIMARY KEY (id);


--
-- Name: ledger_entries ledger_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.ledger_entries
    ADD CONSTRAINT ledger_entries_pkey PRIMARY KEY (id);


--
-- Name: ledger_entries ledger_global_sequence_unique; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.ledger_entries
    ADD CONSTRAINT ledger_global_sequence_unique UNIQUE (global_sequence);


--
-- Name: ledger_snapshots ledger_snapshots_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_snapshots
    ADD CONSTRAINT ledger_snapshots_pkey PRIMARY KEY (account, global_sequence);


--
-- Name: ledger_state_hashes ledger_state_hashes_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_state_hashes
    ADD CONSTRAINT ledger_state_hashes_pkey PRIMARY KEY (node_id, global_sequence);


--
-- Name: ledger_wal_stream ledger_wal_stream_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.ledger_wal_stream
    ADD CONSTRAINT ledger_wal_stream_pkey PRIMARY KEY (global_sequence);


--
-- Name: transactions transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: omega
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_pkey PRIMARY KEY (id);


--
-- Name: wal_node_state wal_node_state_pkey; Type: CONSTRAINT; Schema: public; Owner: u0_a253
--

ALTER TABLE ONLY public.wal_node_state
    ADD CONSTRAINT wal_node_state_pkey PRIMARY KEY (node_id);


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
-- Name: account_balances_mv_idx; Type: INDEX; Schema: public; Owner: u0_a253
--

CREATE UNIQUE INDEX account_balances_mv_idx ON public.account_balances_mv USING btree (account);


--
-- Name: ledger_balances_mv_account_idx; Type: INDEX; Schema: public; Owner: u0_a253
--

CREATE UNIQUE INDEX ledger_balances_mv_account_idx ON public.ledger_balances_mv USING btree (account);


--
-- Name: wallet_balances_mv_account_idx; Type: INDEX; Schema: public; Owner: u0_a253
--

CREATE UNIQUE INDEX wallet_balances_mv_account_idx ON public.wallet_balances_mv USING btree (account);


--
-- Name: ledger_entries ledger_entries_lock; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_entries_lock BEFORE DELETE OR UPDATE ON public.ledger_entries FOR EACH ROW EXECUTE FUNCTION public.enforce_projection_integrity();


--
-- Name: ledger_entries ledger_entries_projection_refresh; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_entries_projection_refresh AFTER INSERT ON public.ledger_entries FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_ledger_balances_mv();


--
-- Name: ledger_entries ledger_no_update; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_no_update BEFORE DELETE OR UPDATE ON public.ledger_entries FOR EACH ROW EXECUTE FUNCTION public.block_ledger_mutation();


--
-- Name: ledger_entries ledger_outbox_trigger; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_outbox_trigger AFTER INSERT ON public.ledger_entries FOR EACH ROW EXECUTE FUNCTION public.ledger_outbox_emit();


--
-- Name: ledger_entries ledger_sequence_trigger; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_sequence_trigger BEFORE INSERT ON public.ledger_entries FOR EACH ROW EXECUTE FUNCTION public.assign_global_sequence();


--
-- Name: ledger_entries ledger_wal_trigger; Type: TRIGGER; Schema: public; Owner: omega
--

CREATE TRIGGER ledger_wal_trigger AFTER INSERT ON public.ledger_entries FOR EACH ROW EXECUTE FUNCTION public.ledger_to_wal();


--
-- Name: account_balances_mv; Type: MATERIALIZED VIEW DATA; Schema: public; Owner: u0_a253
--

REFRESH MATERIALIZED VIEW public.account_balances_mv;


--
-- Name: ledger_balances_mv; Type: MATERIALIZED VIEW DATA; Schema: public; Owner: u0_a253
--

REFRESH MATERIALIZED VIEW public.ledger_balances_mv;


--
-- Name: wallet_balances_mv; Type: MATERIALIZED VIEW DATA; Schema: public; Owner: u0_a253
--

REFRESH MATERIALIZED VIEW public.wallet_balances_mv;


--
-- PostgreSQL database dump complete
--

\unrestrict FOwS55eWO5N3jQTqjp8Uw87kar9Ai0VLysb5VApEq5drRXwlXDv9QS1cy0fW5gz

