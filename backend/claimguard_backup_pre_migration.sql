--
-- PostgreSQL database dump
--

\restrict 6NbaFTUH5NcOrDlOL62SE6dQmKn9qKEv7A3D35sY4A7g16EKcfMmtzdClBnJcIX

-- Dumped from database version 18.6
-- Dumped by pg_dump version 18.6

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
-- Name: agent_findings; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.agent_findings (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    agent_name character varying(100) NOT NULL,
    finding_type character varying(100) NOT NULL,
    field character varying(100) NOT NULL,
    expected_value text,
    found_value text,
    status character varying(50) NOT NULL,
    severity character varying(50),
    explanation text NOT NULL,
    evidence_docs json,
    is_disputed boolean,
    is_resolved boolean,
    created_at timestamp without time zone
);


ALTER TABLE public.agent_findings OWNER TO postgres;

--
-- Name: agent_findings_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.agent_findings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.agent_findings_id_seq OWNER TO postgres;

--
-- Name: agent_findings_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.agent_findings_id_seq OWNED BY public.agent_findings.id;


--
-- Name: agent_runs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.agent_runs (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    agent_name character varying(100) NOT NULL,
    status character varying(50),
    start_time timestamp without time zone,
    end_time timestamp without time zone,
    execution_time_ms integer,
    logs json,
    created_at timestamp without time zone
);


ALTER TABLE public.agent_runs OWNER TO postgres;

--
-- Name: agent_runs_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.agent_runs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.agent_runs_id_seq OWNER TO postgres;

--
-- Name: agent_runs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.agent_runs_id_seq OWNED BY public.agent_runs.id;


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.audit_logs (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    user_id integer,
    action character varying(100) NOT NULL,
    entity_type character varying(100),
    entity_id character varying(100),
    details json,
    ip_address character varying(50),
    created_at timestamp without time zone
);


ALTER TABLE public.audit_logs OWNER TO postgres;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.audit_logs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_logs_id_seq OWNER TO postgres;

--
-- Name: audit_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.audit_logs_id_seq OWNED BY public.audit_logs.id;


--
-- Name: claims; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.claims (
    id integer NOT NULL,
    claim_number character varying(100) NOT NULL,
    policy_id integer,
    category character varying(50) NOT NULL,
    customer_name character varying(255) NOT NULL,
    policy_number character varying(100) NOT NULL,
    claim_amount double precision NOT NULL,
    incident_date date NOT NULL,
    incident_description text NOT NULL,
    status character varying(50) NOT NULL,
    details json,
    created_by_id integer,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.claims OWNER TO postgres;

--
-- Name: claims_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.claims_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.claims_id_seq OWNER TO postgres;

--
-- Name: claims_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.claims_id_seq OWNED BY public.claims.id;


--
-- Name: documents; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.documents (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    document_type character varying(50) NOT NULL,
    original_filename character varying(255) NOT NULL,
    stored_filename character varying(255) NOT NULL,
    file_path character varying(500) NOT NULL,
    file_size integer NOT NULL,
    mime_type character varying(100) NOT NULL,
    is_ocr_applied boolean,
    uploaded_at timestamp without time zone
);


ALTER TABLE public.documents OWNER TO postgres;

--
-- Name: documents_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.documents_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.documents_id_seq OWNER TO postgres;

--
-- Name: documents_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.documents_id_seq OWNED BY public.documents.id;


--
-- Name: extracted_fields; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.extracted_fields (
    id integer NOT NULL,
    document_id integer NOT NULL,
    claim_id integer NOT NULL,
    field_name character varying(100) NOT NULL,
    field_value text,
    confidence double precision,
    source_page integer,
    validation_status character varying(50),
    created_at timestamp without time zone
);


ALTER TABLE public.extracted_fields OWNER TO postgres;

--
-- Name: extracted_fields_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.extracted_fields_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.extracted_fields_id_seq OWNER TO postgres;

--
-- Name: extracted_fields_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.extracted_fields_id_seq OWNED BY public.extracted_fields.id;


--
-- Name: investigation_reports; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.investigation_reports (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    executive_summary text NOT NULL,
    policy_verdict text NOT NULL,
    evidence_verdict text NOT NULL,
    risk_verdict text NOT NULL,
    recommended_action character varying(100) NOT NULL,
    missing_documents json,
    key_findings_summary json,
    generated_at timestamp without time zone
);


ALTER TABLE public.investigation_reports OWNER TO postgres;

--
-- Name: investigation_reports_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.investigation_reports_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.investigation_reports_id_seq OWNER TO postgres;

--
-- Name: investigation_reports_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.investigation_reports_id_seq OWNED BY public.investigation_reports.id;


--
-- Name: policies; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.policies (
    id integer NOT NULL,
    policy_number character varying(100) NOT NULL,
    category character varying(50) NOT NULL,
    customer_name character varying(255) NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    coverage_limit double precision NOT NULL,
    deductible double precision,
    exclusions json,
    terms json,
    document_id integer,
    is_active boolean,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.policies OWNER TO postgres;

--
-- Name: policies_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.policies_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.policies_id_seq OWNER TO postgres;

--
-- Name: policies_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.policies_id_seq OWNED BY public.policies.id;


--
-- Name: review_decisions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.review_decisions (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    officer_id integer,
    decision_type character varying(100) NOT NULL,
    notes text NOT NULL,
    requested_items json,
    created_at timestamp without time zone
);


ALTER TABLE public.review_decisions OWNER TO postgres;

--
-- Name: review_decisions_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.review_decisions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.review_decisions_id_seq OWNER TO postgres;

--
-- Name: review_decisions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.review_decisions_id_seq OWNED BY public.review_decisions.id;


--
-- Name: risk_assessments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.risk_assessments (
    id integer NOT NULL,
    claim_id integer NOT NULL,
    risk_score double precision NOT NULL,
    risk_category character varying(50) NOT NULL,
    factor_breakdown json,
    explanation text NOT NULL,
    created_at timestamp without time zone
);


ALTER TABLE public.risk_assessments OWNER TO postgres;

--
-- Name: risk_assessments_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.risk_assessments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.risk_assessments_id_seq OWNER TO postgres;

--
-- Name: risk_assessments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.risk_assessments_id_seq OWNED BY public.risk_assessments.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users (
    id integer NOT NULL,
    email character varying(255) NOT NULL,
    hashed_password character varying(255) NOT NULL,
    full_name character varying(255) NOT NULL,
    role character varying(50) NOT NULL,
    is_active boolean,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.users OWNER TO postgres;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.users_id_seq OWNER TO postgres;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: agent_findings id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_findings ALTER COLUMN id SET DEFAULT nextval('public.agent_findings_id_seq'::regclass);


--
-- Name: agent_runs id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_runs ALTER COLUMN id SET DEFAULT nextval('public.agent_runs_id_seq'::regclass);


--
-- Name: audit_logs id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs ALTER COLUMN id SET DEFAULT nextval('public.audit_logs_id_seq'::regclass);


--
-- Name: claims id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.claims ALTER COLUMN id SET DEFAULT nextval('public.claims_id_seq'::regclass);


--
-- Name: documents id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.documents ALTER COLUMN id SET DEFAULT nextval('public.documents_id_seq'::regclass);


--
-- Name: extracted_fields id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.extracted_fields ALTER COLUMN id SET DEFAULT nextval('public.extracted_fields_id_seq'::regclass);


--
-- Name: investigation_reports id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.investigation_reports ALTER COLUMN id SET DEFAULT nextval('public.investigation_reports_id_seq'::regclass);


--
-- Name: policies id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.policies ALTER COLUMN id SET DEFAULT nextval('public.policies_id_seq'::regclass);


--
-- Name: review_decisions id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.review_decisions ALTER COLUMN id SET DEFAULT nextval('public.review_decisions_id_seq'::regclass);


--
-- Name: risk_assessments id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_assessments ALTER COLUMN id SET DEFAULT nextval('public.risk_assessments_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Data for Name: agent_findings; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.agent_findings (id, claim_id, agent_name, finding_type, field, expected_value, found_value, status, severity, explanation, evidence_docs, is_disputed, is_resolved, created_at) FROM stdin;
\.


--
-- Data for Name: agent_runs; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.agent_runs (id, claim_id, agent_name, status, start_time, end_time, execution_time_ms, logs, created_at) FROM stdin;
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.audit_logs (id, claim_id, user_id, action, entity_type, entity_id, details, ip_address, created_at) FROM stdin;
\.


--
-- Data for Name: claims; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.claims (id, claim_number, policy_id, category, customer_name, policy_number, claim_amount, incident_date, incident_description, status, details, created_by_id, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: documents; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.documents (id, claim_id, document_type, original_filename, stored_filename, file_path, file_size, mime_type, is_ocr_applied, uploaded_at) FROM stdin;
\.


--
-- Data for Name: extracted_fields; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.extracted_fields (id, document_id, claim_id, field_name, field_value, confidence, source_page, validation_status, created_at) FROM stdin;
\.


--
-- Data for Name: investigation_reports; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.investigation_reports (id, claim_id, executive_summary, policy_verdict, evidence_verdict, risk_verdict, recommended_action, missing_documents, key_findings_summary, generated_at) FROM stdin;
\.


--
-- Data for Name: policies; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.policies (id, policy_number, category, customer_name, start_date, end_date, coverage_limit, deductible, exclusions, terms, document_id, is_active, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: review_decisions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.review_decisions (id, claim_id, officer_id, decision_type, notes, requested_items, created_at) FROM stdin;
\.


--
-- Data for Name: risk_assessments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.risk_assessments (id, claim_id, risk_score, risk_category, factor_breakdown, explanation, created_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users (id, email, hashed_password, full_name, role, is_active, created_at, updated_at) FROM stdin;
1	officer@claimguard.ai	$2b$12$5WNq3NcpZ9CCeNesxzgXvODh3p70ay/UgzagADQucg8nXQfEoB85O	Sarah Jenkins (Claims Officer)	officer	t	2026-11-20 15:06:32.204989	2026-11-20 15:06:32.204989
2	investigator@claimguard.ai	$2b$12$FfR3GHHfyWjsVF.SpIhNuu7FqFij6xpUT.apOh/bd.IuMfrhXAWv.	David Vance (Senior SIU Investigator)	investigator	t	2026-11-20 15:06:32.204989	2026-11-20 15:06:32.204989
3	admin@claimguard.ai	$2b$12$TPvZtjafGdP2nUBfixnX3.C0OY6DWLW73Ah7bFdUh2Ae/rxAMRQC6	System Administrator	admin	t	2026-11-20 15:06:32.204989	2026-11-20 15:06:32.204989
4	shreyapkale22@gmail.com	$2b$12$4nK289cL3CwmsfvdLZkbdeLVJaey3FReIWSXBAQkWyLrsxukKNHGS	Shreya Kale	officer	t	2026-11-20 15:07:15.330824	2026-11-20 15:07:15.330824
\.


--
-- Name: agent_findings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.agent_findings_id_seq', 1, false);


--
-- Name: agent_runs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.agent_runs_id_seq', 1, false);


--
-- Name: audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.audit_logs_id_seq', 1, false);


--
-- Name: claims_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.claims_id_seq', 1, false);


--
-- Name: documents_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.documents_id_seq', 1, false);


--
-- Name: extracted_fields_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.extracted_fields_id_seq', 1, false);


--
-- Name: investigation_reports_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.investigation_reports_id_seq', 1, false);


--
-- Name: policies_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.policies_id_seq', 1, false);


--
-- Name: review_decisions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.review_decisions_id_seq', 1, false);


--
-- Name: risk_assessments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.risk_assessments_id_seq', 1, false);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.users_id_seq', 4, true);


--
-- Name: agent_findings agent_findings_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_findings
    ADD CONSTRAINT agent_findings_pkey PRIMARY KEY (id);


--
-- Name: agent_runs agent_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_runs
    ADD CONSTRAINT agent_runs_pkey PRIMARY KEY (id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: claims claims_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_pkey PRIMARY KEY (id);


--
-- Name: documents documents_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (id);


--
-- Name: extracted_fields extracted_fields_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.extracted_fields
    ADD CONSTRAINT extracted_fields_pkey PRIMARY KEY (id);


--
-- Name: investigation_reports investigation_reports_claim_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.investigation_reports
    ADD CONSTRAINT investigation_reports_claim_id_key UNIQUE (claim_id);


--
-- Name: investigation_reports investigation_reports_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.investigation_reports
    ADD CONSTRAINT investigation_reports_pkey PRIMARY KEY (id);


--
-- Name: policies policies_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.policies
    ADD CONSTRAINT policies_pkey PRIMARY KEY (id);


--
-- Name: review_decisions review_decisions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.review_decisions
    ADD CONSTRAINT review_decisions_pkey PRIMARY KEY (id);


--
-- Name: risk_assessments risk_assessments_claim_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_claim_id_key UNIQUE (claim_id);


--
-- Name: risk_assessments risk_assessments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_agent_findings_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_agent_findings_id ON public.agent_findings USING btree (id);


--
-- Name: ix_agent_runs_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_agent_runs_id ON public.agent_runs USING btree (id);


--
-- Name: ix_audit_logs_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_audit_logs_id ON public.audit_logs USING btree (id);


--
-- Name: ix_claims_category; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_claims_category ON public.claims USING btree (category);


--
-- Name: ix_claims_claim_number; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_claims_claim_number ON public.claims USING btree (claim_number);


--
-- Name: ix_claims_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_claims_id ON public.claims USING btree (id);


--
-- Name: ix_claims_policy_number; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_claims_policy_number ON public.claims USING btree (policy_number);


--
-- Name: ix_claims_status; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_claims_status ON public.claims USING btree (status);


--
-- Name: ix_documents_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_documents_id ON public.documents USING btree (id);


--
-- Name: ix_extracted_fields_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_extracted_fields_id ON public.extracted_fields USING btree (id);


--
-- Name: ix_investigation_reports_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_investigation_reports_id ON public.investigation_reports USING btree (id);


--
-- Name: ix_policies_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_policies_id ON public.policies USING btree (id);


--
-- Name: ix_policies_policy_number; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_policies_policy_number ON public.policies USING btree (policy_number);


--
-- Name: ix_review_decisions_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_review_decisions_id ON public.review_decisions USING btree (id);


--
-- Name: ix_risk_assessments_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_risk_assessments_id ON public.risk_assessments USING btree (id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_users_id ON public.users USING btree (id);


--
-- Name: agent_findings agent_findings_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_findings
    ADD CONSTRAINT agent_findings_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: agent_runs agent_runs_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.agent_runs
    ADD CONSTRAINT agent_runs_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: audit_logs audit_logs_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: audit_logs audit_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: claims claims_created_by_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_created_by_id_fkey FOREIGN KEY (created_by_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: claims claims_policy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.claims
    ADD CONSTRAINT claims_policy_id_fkey FOREIGN KEY (policy_id) REFERENCES public.policies(id) ON DELETE SET NULL;


--
-- Name: documents documents_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: extracted_fields extracted_fields_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.extracted_fields
    ADD CONSTRAINT extracted_fields_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: extracted_fields extracted_fields_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.extracted_fields
    ADD CONSTRAINT extracted_fields_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.documents(id) ON DELETE CASCADE;


--
-- Name: investigation_reports investigation_reports_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.investigation_reports
    ADD CONSTRAINT investigation_reports_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: review_decisions review_decisions_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.review_decisions
    ADD CONSTRAINT review_decisions_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- Name: review_decisions review_decisions_officer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.review_decisions
    ADD CONSTRAINT review_decisions_officer_id_fkey FOREIGN KEY (officer_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: risk_assessments risk_assessments_claim_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.risk_assessments
    ADD CONSTRAINT risk_assessments_claim_id_fkey FOREIGN KEY (claim_id) REFERENCES public.claims(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict 6NbaFTUH5NcOrDlOL62SE6dQmKn9qKEv7A3D35sY4A7g16EKcfMmtzdClBnJcIX

