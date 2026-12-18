--
-- PostgreSQL database dump
--

\restrict XoVZn6RouLVs6eHIlquckwUEiMCBjzfkTiwrdXhOOsDh65d38qDYb6kwwMNOoz5

-- Dumped from database version 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)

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
-- Name: activity_logs; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.activity_logs (
    log_id bigint NOT NULL,
    event_type character varying(50) NOT NULL,
    user_id bigint,
    description text,
    process_id integer,
    thread_id character varying(100),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    metadata jsonb
);


ALTER TABLE public.activity_logs OWNER TO busflow_user;

--
-- Name: activity_logs_log_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.activity_logs ALTER COLUMN log_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.activity_logs_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: admins; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.admins (
    admin_id bigint NOT NULL,
    admin_name character varying(100) NOT NULL,
    pwd_hash text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    acc_status character varying(20) DEFAULT 'ACTIVE'::character varying NOT NULL,
    CONSTRAINT chk_admin_status CHECK (((acc_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'INACTIVE'::character varying])::text[])))
);


ALTER TABLE public.admins OWNER TO busflow_user;

--
-- Name: admins_admin_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.admins ALTER COLUMN admin_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.admins_admin_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: bookings; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.bookings (
    booking_id bigint NOT NULL,
    user_id bigint NOT NULL,
    bus_id bigint NOT NULL,
    seat_id bigint NOT NULL,
    journey_id bigint NOT NULL,
    booking_status character varying(20) DEFAULT 'CONFIRMED'::character varying NOT NULL,
    booking_time timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    cancel_time timestamp with time zone,
    CONSTRAINT chk_booking_cancellation CHECK (((((booking_status)::text = 'CONFIRMED'::text) AND (cancel_time IS NULL)) OR (((booking_status)::text = 'CANCELLED'::text) AND (cancel_time IS NOT NULL)))),
    CONSTRAINT chk_booking_status CHECK (((booking_status)::text = ANY ((ARRAY['CONFIRMED'::character varying, 'CANCELLED'::character varying])::text[])))
);


ALTER TABLE public.bookings OWNER TO busflow_user;

--
-- Name: bookings_booking_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.bookings ALTER COLUMN booking_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.bookings_booking_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: bus_operation_journeys; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.bus_operation_journeys (
    operation_id bigint NOT NULL,
    journey_id bigint NOT NULL,
    journey_role character varying(20) NOT NULL,
    CONSTRAINT chk_journey_role CHECK (((journey_role)::text = ANY ((ARRAY['SOURCE'::character varying, 'TARGET'::character varying])::text[])))
);


ALTER TABLE public.bus_operation_journeys OWNER TO busflow_user;

--
-- Name: bus_operations; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.bus_operations (
    operation_id bigint NOT NULL,
    operation_type character varying(20) NOT NULL,
    admin_id bigint NOT NULL,
    operation_status character varying(20) DEFAULT 'STARTED'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    completed_at timestamp with time zone,
    details jsonb,
    CONSTRAINT chk_operation_status CHECK (((operation_status)::text = ANY ((ARRAY['STARTED'::character varying, 'COMPLETED'::character varying, 'FAILED'::character varying])::text[]))),
    CONSTRAINT chk_operation_time CHECK (((completed_at IS NULL) OR (completed_at >= created_at))),
    CONSTRAINT chk_operation_type CHECK (((operation_type)::text = ANY ((ARRAY['ADD_BUS'::character varying, 'MERGE_JOURNEYS'::character varying])::text[])))
);


ALTER TABLE public.bus_operations OWNER TO busflow_user;

--
-- Name: bus_operations_operation_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.bus_operations ALTER COLUMN operation_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.bus_operations_operation_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: buses; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.buses (
    bus_id bigint NOT NULL,
    bus_no character varying(20) NOT NULL,
    capacity smallint NOT NULL,
    bus_status character varying(20) DEFAULT 'ACTIVE'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_bus_status CHECK (((bus_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'INACTIVE'::character varying, 'MAINTENANCE'::character varying])::text[]))),
    CONSTRAINT chk_capacity CHECK ((capacity > 0))
);


ALTER TABLE public.buses OWNER TO busflow_user;

--
-- Name: buses_bus_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.buses ALTER COLUMN bus_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.buses_bus_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: daily_bus_allocations; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.daily_bus_allocations (
    allocation_id bigint NOT NULL,
    travel_date date NOT NULL,
    batch_number integer NOT NULL,
    trigger_journey_id bigint NOT NULL,
    route_id bigint NOT NULL,
    buses_added integer NOT NULL,
    load_factor_before numeric(5,4) NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_allocation_load_factor CHECK (((load_factor_before >= (0)::numeric) AND (load_factor_before <= (1)::numeric))),
    CONSTRAINT chk_buses_added CHECK ((buses_added > 0))
);


ALTER TABLE public.daily_bus_allocations OWNER TO busflow_user;

--
-- Name: daily_bus_allocations_allocation_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.daily_bus_allocations ALTER COLUMN allocation_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.daily_bus_allocations_allocation_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: journeys; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.journeys (
    journey_id bigint NOT NULL,
    bus_id bigint NOT NULL,
    route_id bigint NOT NULL,
    dept_time timestamp with time zone NOT NULL,
    arrival_time timestamp with time zone NOT NULL,
    status character varying(30) DEFAULT 'SCHEDULED'::character varying NOT NULL,
    merged_into_journey_id bigint,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_journey_status CHECK (((status)::text = ANY ((ARRAY['SCHEDULED'::character varying, 'ALTERATION_IN_PROGRESS'::character varying, 'COMPLETED'::character varying, 'CANCELLED'::character varying, 'MERGED'::character varying])::text[]))),
    CONSTRAINT chk_merge_reference CHECK (((((status)::text = 'MERGED'::text) AND (merged_into_journey_id IS NOT NULL)) OR (((status)::text <> 'MERGED'::text) AND (merged_into_journey_id IS NULL)))),
    CONSTRAINT chk_timing CHECK ((arrival_time > dept_time))
);


ALTER TABLE public.journeys OWNER TO busflow_user;

--
-- Name: journeys_journey_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.journeys ALTER COLUMN journey_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.journeys_journey_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: routes; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.routes (
    route_id bigint NOT NULL,
    source character varying(100) NOT NULL,
    destination character varying(100) NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_route_location CHECK ((lower((source)::text) <> lower((destination)::text)))
);


ALTER TABLE public.routes OWNER TO busflow_user;

--
-- Name: routes_route_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.routes ALTER COLUMN route_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.routes_route_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: seat_holds; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.seat_holds (
    hold_id bigint NOT NULL,
    user_id bigint NOT NULL,
    bus_id bigint NOT NULL,
    journey_id bigint NOT NULL,
    seat_id bigint NOT NULL,
    held_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    expire_at timestamp with time zone NOT NULL,
    hold_status character varying(20) DEFAULT 'ACTIVE'::character varying NOT NULL,
    CONSTRAINT chk_hold_status CHECK (((hold_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'CONVERTED'::character varying, 'EXPIRED'::character varying, 'RELEASED'::character varying])::text[]))),
    CONSTRAINT chk_time_held CHECK ((expire_at > held_at))
);


ALTER TABLE public.seat_holds OWNER TO busflow_user;

--
-- Name: seat_holds_hold_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.seat_holds ALTER COLUMN hold_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.seat_holds_hold_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: seats; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.seats (
    seat_id bigint NOT NULL,
    bus_id bigint NOT NULL,
    seat_status character varying(20) DEFAULT 'ACTIVE'::character varying NOT NULL,
    seat_number character varying(10) NOT NULL,
    seat_type character varying(20) DEFAULT 'REGULAR'::character varying NOT NULL,
    CONSTRAINT chk_seat_status CHECK (((seat_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'OUT_OF_SERVICE'::character varying])::text[]))),
    CONSTRAINT chk_seat_type CHECK (((seat_type)::text = ANY ((ARRAY['WINDOW'::character varying, 'AISLE'::character varying, 'MIDDLE'::character varying, 'REGULAR'::character varying])::text[])))
);


ALTER TABLE public.seats OWNER TO busflow_user;

--
-- Name: seats_seat_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.seats ALTER COLUMN seat_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.seats_seat_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: system_config; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.system_config (
    config_id smallint DEFAULT 1 NOT NULL,
    initial_bus_count integer DEFAULT 10 NOT NULL,
    additional_bus_count integer DEFAULT 2 NOT NULL,
    maximum_bus_count integer DEFAULT 100 NOT NULL,
    maximum_load_factor numeric(4,3) DEFAULT 0.800 NOT NULL,
    minimum_load_factor numeric(4,3) DEFAULT 0.200 NOT NULL,
    seat_hold_duration_minutes integer DEFAULT 5 NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_bus_limits CHECK (((initial_bus_count > 0) AND (additional_bus_count > 0) AND (maximum_bus_count >= initial_bus_count))),
    CONSTRAINT chk_hold_duration CHECK ((seat_hold_duration_minutes > 0)),
    CONSTRAINT chk_load_factor CHECK (((maximum_load_factor > minimum_load_factor) AND (maximum_load_factor <= (1)::numeric) AND (minimum_load_factor >= (0)::numeric))),
    CONSTRAINT chk_single_config CHECK ((config_id = 1))
);


ALTER TABLE public.system_config OWNER TO busflow_user;

--
-- Name: users; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.users (
    user_id bigint NOT NULL,
    user_name character varying(100) NOT NULL,
    email character varying(150) NOT NULL,
    pwd_hash text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    acc_status character varying(20) DEFAULT 'ACTIVE'::character varying NOT NULL,
    CONSTRAINT chk_user_status CHECK (((acc_status)::text = ANY ((ARRAY['ACTIVE'::character varying, 'INACTIVE'::character varying, 'BLOCKED'::character varying])::text[])))
);


ALTER TABLE public.users OWNER TO busflow_user;

--
-- Name: users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.users ALTER COLUMN user_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_user_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: visitor_sessions; Type: TABLE; Schema: public; Owner: busflow_user
--

CREATE TABLE public.visitor_sessions (
    visitor_id bigint NOT NULL,
    session_id character varying(150) NOT NULL,
    first_seen timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    last_seen timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    visit_count integer DEFAULT 1 NOT NULL,
    CONSTRAINT chk_visit_count CHECK ((visit_count > 0)),
    CONSTRAINT chk_visitor_time CHECK ((last_seen >= first_seen))
);


ALTER TABLE public.visitor_sessions OWNER TO busflow_user;

--
-- Name: visitor_sessions_visitor_id_seq; Type: SEQUENCE; Schema: public; Owner: busflow_user
--

ALTER TABLE public.visitor_sessions ALTER COLUMN visitor_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.visitor_sessions_visitor_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Data for Name: activity_logs; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.activity_logs (log_id, event_type, user_id, description, process_id, thread_id, created_at, metadata) FROM stdin;
\.


--
-- Data for Name: admins; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.admins (admin_id, admin_name, pwd_hash, created_at, acc_status) FROM stdin;
1	busflow_admin	scrypt:32768:8:1$hlA58PfZlvzX9Kr5$5f86c6c6850833e53e22da5c0a6b2a89701ae8cd8c4eb0a19b295c33cede8981ce9246e554340cf3fd78cfaf7bb74a4c73834458e907775b1ca10de19afe19ef	2026-12-17 13:05:25.122933+05:30	ACTIVE
\.


--
-- Data for Name: bookings; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.bookings (booking_id, user_id, bus_id, seat_id, journey_id, booking_status, booking_time, cancel_time) FROM stdin;
1	1	1	1	1	CANCELLED	2026-12-16 16:53:43.703699+05:30	2026-12-16 16:54:05.419112+05:30
17	2	2	32	2	CONFIRMED	2026-12-17 17:31:52.483281+05:30	\N
18	2	2	42	2	CONFIRMED	2026-12-17 17:31:52.483281+05:30	\N
19	1	12	453	6	CONFIRMED	2026-12-18 12:14:20.705+05:30	\N
2	1	12	441	6	CONFIRMED	2026-12-16 16:53:43.703699+05:30	\N
15	2	12	442	6	CONFIRMED	2026-12-17 12:22:24.734579+05:30	\N
16	2	12	443	6	CONFIRMED	2026-12-17 12:22:24.734579+05:30	\N
\.


--
-- Data for Name: bus_operation_journeys; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.bus_operation_journeys (operation_id, journey_id, journey_role) FROM stdin;
6	5	SOURCE
6	1	TARGET
7	1	SOURCE
7	6	TARGET
\.


--
-- Data for Name: bus_operations; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.bus_operations (operation_id, operation_type, admin_id, operation_status, created_at, completed_at, details) FROM stdin;
5	MERGE_JOURNEYS	1	COMPLETED	2026-12-17 15:59:21.651913+05:30	2026-12-17 15:59:21.663327+05:30	{"booking_transfers": [], "source_journey_id": 5, "target_journey_id": 1, "transferred_bookings": 0}
6	MERGE_JOURNEYS	1	COMPLETED	2026-12-17 16:14:02.195017+05:30	2026-12-17 16:14:02.207458+05:30	{"bus_status": "INACTIVE", "deactivated_bus": "BUS-011", "booking_transfers": [], "source_journey_id": 5, "target_journey_id": 1, "transferred_bookings": 0}
7	MERGE_JOURNEYS	1	COMPLETED	2026-12-18 14:56:59.466862+05:30	2026-12-18 14:56:59.477478+05:30	{"bus_status": "ACTIVE", "deactivated_bus": null, "booking_transfers": [{"user_id": 1, "booking_id": 2, "new_bus_id": 12, "old_bus_id": 1, "new_seat_id": 441, "old_seat_id": 11, "new_journey_id": 6, "old_journey_id": 1}, {"user_id": 2, "booking_id": 15, "new_bus_id": 12, "old_bus_id": 1, "new_seat_id": 442, "old_seat_id": 101, "new_journey_id": 6, "old_journey_id": 1}, {"user_id": 2, "booking_id": 16, "new_bus_id": 12, "old_bus_id": 1, "new_seat_id": 443, "old_seat_id": 111, "new_journey_id": 6, "old_journey_id": 1}], "source_journey_id": 1, "target_journey_id": 6, "transferred_bookings": 3}
\.


--
-- Data for Name: buses; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.buses (bus_id, bus_no, capacity, bus_status, created_at) FROM stdin;
1	BUS-001	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
2	BUS-002	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
3	BUS-003	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
4	BUS-004	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
5	BUS-005	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
6	BUS-006	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
7	BUS-007	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
8	BUS-008	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
9	BUS-009	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
10	BUS-010	40	ACTIVE	2026-12-10 15:10:16.641846+05:30
12	BUS-012	40	ACTIVE	2026-12-17 12:22:24.734579+05:30
11	BUS-011	40	INACTIVE	2026-12-17 12:22:24.734579+05:30
\.


--
-- Data for Name: daily_bus_allocations; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.daily_bus_allocations (allocation_id, travel_date, batch_number, trigger_journey_id, route_id, buses_added, load_factor_before, created_at) FROM stdin;
1	2026-12-20	1	1	1	2	0.0250	2026-12-17 12:22:24.734579+05:30
\.


--
-- Data for Name: journeys; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.journeys (journey_id, bus_id, route_id, dept_time, arrival_time, status, merged_into_journey_id, created_at) FROM stdin;
2	2	2	2026-12-20 09:00:00+05:30	2026-12-20 16:00:00+05:30	SCHEDULED	\N	2026-12-16 10:43:33.755914+05:30
3	3	3	2026-12-20 10:00:00+05:30	2026-12-20 17:00:00+05:30	SCHEDULED	\N	2026-12-16 10:43:44.248089+05:30
4	1	1	2026-12-21 08:00:00+05:30	2026-12-21 14:00:00+05:30	SCHEDULED	\N	2026-12-16 10:43:52.66827+05:30
5	11	1	2026-12-20 08:00:00+05:30	2026-12-20 14:00:00+05:30	MERGED	1	2026-12-17 12:22:24.734579+05:30
1	1	1	2026-12-20 08:00:00+05:30	2026-12-20 14:00:00+05:30	MERGED	6	2026-12-16 10:43:10.739192+05:30
6	12	1	2026-12-20 08:00:00+05:30	2026-12-20 14:00:00+05:30	SCHEDULED	\N	2026-12-17 12:22:24.734579+05:30
\.


--
-- Data for Name: routes; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.routes (route_id, source, destination, created_at) FROM stdin;
1	Chennai	Bangalore	2026-12-16 10:34:43.859174+05:30
2	Chennai	Coimbatore	2026-12-16 10:34:56.149079+05:30
3	Bangalore	Hyderabad	2026-12-16 10:35:01.652866+05:30
\.


--
-- Data for Name: seat_holds; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.seat_holds (hold_id, user_id, bus_id, journey_id, seat_id, held_at, expire_at, hold_status) FROM stdin;
1	1	1	1	1	2026-12-16 15:46:54.854333+05:30	2026-12-16 15:51:54.854333+05:30	EXPIRED
2	1	1	1	11	2026-12-16 15:46:54.854333+05:30	2026-12-16 15:51:54.854333+05:30	EXPIRED
3	1	1	1	1	2026-12-16 15:54:23.816064+05:30	2026-12-16 15:59:23.816064+05:30	EXPIRED
4	1	1	1	11	2026-12-16 15:54:23.816064+05:30	2026-12-16 15:59:23.816064+05:30	EXPIRED
5	1	1	1	1	2026-12-16 16:50:19.403868+05:30	2026-12-16 16:55:19.403868+05:30	CONVERTED
6	1	1	1	11	2026-12-16 16:50:19.403868+05:30	2026-12-16 16:55:19.403868+05:30	CONVERTED
7	2	1	1	101	2026-12-17 12:16:19.072245+05:30	2026-12-17 12:21:19.072245+05:30	EXPIRED
8	2	1	1	111	2026-12-17 12:16:19.072245+05:30	2026-12-17 12:21:19.072245+05:30	EXPIRED
9	2	1	1	101	2026-12-17 12:22:13.108849+05:30	2026-12-17 12:27:13.108849+05:30	CONVERTED
10	2	1	1	111	2026-12-17 12:22:13.108849+05:30	2026-12-17 12:27:13.108849+05:30	CONVERTED
12	2	2	2	12	2026-12-17 16:47:06.729227+05:30	2026-12-17 16:52:06.729227+05:30	EXPIRED
15	2	2	2	12	2026-12-17 17:08:13.772698+05:30	2026-12-17 17:13:13.772698+05:30	ACTIVE
14	1	2	2	32	2026-12-17 17:08:03.429286+05:30	2026-12-17 17:13:03.429286+05:30	EXPIRED
16	2	2	2	32	2026-12-17 17:31:18.97064+05:30	2026-12-17 17:36:18.97064+05:30	CONVERTED
17	2	2	2	42	2026-12-17 17:31:18.97064+05:30	2026-12-17 17:36:18.97064+05:30	CONVERTED
11	1	2	2	2	2026-12-17 16:46:39.076267+05:30	2026-12-17 16:51:39.076267+05:30	EXPIRED
13	1	2	2	22	2026-12-17 16:47:52.303237+05:30	2026-12-17 16:52:52.303237+05:30	EXPIRED
19	1	2	2	22	2026-12-18 10:43:47.649967+05:30	2026-12-18 10:48:47.649967+05:30	ACTIVE
18	2	2	2	2	2026-12-18 10:43:08.126853+05:30	2026-12-18 10:48:08.126853+05:30	EXPIRED
21	2	2	2	102	2026-12-18 10:57:47.905703+05:30	2026-12-18 11:02:47.905703+05:30	ACTIVE
22	1	2	2	92	2026-12-18 10:57:47.904527+05:30	2026-12-18 11:02:47.904527+05:30	ACTIVE
23	1	2	2	112	2026-12-18 10:57:47.90633+05:30	2026-12-18 11:02:47.90633+05:30	ACTIVE
20	2	2	2	2	2026-12-18 10:57:47.902156+05:30	2026-12-18 11:02:47.902156+05:30	EXPIRED
24	1	2	2	2	2026-12-18 11:52:46.440187+05:30	2026-12-18 11:57:46.440187+05:30	ACTIVE
25	1	12	6	453	2026-12-18 12:14:16.646322+05:30	2026-12-18 12:19:16.646322+05:30	CONVERTED
26	1	2	2	122	2026-12-18 14:44:32.256746+05:30	2026-12-18 14:49:32.256746+05:30	EXPIRED
27	1	2	2	132	2026-12-18 14:44:32.256746+05:30	2026-12-18 14:49:32.256746+05:30	EXPIRED
29	1	2	2	122	2026-12-18 14:52:06.584861+05:30	2026-12-18 14:57:06.584861+05:30	ACTIVE
30	1	2	2	132	2026-12-18 14:52:06.584861+05:30	2026-12-18 14:57:06.584861+05:30	ACTIVE
28	2	2	2	142	2026-12-18 14:46:07.579257+05:30	2026-12-18 14:51:07.579257+05:30	EXPIRED
31	2	2	2	142	2026-12-18 14:52:14.489423+05:30	2026-12-18 14:57:14.489423+05:30	ACTIVE
\.


--
-- Data for Name: seats; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.seats (seat_id, bus_id, seat_status, seat_number, seat_type) FROM stdin;
1	1	ACTIVE	1	REGULAR
2	2	ACTIVE	1	REGULAR
3	3	ACTIVE	1	REGULAR
4	4	ACTIVE	1	REGULAR
5	5	ACTIVE	1	REGULAR
6	6	ACTIVE	1	REGULAR
7	7	ACTIVE	1	REGULAR
8	8	ACTIVE	1	REGULAR
9	9	ACTIVE	1	REGULAR
10	10	ACTIVE	1	REGULAR
11	1	ACTIVE	2	REGULAR
12	2	ACTIVE	2	REGULAR
13	3	ACTIVE	2	REGULAR
14	4	ACTIVE	2	REGULAR
15	5	ACTIVE	2	REGULAR
16	6	ACTIVE	2	REGULAR
17	7	ACTIVE	2	REGULAR
18	8	ACTIVE	2	REGULAR
19	9	ACTIVE	2	REGULAR
20	10	ACTIVE	2	REGULAR
21	1	ACTIVE	3	REGULAR
22	2	ACTIVE	3	REGULAR
23	3	ACTIVE	3	REGULAR
24	4	ACTIVE	3	REGULAR
25	5	ACTIVE	3	REGULAR
26	6	ACTIVE	3	REGULAR
27	7	ACTIVE	3	REGULAR
28	8	ACTIVE	3	REGULAR
29	9	ACTIVE	3	REGULAR
30	10	ACTIVE	3	REGULAR
31	1	ACTIVE	4	REGULAR
32	2	ACTIVE	4	REGULAR
33	3	ACTIVE	4	REGULAR
34	4	ACTIVE	4	REGULAR
35	5	ACTIVE	4	REGULAR
36	6	ACTIVE	4	REGULAR
37	7	ACTIVE	4	REGULAR
38	8	ACTIVE	4	REGULAR
39	9	ACTIVE	4	REGULAR
40	10	ACTIVE	4	REGULAR
41	1	ACTIVE	5	REGULAR
42	2	ACTIVE	5	REGULAR
43	3	ACTIVE	5	REGULAR
44	4	ACTIVE	5	REGULAR
45	5	ACTIVE	5	REGULAR
46	6	ACTIVE	5	REGULAR
47	7	ACTIVE	5	REGULAR
48	8	ACTIVE	5	REGULAR
49	9	ACTIVE	5	REGULAR
50	10	ACTIVE	5	REGULAR
51	1	ACTIVE	6	REGULAR
52	2	ACTIVE	6	REGULAR
53	3	ACTIVE	6	REGULAR
54	4	ACTIVE	6	REGULAR
55	5	ACTIVE	6	REGULAR
56	6	ACTIVE	6	REGULAR
57	7	ACTIVE	6	REGULAR
58	8	ACTIVE	6	REGULAR
59	9	ACTIVE	6	REGULAR
60	10	ACTIVE	6	REGULAR
61	1	ACTIVE	7	REGULAR
62	2	ACTIVE	7	REGULAR
63	3	ACTIVE	7	REGULAR
64	4	ACTIVE	7	REGULAR
65	5	ACTIVE	7	REGULAR
66	6	ACTIVE	7	REGULAR
67	7	ACTIVE	7	REGULAR
68	8	ACTIVE	7	REGULAR
69	9	ACTIVE	7	REGULAR
70	10	ACTIVE	7	REGULAR
71	1	ACTIVE	8	REGULAR
72	2	ACTIVE	8	REGULAR
73	3	ACTIVE	8	REGULAR
74	4	ACTIVE	8	REGULAR
75	5	ACTIVE	8	REGULAR
76	6	ACTIVE	8	REGULAR
77	7	ACTIVE	8	REGULAR
78	8	ACTIVE	8	REGULAR
79	9	ACTIVE	8	REGULAR
80	10	ACTIVE	8	REGULAR
81	1	ACTIVE	9	REGULAR
82	2	ACTIVE	9	REGULAR
83	3	ACTIVE	9	REGULAR
84	4	ACTIVE	9	REGULAR
85	5	ACTIVE	9	REGULAR
86	6	ACTIVE	9	REGULAR
87	7	ACTIVE	9	REGULAR
88	8	ACTIVE	9	REGULAR
89	9	ACTIVE	9	REGULAR
90	10	ACTIVE	9	REGULAR
91	1	ACTIVE	10	REGULAR
92	2	ACTIVE	10	REGULAR
93	3	ACTIVE	10	REGULAR
94	4	ACTIVE	10	REGULAR
95	5	ACTIVE	10	REGULAR
96	6	ACTIVE	10	REGULAR
97	7	ACTIVE	10	REGULAR
98	8	ACTIVE	10	REGULAR
99	9	ACTIVE	10	REGULAR
100	10	ACTIVE	10	REGULAR
101	1	ACTIVE	11	REGULAR
102	2	ACTIVE	11	REGULAR
103	3	ACTIVE	11	REGULAR
104	4	ACTIVE	11	REGULAR
105	5	ACTIVE	11	REGULAR
106	6	ACTIVE	11	REGULAR
107	7	ACTIVE	11	REGULAR
108	8	ACTIVE	11	REGULAR
109	9	ACTIVE	11	REGULAR
110	10	ACTIVE	11	REGULAR
111	1	ACTIVE	12	REGULAR
112	2	ACTIVE	12	REGULAR
113	3	ACTIVE	12	REGULAR
114	4	ACTIVE	12	REGULAR
115	5	ACTIVE	12	REGULAR
116	6	ACTIVE	12	REGULAR
117	7	ACTIVE	12	REGULAR
118	8	ACTIVE	12	REGULAR
119	9	ACTIVE	12	REGULAR
120	10	ACTIVE	12	REGULAR
121	1	ACTIVE	13	REGULAR
122	2	ACTIVE	13	REGULAR
123	3	ACTIVE	13	REGULAR
124	4	ACTIVE	13	REGULAR
125	5	ACTIVE	13	REGULAR
126	6	ACTIVE	13	REGULAR
127	7	ACTIVE	13	REGULAR
128	8	ACTIVE	13	REGULAR
129	9	ACTIVE	13	REGULAR
130	10	ACTIVE	13	REGULAR
131	1	ACTIVE	14	REGULAR
132	2	ACTIVE	14	REGULAR
133	3	ACTIVE	14	REGULAR
134	4	ACTIVE	14	REGULAR
135	5	ACTIVE	14	REGULAR
136	6	ACTIVE	14	REGULAR
137	7	ACTIVE	14	REGULAR
138	8	ACTIVE	14	REGULAR
139	9	ACTIVE	14	REGULAR
140	10	ACTIVE	14	REGULAR
141	1	ACTIVE	15	REGULAR
142	2	ACTIVE	15	REGULAR
143	3	ACTIVE	15	REGULAR
144	4	ACTIVE	15	REGULAR
145	5	ACTIVE	15	REGULAR
146	6	ACTIVE	15	REGULAR
147	7	ACTIVE	15	REGULAR
148	8	ACTIVE	15	REGULAR
149	9	ACTIVE	15	REGULAR
150	10	ACTIVE	15	REGULAR
151	1	ACTIVE	16	REGULAR
152	2	ACTIVE	16	REGULAR
153	3	ACTIVE	16	REGULAR
154	4	ACTIVE	16	REGULAR
155	5	ACTIVE	16	REGULAR
156	6	ACTIVE	16	REGULAR
157	7	ACTIVE	16	REGULAR
158	8	ACTIVE	16	REGULAR
159	9	ACTIVE	16	REGULAR
160	10	ACTIVE	16	REGULAR
161	1	ACTIVE	17	REGULAR
162	2	ACTIVE	17	REGULAR
163	3	ACTIVE	17	REGULAR
164	4	ACTIVE	17	REGULAR
165	5	ACTIVE	17	REGULAR
166	6	ACTIVE	17	REGULAR
167	7	ACTIVE	17	REGULAR
168	8	ACTIVE	17	REGULAR
169	9	ACTIVE	17	REGULAR
170	10	ACTIVE	17	REGULAR
171	1	ACTIVE	18	REGULAR
172	2	ACTIVE	18	REGULAR
173	3	ACTIVE	18	REGULAR
174	4	ACTIVE	18	REGULAR
175	5	ACTIVE	18	REGULAR
176	6	ACTIVE	18	REGULAR
177	7	ACTIVE	18	REGULAR
178	8	ACTIVE	18	REGULAR
179	9	ACTIVE	18	REGULAR
180	10	ACTIVE	18	REGULAR
181	1	ACTIVE	19	REGULAR
182	2	ACTIVE	19	REGULAR
183	3	ACTIVE	19	REGULAR
184	4	ACTIVE	19	REGULAR
185	5	ACTIVE	19	REGULAR
186	6	ACTIVE	19	REGULAR
187	7	ACTIVE	19	REGULAR
188	8	ACTIVE	19	REGULAR
189	9	ACTIVE	19	REGULAR
190	10	ACTIVE	19	REGULAR
191	1	ACTIVE	20	REGULAR
192	2	ACTIVE	20	REGULAR
193	3	ACTIVE	20	REGULAR
194	4	ACTIVE	20	REGULAR
195	5	ACTIVE	20	REGULAR
196	6	ACTIVE	20	REGULAR
197	7	ACTIVE	20	REGULAR
198	8	ACTIVE	20	REGULAR
199	9	ACTIVE	20	REGULAR
200	10	ACTIVE	20	REGULAR
201	1	ACTIVE	21	REGULAR
202	2	ACTIVE	21	REGULAR
203	3	ACTIVE	21	REGULAR
204	4	ACTIVE	21	REGULAR
205	5	ACTIVE	21	REGULAR
206	6	ACTIVE	21	REGULAR
207	7	ACTIVE	21	REGULAR
208	8	ACTIVE	21	REGULAR
209	9	ACTIVE	21	REGULAR
210	10	ACTIVE	21	REGULAR
211	1	ACTIVE	22	REGULAR
212	2	ACTIVE	22	REGULAR
213	3	ACTIVE	22	REGULAR
214	4	ACTIVE	22	REGULAR
215	5	ACTIVE	22	REGULAR
216	6	ACTIVE	22	REGULAR
217	7	ACTIVE	22	REGULAR
218	8	ACTIVE	22	REGULAR
219	9	ACTIVE	22	REGULAR
220	10	ACTIVE	22	REGULAR
221	1	ACTIVE	23	REGULAR
222	2	ACTIVE	23	REGULAR
223	3	ACTIVE	23	REGULAR
224	4	ACTIVE	23	REGULAR
225	5	ACTIVE	23	REGULAR
226	6	ACTIVE	23	REGULAR
227	7	ACTIVE	23	REGULAR
228	8	ACTIVE	23	REGULAR
229	9	ACTIVE	23	REGULAR
230	10	ACTIVE	23	REGULAR
231	1	ACTIVE	24	REGULAR
232	2	ACTIVE	24	REGULAR
233	3	ACTIVE	24	REGULAR
234	4	ACTIVE	24	REGULAR
235	5	ACTIVE	24	REGULAR
236	6	ACTIVE	24	REGULAR
237	7	ACTIVE	24	REGULAR
238	8	ACTIVE	24	REGULAR
239	9	ACTIVE	24	REGULAR
240	10	ACTIVE	24	REGULAR
241	1	ACTIVE	25	REGULAR
242	2	ACTIVE	25	REGULAR
243	3	ACTIVE	25	REGULAR
244	4	ACTIVE	25	REGULAR
245	5	ACTIVE	25	REGULAR
246	6	ACTIVE	25	REGULAR
247	7	ACTIVE	25	REGULAR
248	8	ACTIVE	25	REGULAR
249	9	ACTIVE	25	REGULAR
250	10	ACTIVE	25	REGULAR
251	1	ACTIVE	26	REGULAR
252	2	ACTIVE	26	REGULAR
253	3	ACTIVE	26	REGULAR
254	4	ACTIVE	26	REGULAR
255	5	ACTIVE	26	REGULAR
256	6	ACTIVE	26	REGULAR
257	7	ACTIVE	26	REGULAR
258	8	ACTIVE	26	REGULAR
259	9	ACTIVE	26	REGULAR
260	10	ACTIVE	26	REGULAR
261	1	ACTIVE	27	REGULAR
262	2	ACTIVE	27	REGULAR
263	3	ACTIVE	27	REGULAR
264	4	ACTIVE	27	REGULAR
265	5	ACTIVE	27	REGULAR
266	6	ACTIVE	27	REGULAR
267	7	ACTIVE	27	REGULAR
268	8	ACTIVE	27	REGULAR
269	9	ACTIVE	27	REGULAR
270	10	ACTIVE	27	REGULAR
271	1	ACTIVE	28	REGULAR
272	2	ACTIVE	28	REGULAR
273	3	ACTIVE	28	REGULAR
274	4	ACTIVE	28	REGULAR
275	5	ACTIVE	28	REGULAR
276	6	ACTIVE	28	REGULAR
277	7	ACTIVE	28	REGULAR
278	8	ACTIVE	28	REGULAR
279	9	ACTIVE	28	REGULAR
280	10	ACTIVE	28	REGULAR
281	1	ACTIVE	29	REGULAR
282	2	ACTIVE	29	REGULAR
283	3	ACTIVE	29	REGULAR
284	4	ACTIVE	29	REGULAR
285	5	ACTIVE	29	REGULAR
286	6	ACTIVE	29	REGULAR
287	7	ACTIVE	29	REGULAR
288	8	ACTIVE	29	REGULAR
289	9	ACTIVE	29	REGULAR
290	10	ACTIVE	29	REGULAR
291	1	ACTIVE	30	REGULAR
292	2	ACTIVE	30	REGULAR
293	3	ACTIVE	30	REGULAR
294	4	ACTIVE	30	REGULAR
295	5	ACTIVE	30	REGULAR
296	6	ACTIVE	30	REGULAR
297	7	ACTIVE	30	REGULAR
298	8	ACTIVE	30	REGULAR
299	9	ACTIVE	30	REGULAR
300	10	ACTIVE	30	REGULAR
301	1	ACTIVE	31	REGULAR
302	2	ACTIVE	31	REGULAR
303	3	ACTIVE	31	REGULAR
304	4	ACTIVE	31	REGULAR
305	5	ACTIVE	31	REGULAR
306	6	ACTIVE	31	REGULAR
307	7	ACTIVE	31	REGULAR
308	8	ACTIVE	31	REGULAR
309	9	ACTIVE	31	REGULAR
310	10	ACTIVE	31	REGULAR
311	1	ACTIVE	32	REGULAR
312	2	ACTIVE	32	REGULAR
313	3	ACTIVE	32	REGULAR
314	4	ACTIVE	32	REGULAR
315	5	ACTIVE	32	REGULAR
316	6	ACTIVE	32	REGULAR
317	7	ACTIVE	32	REGULAR
318	8	ACTIVE	32	REGULAR
319	9	ACTIVE	32	REGULAR
320	10	ACTIVE	32	REGULAR
321	1	ACTIVE	33	REGULAR
322	2	ACTIVE	33	REGULAR
323	3	ACTIVE	33	REGULAR
324	4	ACTIVE	33	REGULAR
325	5	ACTIVE	33	REGULAR
326	6	ACTIVE	33	REGULAR
327	7	ACTIVE	33	REGULAR
328	8	ACTIVE	33	REGULAR
329	9	ACTIVE	33	REGULAR
330	10	ACTIVE	33	REGULAR
331	1	ACTIVE	34	REGULAR
332	2	ACTIVE	34	REGULAR
333	3	ACTIVE	34	REGULAR
334	4	ACTIVE	34	REGULAR
335	5	ACTIVE	34	REGULAR
336	6	ACTIVE	34	REGULAR
337	7	ACTIVE	34	REGULAR
338	8	ACTIVE	34	REGULAR
339	9	ACTIVE	34	REGULAR
340	10	ACTIVE	34	REGULAR
341	1	ACTIVE	35	REGULAR
342	2	ACTIVE	35	REGULAR
343	3	ACTIVE	35	REGULAR
344	4	ACTIVE	35	REGULAR
345	5	ACTIVE	35	REGULAR
346	6	ACTIVE	35	REGULAR
347	7	ACTIVE	35	REGULAR
348	8	ACTIVE	35	REGULAR
349	9	ACTIVE	35	REGULAR
350	10	ACTIVE	35	REGULAR
351	1	ACTIVE	36	REGULAR
352	2	ACTIVE	36	REGULAR
353	3	ACTIVE	36	REGULAR
354	4	ACTIVE	36	REGULAR
355	5	ACTIVE	36	REGULAR
356	6	ACTIVE	36	REGULAR
357	7	ACTIVE	36	REGULAR
358	8	ACTIVE	36	REGULAR
359	9	ACTIVE	36	REGULAR
360	10	ACTIVE	36	REGULAR
361	1	ACTIVE	37	REGULAR
362	2	ACTIVE	37	REGULAR
363	3	ACTIVE	37	REGULAR
364	4	ACTIVE	37	REGULAR
365	5	ACTIVE	37	REGULAR
366	6	ACTIVE	37	REGULAR
367	7	ACTIVE	37	REGULAR
368	8	ACTIVE	37	REGULAR
369	9	ACTIVE	37	REGULAR
370	10	ACTIVE	37	REGULAR
371	1	ACTIVE	38	REGULAR
372	2	ACTIVE	38	REGULAR
373	3	ACTIVE	38	REGULAR
374	4	ACTIVE	38	REGULAR
375	5	ACTIVE	38	REGULAR
376	6	ACTIVE	38	REGULAR
377	7	ACTIVE	38	REGULAR
378	8	ACTIVE	38	REGULAR
379	9	ACTIVE	38	REGULAR
380	10	ACTIVE	38	REGULAR
381	1	ACTIVE	39	REGULAR
382	2	ACTIVE	39	REGULAR
383	3	ACTIVE	39	REGULAR
384	4	ACTIVE	39	REGULAR
385	5	ACTIVE	39	REGULAR
386	6	ACTIVE	39	REGULAR
387	7	ACTIVE	39	REGULAR
388	8	ACTIVE	39	REGULAR
389	9	ACTIVE	39	REGULAR
390	10	ACTIVE	39	REGULAR
391	1	ACTIVE	40	REGULAR
392	2	ACTIVE	40	REGULAR
393	3	ACTIVE	40	REGULAR
394	4	ACTIVE	40	REGULAR
395	5	ACTIVE	40	REGULAR
396	6	ACTIVE	40	REGULAR
397	7	ACTIVE	40	REGULAR
398	8	ACTIVE	40	REGULAR
399	9	ACTIVE	40	REGULAR
400	10	ACTIVE	40	REGULAR
401	11	ACTIVE	1	REGULAR
402	11	ACTIVE	2	REGULAR
403	11	ACTIVE	3	REGULAR
404	11	ACTIVE	4	REGULAR
405	11	ACTIVE	5	REGULAR
406	11	ACTIVE	6	REGULAR
407	11	ACTIVE	7	REGULAR
408	11	ACTIVE	8	REGULAR
409	11	ACTIVE	9	REGULAR
410	11	ACTIVE	10	REGULAR
411	11	ACTIVE	11	REGULAR
412	11	ACTIVE	12	REGULAR
413	11	ACTIVE	13	REGULAR
414	11	ACTIVE	14	REGULAR
415	11	ACTIVE	15	REGULAR
416	11	ACTIVE	16	REGULAR
417	11	ACTIVE	17	REGULAR
418	11	ACTIVE	18	REGULAR
419	11	ACTIVE	19	REGULAR
420	11	ACTIVE	20	REGULAR
421	11	ACTIVE	21	REGULAR
422	11	ACTIVE	22	REGULAR
423	11	ACTIVE	23	REGULAR
424	11	ACTIVE	24	REGULAR
425	11	ACTIVE	25	REGULAR
426	11	ACTIVE	26	REGULAR
427	11	ACTIVE	27	REGULAR
428	11	ACTIVE	28	REGULAR
429	11	ACTIVE	29	REGULAR
430	11	ACTIVE	30	REGULAR
431	11	ACTIVE	31	REGULAR
432	11	ACTIVE	32	REGULAR
433	11	ACTIVE	33	REGULAR
434	11	ACTIVE	34	REGULAR
435	11	ACTIVE	35	REGULAR
436	11	ACTIVE	36	REGULAR
437	11	ACTIVE	37	REGULAR
438	11	ACTIVE	38	REGULAR
439	11	ACTIVE	39	REGULAR
440	11	ACTIVE	40	REGULAR
441	12	ACTIVE	1	REGULAR
442	12	ACTIVE	2	REGULAR
443	12	ACTIVE	3	REGULAR
444	12	ACTIVE	4	REGULAR
445	12	ACTIVE	5	REGULAR
446	12	ACTIVE	6	REGULAR
447	12	ACTIVE	7	REGULAR
448	12	ACTIVE	8	REGULAR
449	12	ACTIVE	9	REGULAR
450	12	ACTIVE	10	REGULAR
451	12	ACTIVE	11	REGULAR
452	12	ACTIVE	12	REGULAR
453	12	ACTIVE	13	REGULAR
454	12	ACTIVE	14	REGULAR
455	12	ACTIVE	15	REGULAR
456	12	ACTIVE	16	REGULAR
457	12	ACTIVE	17	REGULAR
458	12	ACTIVE	18	REGULAR
459	12	ACTIVE	19	REGULAR
460	12	ACTIVE	20	REGULAR
461	12	ACTIVE	21	REGULAR
462	12	ACTIVE	22	REGULAR
463	12	ACTIVE	23	REGULAR
464	12	ACTIVE	24	REGULAR
465	12	ACTIVE	25	REGULAR
466	12	ACTIVE	26	REGULAR
467	12	ACTIVE	27	REGULAR
468	12	ACTIVE	28	REGULAR
469	12	ACTIVE	29	REGULAR
470	12	ACTIVE	30	REGULAR
471	12	ACTIVE	31	REGULAR
472	12	ACTIVE	32	REGULAR
473	12	ACTIVE	33	REGULAR
474	12	ACTIVE	34	REGULAR
475	12	ACTIVE	35	REGULAR
476	12	ACTIVE	36	REGULAR
477	12	ACTIVE	37	REGULAR
478	12	ACTIVE	38	REGULAR
479	12	ACTIVE	39	REGULAR
480	12	ACTIVE	40	REGULAR
\.


--
-- Data for Name: system_config; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.system_config (config_id, initial_bus_count, additional_bus_count, maximum_bus_count, maximum_load_factor, minimum_load_factor, seat_hold_duration_minutes, updated_at) FROM stdin;
1	10	2	100	0.800	0.200	5	2026-12-10 14:50:45.100517+05:30
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.users (user_id, user_name, email, pwd_hash, created_at, acc_status) FROM stdin;
1	TestCustomer1	testcustomer1@gmail.com	scrypt:32768:8:1$jpJbwEdiKdnYPHf4$60f83ba4f0f61c17ac0b3c97883ce74a8b430e866a5d2ceea35104331c17f04eb56569a069d520bdb4c1f0154a9b35f3e03ffcaf19479faf394b322246fa9d9b	2026-12-16 15:36:05.834907+05:30	ACTIVE
2	TestCustomer2	testcustomer2@gmail.com	scrypt:32768:8:1$LNJZvP7HV6jylsIz$001352a073f095f30e434b1590bf73ec16c9c49444f129f8c9f3d7c52960f80cc56eff1a36bc48a27c7979cb38f1c69dc7c68412211e9c80822b36c57c133af7	2026-12-17 12:11:04.00455+05:30	ACTIVE
\.


--
-- Data for Name: visitor_sessions; Type: TABLE DATA; Schema: public; Owner: busflow_user
--

COPY public.visitor_sessions (visitor_id, session_id, first_seen, last_seen, visit_count) FROM stdin;
1	visitor_001	2026-12-16 17:18:07.64187+05:30	2026-12-16 17:18:07.64187+05:30	1
2	mixed-client-0db257b8-1081-4ba4-9791-eb36b1d35d75	2026-12-18 10:57:47.907634+05:30	2026-12-18 10:57:47.907634+05:30	1
3	mixed-client-a6d89d11-9a0e-4cbb-a8f8-2ebb81eb889b	2026-12-18 10:57:47.913265+05:30	2026-12-18 10:57:47.913265+05:30	1
4	mixed-client-bc4a498c-3bb1-47b6-9216-91477c107e13	2026-12-18 10:57:47.916595+05:30	2026-12-18 10:57:47.916595+05:30	1
5	mixed-client-ccae3b68-abcf-4b7b-b5ed-fd5a8dfc5bd9	2026-12-18 10:57:47.942574+05:30	2026-12-18 10:57:47.942574+05:30	1
6	26b48bcd-0339-43db-985b-8a12758cde61	2026-12-18 12:11:58.160055+05:30	2026-12-18 12:11:58.160055+05:30	1
7	f7a99531-7b54-4344-a8ea-01a1a252e0c7	2026-12-18 12:35:42.623456+05:30	2026-12-18 12:35:42.623456+05:30	1
8	bfaa7846-27a1-4fa2-9691-92fbcae092a2	2026-12-18 12:52:53.651042+05:30	2026-12-18 12:52:53.651042+05:30	1
9	a1f1090a-cb34-436b-b64d-f4d4a570869e	2026-12-18 14:42:40.915236+05:30	2026-12-18 14:42:40.915236+05:30	1
10	fa548bc5-c8c3-4648-a00c-7173301da350	2026-12-18 14:43:43.166417+05:30	2026-12-18 14:43:43.166417+05:30	1
11	dfacd18c-acce-4d46-8d96-aaca0999dc04	2026-12-18 14:43:51.209691+05:30	2026-12-18 14:43:51.209691+05:30	1
12	027a785e-c855-4c6d-a294-d4d010a702d4	2026-12-18 14:43:58.310588+05:30	2026-12-18 14:43:58.310588+05:30	1
13	f3b4f5ca-72c0-47cf-8fc6-e764eaed1f89	2026-12-18 14:45:43.794416+05:30	2026-12-18 14:45:43.794416+05:30	1
14	399a4ffe-c5f2-44b8-9b3e-edbfd4e173d2	2026-12-18 14:53:43.807993+05:30	2026-12-18 14:53:43.807993+05:30	1
15	8ef89139-38f8-4074-8887-a232799e7998	2026-12-18 14:54:32.180539+05:30	2026-12-18 14:54:32.180539+05:30	1
16	25990d55-a8e6-4472-b2db-8ad20e5efdc7	2026-12-18 14:57:12.004811+05:30	2026-12-18 14:57:12.004811+05:30	1
17	9fc4da56-415a-4130-830e-dfa6330bb8e5	2026-12-18 14:58:35.742411+05:30	2026-12-18 14:58:35.742411+05:30	1
18	7a6afaa6-b4ab-412c-aceb-cb6eae39ee1d	2026-12-18 15:18:26.066178+05:30	2026-12-18 15:18:26.066178+05:30	1
19	39b24de2-ba0e-4aa4-a170-fd883e17c3cc	2026-12-18 15:19:38.260129+05:30	2026-12-18 15:19:38.260129+05:30	1
20	73120421-e019-4a14-8fb5-7614e1454648	2026-12-18 15:22:03.429227+05:30	2026-12-18 15:22:03.429227+05:30	1
21	5419dde1-9b13-49dd-b8a4-ccc4dcf25954	2026-12-18 15:22:09.45367+05:30	2026-12-18 15:22:09.45367+05:30	1
22	7a11d640-1af7-47be-8a23-9d76d66bd457	2026-12-18 15:22:16.588298+05:30	2026-12-18 15:22:16.588298+05:30	1
23	afe1485b-0378-4208-af4e-6a5cbe3a9c09	2026-12-18 15:46:18.712635+05:30	2026-12-18 15:46:18.712635+05:30	1
24	908e0181-537d-4bd6-9317-dba6134c0f98	2026-12-18 15:48:53.337007+05:30	2026-12-18 15:48:53.337007+05:30	1
\.


--
-- Name: activity_logs_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.activity_logs_log_id_seq', 1, false);


--
-- Name: admins_admin_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.admins_admin_id_seq', 1, true);


--
-- Name: bookings_booking_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.bookings_booking_id_seq', 19, true);


--
-- Name: bus_operations_operation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.bus_operations_operation_id_seq', 7, true);


--
-- Name: buses_bus_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.buses_bus_id_seq', 12, true);


--
-- Name: daily_bus_allocations_allocation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.daily_bus_allocations_allocation_id_seq', 1, true);


--
-- Name: journeys_journey_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.journeys_journey_id_seq', 6, true);


--
-- Name: routes_route_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.routes_route_id_seq', 3, true);


--
-- Name: seat_holds_hold_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.seat_holds_hold_id_seq', 31, true);


--
-- Name: seats_seat_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.seats_seat_id_seq', 480, true);


--
-- Name: users_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.users_user_id_seq', 2, true);


--
-- Name: visitor_sessions_visitor_id_seq; Type: SEQUENCE SET; Schema: public; Owner: busflow_user
--

SELECT pg_catalog.setval('public.visitor_sessions_visitor_id_seq', 24, true);


--
-- Name: activity_logs activity_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.activity_logs
    ADD CONSTRAINT activity_logs_pkey PRIMARY KEY (log_id);


--
-- Name: admins admins_admin_name_key; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.admins
    ADD CONSTRAINT admins_admin_name_key UNIQUE (admin_name);


--
-- Name: admins admins_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.admins
    ADD CONSTRAINT admins_pkey PRIMARY KEY (admin_id);


--
-- Name: bookings bookings_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_pkey PRIMARY KEY (booking_id);


--
-- Name: bus_operation_journeys bus_operation_journeys_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bus_operation_journeys
    ADD CONSTRAINT bus_operation_journeys_pkey PRIMARY KEY (operation_id, journey_id);


--
-- Name: bus_operations bus_operations_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bus_operations
    ADD CONSTRAINT bus_operations_pkey PRIMARY KEY (operation_id);


--
-- Name: buses buses_bus_no_key; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.buses
    ADD CONSTRAINT buses_bus_no_key UNIQUE (bus_no);


--
-- Name: buses buses_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.buses
    ADD CONSTRAINT buses_pkey PRIMARY KEY (bus_id);


--
-- Name: daily_bus_allocations daily_bus_allocations_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.daily_bus_allocations
    ADD CONSTRAINT daily_bus_allocations_pkey PRIMARY KEY (allocation_id);


--
-- Name: journeys journeys_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.journeys
    ADD CONSTRAINT journeys_pkey PRIMARY KEY (journey_id);


--
-- Name: routes routes_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.routes
    ADD CONSTRAINT routes_pkey PRIMARY KEY (route_id);


--
-- Name: seat_holds seat_holds_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seat_holds
    ADD CONSTRAINT seat_holds_pkey PRIMARY KEY (hold_id);


--
-- Name: seats seats_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seats
    ADD CONSTRAINT seats_pkey PRIMARY KEY (seat_id);


--
-- Name: system_config system_config_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.system_config
    ADD CONSTRAINT system_config_pkey PRIMARY KEY (config_id);


--
-- Name: journeys uq_bus_journey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.journeys
    ADD CONSTRAINT uq_bus_journey UNIQUE (journey_id, bus_id);


--
-- Name: seats uq_bus_seat; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seats
    ADD CONSTRAINT uq_bus_seat UNIQUE (bus_id, seat_id);


--
-- Name: seats uq_bus_seat_no; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seats
    ADD CONSTRAINT uq_bus_seat_no UNIQUE (bus_id, seat_number);


--
-- Name: daily_bus_allocations uq_daily_allocation_batch; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.daily_bus_allocations
    ADD CONSTRAINT uq_daily_allocation_batch UNIQUE (travel_date, batch_number);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: visitor_sessions visitor_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.visitor_sessions
    ADD CONSTRAINT visitor_sessions_pkey PRIMARY KEY (visitor_id);


--
-- Name: visitor_sessions visitor_sessions_session_id_key; Type: CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.visitor_sessions
    ADD CONSTRAINT visitor_sessions_session_id_key UNIQUE (session_id);


--
-- Name: idx_activity_logs_created; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_activity_logs_created ON public.activity_logs USING btree (created_at);


--
-- Name: idx_bookings_journey; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_bookings_journey ON public.bookings USING btree (journey_id);


--
-- Name: idx_bookings_user; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_bookings_user ON public.bookings USING btree (user_id);


--
-- Name: idx_journeys_bus; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_journeys_bus ON public.journeys USING btree (bus_id);


--
-- Name: idx_journeys_route_departure; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_journeys_route_departure ON public.journeys USING btree (route_id, dept_time);


--
-- Name: idx_seat_holds_expiration; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE INDEX idx_seat_holds_expiration ON public.seat_holds USING btree (expire_at) WHERE ((hold_status)::text = 'ACTIVE'::text);


--
-- Name: idx_users_email; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE UNIQUE INDEX idx_users_email ON public.users USING btree (lower((email)::text));


--
-- Name: uq_active_seat_booking; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE UNIQUE INDEX uq_active_seat_booking ON public.bookings USING btree (journey_id, seat_id) WHERE ((booking_status)::text = 'CONFIRMED'::text);


--
-- Name: uq_active_seat_hold; Type: INDEX; Schema: public; Owner: busflow_user
--

CREATE UNIQUE INDEX uq_active_seat_hold ON public.seat_holds USING btree (journey_id, seat_id) WHERE ((hold_status)::text = 'ACTIVE'::text);


--
-- Name: activity_logs activity_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.activity_logs
    ADD CONSTRAINT activity_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: bus_operation_journeys bus_operation_journeys_journey_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bus_operation_journeys
    ADD CONSTRAINT bus_operation_journeys_journey_id_fkey FOREIGN KEY (journey_id) REFERENCES public.journeys(journey_id);


--
-- Name: bus_operation_journeys bus_operation_journeys_operation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bus_operation_journeys
    ADD CONSTRAINT bus_operation_journeys_operation_id_fkey FOREIGN KEY (operation_id) REFERENCES public.bus_operations(operation_id);


--
-- Name: daily_bus_allocations daily_bus_allocations_route_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.daily_bus_allocations
    ADD CONSTRAINT daily_bus_allocations_route_id_fkey FOREIGN KEY (route_id) REFERENCES public.routes(route_id);


--
-- Name: daily_bus_allocations daily_bus_allocations_trigger_journey_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.daily_bus_allocations
    ADD CONSTRAINT daily_bus_allocations_trigger_journey_id_fkey FOREIGN KEY (trigger_journey_id) REFERENCES public.journeys(journey_id);


--
-- Name: bookings fk_booking_journey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT fk_booking_journey FOREIGN KEY (journey_id, bus_id) REFERENCES public.journeys(journey_id, bus_id);


--
-- Name: bookings fk_booking_seat; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT fk_booking_seat FOREIGN KEY (bus_id, seat_id) REFERENCES public.seats(bus_id, seat_id);


--
-- Name: bookings fk_booking_user; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT fk_booking_user FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: journeys fk_bus_id; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.journeys
    ADD CONSTRAINT fk_bus_id FOREIGN KEY (bus_id) REFERENCES public.buses(bus_id);


--
-- Name: seat_holds fk_hold_journey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seat_holds
    ADD CONSTRAINT fk_hold_journey FOREIGN KEY (journey_id, bus_id) REFERENCES public.journeys(journey_id, bus_id);


--
-- Name: seat_holds fk_hold_seat; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seat_holds
    ADD CONSTRAINT fk_hold_seat FOREIGN KEY (bus_id, seat_id) REFERENCES public.seats(bus_id, seat_id);


--
-- Name: seat_holds fk_hold_user; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seat_holds
    ADD CONSTRAINT fk_hold_user FOREIGN KEY (user_id) REFERENCES public.users(user_id);


--
-- Name: journeys fk_merged_journey; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.journeys
    ADD CONSTRAINT fk_merged_journey FOREIGN KEY (merged_into_journey_id) REFERENCES public.journeys(journey_id);


--
-- Name: bus_operations fk_operation_admin; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.bus_operations
    ADD CONSTRAINT fk_operation_admin FOREIGN KEY (admin_id) REFERENCES public.admins(admin_id);


--
-- Name: journeys fk_route_id; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.journeys
    ADD CONSTRAINT fk_route_id FOREIGN KEY (route_id) REFERENCES public.routes(route_id);


--
-- Name: seats fk_seat_bus; Type: FK CONSTRAINT; Schema: public; Owner: busflow_user
--

ALTER TABLE ONLY public.seats
    ADD CONSTRAINT fk_seat_bus FOREIGN KEY (bus_id) REFERENCES public.buses(bus_id);


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT ALL ON SCHEMA public TO busflow_user;


--
-- PostgreSQL database dump complete
--

\unrestrict XoVZn6RouLVs6eHIlquckwUEiMCBjzfkTiwrdXhOOsDh65d38qDYb6kwwMNOoz5

