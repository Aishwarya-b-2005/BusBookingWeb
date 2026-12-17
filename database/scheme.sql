create table users(
    user_id bigint generated always as identity primary key,
    user_name varchar(100) not null,
    email varchar(150) not null,
    pwd_hash text not null,
    created_at timestamptz not null default current_timestamp,
    acc_status varchar(20) not null default 'ACTIVE',

    constraint chk_user_status
        check (acc_status in ('ACTIVE', 'INACTIVE', 'BLOCKED'))
);

create unique index idx_users_email
on users(lower(email));

create table admins(
    admin_id bigint generated always as identity primary key,
    admin_name varchar(100) not null unique,
    pwd_hash text not null,
    created_at timestamptz not null default current_timestamp,
    acc_status varchar(20) not null default 'ACTIVE',

    constraint chk_admin_status
        check (acc_status in ('ACTIVE', 'INACTIVE'))
);

create table buses(
    bus_id bigint generated always as identity primary key,
    bus_no varchar(20) unique not null,
    capacity smallint not null,
    bus_status varchar(20) not null default 'ACTIVE',
    created_at timestamptz not null default current_timestamp,

    constraint chk_capacity
        check(capacity > 0),

    constraint chk_bus_status
        check (bus_status in ('ACTIVE', 'INACTIVE', 'MAINTENANCE'))
);

create table seats(
    seat_id bigint generated always as identity primary key,
    bus_id bigint not null,
    seat_status varchar(20) not null default 'ACTIVE',
    seat_number varchar(10) not null,
    seat_type varchar(20) not null default 'REGULAR',

    constraint chk_seat_status
        check(seat_status in ('ACTIVE', 'OUT_OF_SERVICE')),

    constraint chk_seat_type
        check(seat_type in ('WINDOW', 'AISLE', 'MIDDLE', 'REGULAR')),

    constraint uq_bus_seat
        unique(bus_id, seat_id),

    constraint uq_bus_seat_no
        unique(bus_id, seat_number),

    constraint fk_seat_bus
        foreign key(bus_id)
        references buses(bus_id)
);

create table routes(
    route_id bigint generated always as identity primary key,
    source varchar(100) not null,
    destination varchar(100) not null,
    created_at timestamptz not null default current_timestamp,

    constraint chk_route_location
        check (lower(source) <> lower(destination))
);

create table journeys(
    journey_id bigint generated always as identity primary key,
    bus_id bigint not null,
    route_id bigint not null,
    dept_time timestamptz not null,
    arrival_time timestamptz not null,
    status varchar(30) not null default 'SCHEDULED',
    merged_into_journey_id bigint,
    created_at timestamptz not null default current_timestamp,

    constraint chk_timing
        check(arrival_time > dept_time),

    constraint uq_bus_journey
        unique(journey_id, bus_id),

    constraint fk_bus_id
        foreign key(bus_id)
        references buses(bus_id),

    constraint fk_route_id
        foreign key(route_id)
        references routes(route_id),

    constraint fk_merged_journey
        foreign key(merged_into_journey_id)
        references journeys(journey_id),

    constraint chk_journey_status
        check (
            status in (
                'SCHEDULED',
                'ALTERATION_IN_PROGRESS',
                'COMPLETED',
                'CANCELLED',
                'MERGED'
            )
        ),

    constraint chk_merge_reference
        check (
            (status = 'MERGED' and merged_into_journey_id is not null)
            or
            (status <> 'MERGED' and merged_into_journey_id is null)
        )
);

create table bookings(
    booking_id bigint generated always as identity primary key,
    user_id bigint not null,
    bus_id bigint not null,
    seat_id bigint not null,
    journey_id bigint not null,
    booking_status varchar(20) not null default 'CONFIRMED',
    booking_time timestamptz not null default current_timestamp,
    cancel_time timestamptz,

    constraint fk_booking_user
        foreign key(user_id)
        references users(user_id),

    constraint fk_booking_journey
        foreign key(journey_id, bus_id)
        references journeys(journey_id, bus_id),

    constraint fk_booking_seat
        foreign key(bus_id, seat_id)
        references seats(bus_id, seat_id),

    constraint chk_booking_status
        check(booking_status in ('CONFIRMED', 'CANCELLED')),

    constraint chk_booking_cancellation
        check (
            (booking_status = 'CONFIRMED' and cancel_time is null)
            or
            (booking_status = 'CANCELLED' and cancel_time is not null)
        )
);
 
-- only one confirmed booking per seat per journey

create unique index uq_active_seat_booking
on bookings(journey_id, seat_id)
where booking_status = 'CONFIRMED';

create table seat_holds(
    hold_id bigint generated always as identity primary key,
    user_id bigint not null,
    bus_id bigint not null,
    journey_id bigint not null,
    seat_id bigint not null,
    held_at timestamptz not null default current_timestamp,
    expire_at timestamptz not null,
    hold_status varchar(20) not null default 'ACTIVE',

    constraint fk_hold_user
        foreign key(user_id)
        references users(user_id),

    constraint fk_hold_journey
        foreign key(journey_id, bus_id)
        references journeys(journey_id, bus_id),

    constraint fk_hold_seat
        foreign key(bus_id, seat_id)
        references seats(bus_id, seat_id),

    constraint chk_hold_status
        check(hold_status in ('ACTIVE', 'CONVERTED', 'EXPIRED', 'RELEASED')),

    constraint chk_time_held
        check(expire_at > held_at)
);


-- only one active hold per seat per journey

create unique index uq_active_seat_hold
on seat_holds(journey_id, seat_id)
where hold_status = 'ACTIVE';

create table bus_operations(
    operation_id bigint generated always as identity primary key,
    operation_type varchar(20) not null,
    admin_id bigint not null,
    operation_status varchar(20) not null default 'STARTED',
    created_at timestamptz not null default current_timestamp,
    completed_at timestamptz,
    details jsonb,

    constraint fk_operation_admin
        foreign key(admin_id)
        references admins(admin_id),

    constraint chk_operation_type
        check(operation_type in ('ADD_BUS', 'MERGE_JOURNEYS')),

    constraint chk_operation_status
        check(operation_status in ('STARTED', 'COMPLETED', 'FAILED')),

    constraint chk_operation_time
        check(completed_at is null or completed_at >= created_at)
);

create table bus_operation_journeys(
    operation_id bigint not null,
    journey_id bigint not null,
    journey_role varchar(20) not null,

    primary key(operation_id, journey_id),

    foreign key(operation_id)
        references bus_operations(operation_id),

    foreign key(journey_id)
        references journeys(journey_id),

    constraint chk_journey_role
        check(journey_role in ('SOURCE', 'TARGET'))
);

create table system_config(
    config_id smallint primary key default 1,
    initial_bus_count integer not null default 10,
    additional_bus_count integer not null default 2,
    maximum_bus_count integer not null default 100,
    maximum_load_factor numeric(4,3) not null default 0.800,
    minimum_load_factor numeric(4,3) not null default 0.200,
    seat_hold_duration_minutes integer not null default 5,
    updated_at timestamptz not null default current_timestamp,

    constraint chk_single_config
        check(config_id = 1),

    constraint chk_bus_limits
        check(
            initial_bus_count > 0
            and additional_bus_count > 0
            and maximum_bus_count >= initial_bus_count
        ),

    constraint chk_load_factor
        check(
            maximum_load_factor > minimum_load_factor
            and maximum_load_factor <= 1
            and minimum_load_factor >= 0
        ),

    constraint chk_hold_duration
        check(seat_hold_duration_minutes > 0)
);


create table visitor_sessions(
    visitor_id bigint generated always as identity primary key,
    session_id varchar(150) not null unique,
    first_seen timestamptz not null default current_timestamp,
    last_seen timestamptz not null default current_timestamp,
    visit_count integer not null default 1,

    constraint chk_visit_count
        check(visit_count > 0),

    constraint chk_visitor_time
        check(last_seen >= first_seen)
);

create table activity_logs(
    log_id bigint generated always as identity primary key,
    event_type varchar(50) not null,
    user_id bigint,
    description text,
    process_id integer,
    thread_id varchar(100),
    created_at timestamptz not null default current_timestamp,
    metadata jsonb,

    foreign key(user_id)
        references users(user_id)
);

create table daily_bus_allocations (
    allocation_id bigint generated always as identity primary key,
    travel_date date not null,
    batch_number integer not null,
    trigger_journey_id bigint not null references journeys(journey_id),
    route_id bigint not null references routes(route_id),
    buses_added integer not null,
    load_factor_before numeric(5,4) not null,
    created_at timestamptz not null default current_timestamp,

    constraint uq_daily_allocation_batch
        unique (travel_date, batch_number),

    constraint chk_buses_added
        check (buses_added > 0),

    constraint chk_allocation_load_factor
        check (load_factor_before >= 0 and load_factor_before <= 1)
);

-- =========================================
-- INITIAL SYSTEM CONFIGURATION
-- =========================================

insert into system_config(
    config_id,
    initial_bus_count,
    additional_bus_count,
    maximum_bus_count,
    maximum_load_factor,
    minimum_load_factor,
    seat_hold_duration_minutes
)
values (1, 10, 2, 100, 0.800, 0.200, 5);

-- PERFORMANCE INDEXES
create index idx_journeys_route_departure on journeys(route_id, dept_time);
create index idx_journeys_bus on journeys(bus_id);
create index idx_bookings_user on bookings(user_id);
create index idx_bookings_journey on bookings(journey_id);
create index idx_seat_holds_expiration on seat_holds(expire_at) where hold_status = 'ACTIVE';
create index idx_activity_logs_created on activity_logs(created_at);