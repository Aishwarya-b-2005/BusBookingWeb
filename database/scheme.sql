create table users(
    user_id bigint generated always as identity primary key,
    user_name varchar(30) not null,
    email varchar(30) not null,
    pwd_hash text not null,
    created_at timestamptz not null default current_timestamp,
    acc_status varchar(20) not null default 'ACTIVE',
    CONSTRAINT chk_user_status CHECK (account_status IN ('ACTIVE', 'INACTIVE', 'BLOCKED'))
);

create unique index idx_users_email on users(lower(email));

create table admins(
    admin_id bignint generated always as identity primary key,
    admin_name varchar(30) not null,
    pwd_hash text not null,
    created_at timestamptz not null default current_timestamp,
    acc_status varchar(20) not null default 'ACTIVE',
    CONSTRAINT chk_admin_status CHECK (account_status IN ('ACTIVE', 'INACTIVE'))
);

create table buses(
    bus_id bigint generated always as identity primary key,
    bus_no varchar(20) unique not null,
    capacity smallint not null,
    bus_status varchar(20) not null default 'ACTIVE',
    created_at timestamptz not null default current_timestamp,
    CONSTRAINT chk_capacity check(capacity>0),
    CONSTRAINT chk_bus_status CHECK (bus_status IN ('ACTIVE', 'INACTIVE','MAINTENANCE'))
);

create table seats(
    seat_id bignint generated always as identity primary key,
    bus_id bigint not null foreign key references buses(bus_id),
    seat_status varchar(20) not null default 'ACTIVE',
    seat_number varchar(10) not null,
    seat_type varchar(20) default 'REGULAR',
    CONSTRAINT chk_seat_status check(seat_status in('ACTIVE','BOOKED')),
    CONSTRAINT uq_bus_seat unique(bus_id,seat_id),
    CONSTRAINT uq_bus_seat_no unique(bus_id,seat_number)

);

create table routes(
    route_id bigint generated always as identity primary key,
    source varchar(20) not null,
    destination varchar(20) not null,
    created_at timestamptz not null default current_timestamp,
    CONSTRAINT chk_route_location check (lower(source)<>lower(destination))
);

create table journeys(
    journey_id bigint generated always as identity primary key,
    bus_id bigint not null,
    route_id bigint not null,
    dept_time timestamptz not null,
    arrival_time timestamptz not null,
    status varchar(20) not null default 'SCHEDULED',
    CONSTRAINT chk_timing check(arrival_time>dept_time),
    CONSTRAINT uq_bus_jouney unique(journey_id,bus_id),
    CONSTRAINT fk_bus_id foreign key(bus_id) references buses(bus_id),
    CONSTRAINT fk_route_id foreign key(route_id) references routes(route_id)
    CONSTRAINT chk_journey_status check ( status IN ('SCHEDULED','ALTERATION_IN_PROGRESS','COMPLETED','CANCELLED','MERGED'))
)

create table 
