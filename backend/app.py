from flask import Flask,jsonify,request
from sqlalchemy import text,bindparam
from datetime import datetime,date
from database import db,get_database_url

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = get_database_url()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False  # disables Flask-SQLAlchemy's internal event-tracking system to save memory and improve performance.

db.init_app(app)

@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to BusFlow API",
        "status": "running"
    })

@app.route("/api/buses")
def get_bus():
    query = text("select bus_id,bus_no,capacity,bus_status from buses order by bus_id")
    res = db.session.execute(query)
    buses = [
        {
            "bus_id": row.bus_id,
            "bus_no": row.bus_no,
            "capacity": row.capacity,
            "bus_status": row.bus_status
        }
        for row in res
    ]
    return jsonify(buses)

@app.route("/api/routes",methods = ['POST'])
def create_route():
    data = request.get_json()
    if not data:
        return jsonify({"error: json data is required"}),400
    source = data.get("source","").strip()
    destionation = data.get("destination","").strip()

    if source.casefold() == destionation.casefold():
        return jsonify({"error": "source and destination cannot be same"}),400
    if not source or not destionation:
        return jsonify({"error": "source and destination is required"}),400

    try:
        existing_route = db.session.execute(text('''
            select route_id from routes where lower(source) = lower(:source) and lower(destination) = lower(:destination)
        '''),{
            "source":source,"destination":destionation
        }).first()

        if existing_route:
            return jsonify({"error": "this route already exists"}),409
        
        result = db.session.execute(text('''
            insert into routes(source,destination) values(:source,:destination) returning route_id,source,destination
        '''),{  
            'source':source,
            'destination': destionation
        }).first()

        db.session.commit()
        return jsonify({"message": "Route created successfully",
            "route": dict(result._mapping)}),201
    except Exception:
        db.session.rollback()
        app.logger.exception("route creation failed")
        return jsonify({"Error": "couldnt create route...."}),500

@app.route("/api/routes",methods = ['GET'])
def get_route():
    result = db.session.execute(text('''
        select route_id,source,destination,created_at from routes order by route_id
    '''))
    routes = [dict(row._mapping) for row in result]
    return jsonify(routes)

@app.route("/api/journeys",methods = ['POST'])
def create_journey():
    data = request.get_json()
    if not data:
        return jsonify({"error": "journey data required"}),400
    required_fields = ["bus_id","route_id","dept_time","arrival_time"]

    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    try:

        bus_id = int(data["bus_id"])
        route_id = int(data["route_id"])

        if bus_id <= 0 or route_id <= 0:
            return jsonify({"error": "Invalid bus_id or route_id"}), 400

        dept_time = datetime.fromisoformat(data["dept_time"].replace("Z", "+00:00"))

        arrival_time = datetime.fromisoformat(data["arrival_time"].replace("Z", "+00:00"))

        if dept_time.tzinfo is None or arrival_time.tzinfo is None:
            return jsonify({
                "error: Both timestamps must include a timezone offset"
            }), 400
        if arrival_time <= dept_time:
            return jsonify({"error": "arrival time lesser than departure time"}),400
        
        bus = db.session.execute(text('''
            select bus_id from buses where bus_id = :bus_id and bus_status = 'ACTIVE'
        '''),{
            "bus_id":bus_id
        }).first()

        if not bus:
            return jsonify({"error": "bus does not exists or inactive "}),400
        
        route = db.session.execute(text("""select route_id from routes where route_id = :route_id"""),
                {"route_id": route_id}).first()

        if not route:
            return jsonify({"error": "Route not found"}), 404

        overlapping_journey = db.session.execute(
                text("""
                    select journey_id
                    from journeys
                    where bus_id = :bus_id
                    and status in ('SCHEDULED', 'ALTERATION_IN_PROGRESS')
                    and dept_time < :arrival_time
                    and arrival_time > :dept_time
                """),
                {
                    "bus_id": bus_id,
                    "dept_time": dept_time,
                    "arrival_time": arrival_time
                }
            ).first()
        if overlapping_journey:
            return jsonify({"error: this bus already has a journey at this time"}),409

        result = db.session.execute(text('''
            insert into journeys(bus_id,route_id,dept_time,arrival_time) values(:bus_id,:route_id,:dept_time,:arrival_time)
            returning journey_id, bus_id, route_id, dept_time, arrival_time, status
        '''),{
            "bus_id": bus_id,
            "route_id": route_id,
            "dept_time": dept_time,
            "arrival_time": arrival_time
        })
        journey = result.fetchone()
        db.session.commit()

        return jsonify({"message": "Journey scheduled successfully","journey": dict(journey._mapping)}),201
    
    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({"error": "Invalid input data"}), 400

    except Exception:
        db.session.rollback()
        app.logger.exception("Journey creation failed")
        return jsonify({"error": "Could not schedule journey"}), 500

@app.route("/api/journeys",methods = ['GET'])
def display_journey():
    result = db.session.execute(text('''
        select j.journey_id,b.bus_id,r.route_id,j.dept_time,j.arrival_time,j.status from journeys j join buses b on b.bus_id = j.bus_id join routes r on r.route_id = j.route_id
        order by j.dept_time
    '''))
    journeys = [dict(row._mapping) for row in result]

    return jsonify(journeys)

@app.route("/api/journeys/<int:journey_id>/seats",methods = ['GET'])
def get_seats(journey_id):
    try:
        journey = db.session.execute(text('''
            select journey_id,bus_id, status from journeys where journey_id = :journey_id
        '''),
        {"journey_id":journey_id}).first()

        if not journey:
            return jsonify({"error": "journey not found"}),404

        if journey.status == 'ALTERATION_IN_PROGRESS':
            return jsonify({
                "status": "ALTERATION_IN_PROGRESS",
                "message": "Bus alteration in process"
            }),409

        if journey.status != "SCHEDULED":
            return jsonify({
                "error": "This journey is not available for booking",
                "status": journey.status
            }), 409

        result = db.session.execute(text('''
            select s.seat_id,s.seat_number, s.seat_status,s.seat_type, 
            case
                when s.seat_status = 'OUT_OF_SERVICE'
                    then 'OUT_OF_SERVICE'

                when b.booking_id is not null
                    then 'BOOKED'

                when h.hold_id is not null
                    then 'HELD'

                else 'AVAILABLE'
            end as availability_status
            from seats s left join bookings b on 
            s.seat_id = b.seat_id and b.journey_id = :journey_id and b.booking_status = 'CONFIRMED'
            left join seat_holds h on h.seat_id = s.seat_id and h.journey_id = :journey_id and h.hold_status = 'ACTIVE' and h.expire_at > now()
            where s.bus_id = :bus_id order by s.seat_number
        '''),{
            "journey_id":journey_id,
            "bus_id":journey.bus_id
        })

        seats = [
            {
                "seat_id":row.seat_id,
                "seat_number": row.seat_number,
                "seat_type": row.seat_type,
                "status": row.availability_status
            }for row in result
        ]
        return jsonify({
            "journey_id": journey_id,
            "total_seats": len(seats),
            "seats": seats
        }),200

    except Exception:
        db.session .rollback()
        app.logger.exception("Seat availability retrieval failed")

        return jsonify({
            "error": "Could not retrieve seat availability"
        }), 500


@app.route("/api/seat-holds",methods = ['POST'])
def create_seat_hold():
    data = request.get_json()
    if not data:
        return jsonify({"error":"json data is required"}),400

    req_fields = ['journey_id','seat_id','user_id']

    for f in req_fields:
        if f not in data:
            return jsonify({"error": f"{f} is required"}), 400

    try:
        journey_id = int(data['journey_id'])
        seat_ids  = data['seat_id']
        user_id = int(data['user_id'])

        if journey_id<=0 or user_id<=0:
            return jsonify({"error":"Values cannot be negative"}),400

        if not isinstance(seat_ids,list) or not seat_ids:
            return jsonify({"error":"seat ids list cannot be empty"}),400

        if len(seat_ids) > 40:
            return jsonify({"error": "You cannot reserve more than 40 seats"}), 400

        if any(isinstance(s, bool) or not isinstance(s, int) or s <= 0 for s in seat_ids):
            return jsonify({"error": "All seat IDs must be positive integers"}), 400

        if len(set(seat_ids)) != len(seat_ids):
            return jsonify({"error": "Duplicate seat IDs are not allowed"}), 400

        journey = db.session.execute(text('''
            select journey_id, bus_id,status from journeys where journey_id = :journey_id for share
        '''),{
            'journey_id':journey_id
        }).first();

        if not journey:
            return jsonify({"error":"journey not found"}),404

        if journey.status != "SCHEDULED":
            return jsonify({"error": "Journey is not available for booking",
                "status": journey.status
            }), 409

        user = db.session.execute(text("""
            select user_id from users where user_id = :user_id and acc_status = 'ACTIVE'
            """),
            {"user_id": user_id}
        ).first()

        if not user:
            return jsonify({"error": "User not found or inactive"}), 404

        locked_seat = db.session.execute(text('''
            select seat_id,bus_id,seat_status from seats where seat_id in :seat_ids and bus_id = :bus_id order by seat_id for update
        ''').bindparams(bindparam("seat_ids",expanding=True)),{
            "seat_ids":seat_ids,
            "bus_id":journey.bus_id
        }).fetchall()

        if  len(locked_seat) != len(seat_ids):
            return jsonify({"error":"one or more seats do not belong in this journey"}),400

        unavailable_seat = [
            row.seat_id for row in locked_seat
            if row.seat_status != 'ACTIVE'
        ]

        if unavailable_seat:
            return jsonify({"error":"some seats are out of service","seat_ids":unavailable_seat}),409

        #marking expired holds
        db.session.execute(text("""
            update seat_holds set hold_status = 'EXPIRED' where journey_id = :journey_id
            and seat_id in :seat_ids and hold_status = 'ACTIVE' and expire_at <= now()
            """).bindparams(
                bindparam(
                    "seat_ids", expanding=True
                )
            ),
            {
                "journey_id": journey_id,
                "seat_ids": seat_ids
            }
        )

        # Find already booked seats.

        booked_seats = db.session.execute(
            text("""select seat_id from bookings where journey_id = :journey_id and seat_id in :seat_ids and booking_status = 'CONFIRMED'
            """).bindparams(bindparam(
                    "seat_ids", expanding=True
                )
            ),
            {
                "journey_id": journey_id,
                "seat_ids": seat_ids
            }
        ).scalars().all()

        if booked_seats:
            db.session.rollback()
            return jsonify({
                "error": "Some seats are already booked",
                "seat_ids": booked_seats
            }), 409

        # Find seats held by other customers.

        held_seats = db.session.execute(
            text(""" select seat_id from seat_holds where journey_id = :journey_id and seat_id in :seat_ids and hold_status = 'ACTIVE'
            """).bindparams(bindparam(
                    "seat_ids", expanding=True
                )
            ),
            {
                "journey_id": journey_id,
                "seat_ids": seat_ids
            }
        ).scalars().all()

        if held_seats:
            db.session.rollback()
            return jsonify({
                "error": "Some seats are currently held",
                "seat_ids": held_seats
            }), 409

        # Create holds for all requested seats.

        result = db.session.execute(text("""
            insert into seat_holds (user_id,bus_id,journey_id,seat_id,held_at,expire_at,hold_status)
                select
                    :user_id,
                    :bus_id,
                    :journey_id,
                    requested.seat_id,
                    now(),
                    now() + interval '5 minutes',
                    'ACTIVE'
                from unnest(cast(:seat_ids as integer[]))
                    as requested(seat_id)
                returning hold_id, seat_id, held_at, expire_at
            """),
            {
                "user_id": user_id,
                "bus_id": journey.bus_id,
                "journey_id": journey_id,
                "seat_ids": seat_ids
            }
        )

        holds = [
            {
                "hold_id": row.hold_id,
                "seat_id": row.seat_id,
                "held_at": row.held_at.isoformat(),
                "expire_at": row.expire_at.isoformat()
            }
            for row in result
        ]

        db.session.commit()

        return jsonify({
            "message": "All seats held successfully for 5 minutes",
            "journey_id": journey_id,
            "user_id": user_id,
            "total_seats": len(holds),
            "holds": holds
        }), 201

    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({"error": "Invalid input data"}), 400

    except Exception:
        db.session.rollback()
        app.logger.exception("Multi-seat reservation failed")
        return jsonify({"error": "Could not reserve seats"}), 500


@app.route("/api/journeys/search", methods=["GET"])
def search_journeys():
    source = request.args.get("source", "").strip()
    destination = request.args.get("destination", "").strip()
    travel_date = request.args.get("date", "").strip()

    if not source or not destination or not travel_date:
        return jsonify({
            "error": "Source, destination and date are required"
        }), 400

    try:
        date.fromisoformat(travel_date)

        result = db.session.execute(
            text("""select j.journey_id,j.bus_id,b.bus_no,r.source,r.destination,j.dept_time,j.arrival_time
                from journeys j join buses b on b.bus_id = j.bus_id join routes r on r.route_id = j.route_id
                where lower(r.source) = lower(:source) and lower(r.destination) = lower(:destination) and j.dept_time >= cast(:travel_date as date) and j.dept_time < cast(:travel_date as date) + interval '1 day'
                and j.status = 'SCHEDULED' order by j.dept_time
            """),
            {
                "source": source,
                "destination": destination,
                "travel_date": travel_date
            }
        ).fetchall()

        journeys = [
            {
                "journey_id": row.journey_id,
                "bus_id": row.bus_id,
                "bus_no": row.bus_no,
                "source": row.source,
                "destination": row.destination,
                "departure": row.dept_time.isoformat(),
                "arrival": row.arrival_time.isoformat()
            }
            for row in result
        ]

        return jsonify({
            "travel_date": travel_date,
            "total_journeys": len(journeys),
            "journeys": journeys
        }), 200

    except ValueError:
        return jsonify({
            "error": "Date must be in YYYY-MM-DD format"
        }), 400

    except Exception:
        db.session.rollback()
        app.logger.exception("Journey search failed")
        return jsonify({
            "error": "Could not search journeys"
        }), 500


@app.route("/api/bookings", methods=["POST"])
def confirm_booking():
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "JSON data is required"}), 400

        user_id = data.get("user_id")
        journey_id = data.get("journey_id")
        hold_ids = data.get("hold_ids")

        if type(user_id) is not int or user_id <= 0:
            return jsonify({"error": "Invalid user_id"}), 400

        if type(journey_id) is not int or journey_id <= 0:
            return jsonify({"error": "Invalid journey_id"}), 400

        if not isinstance(hold_ids, list) or not hold_ids:
            return jsonify({"error": "hold_ids must be a non-empty list"}), 400

        if len(hold_ids) > 40:
            return jsonify({"error": "Maximum 40 seats can be booked"}), 400

        if any(type(h) is not int or h <= 0 for h in hold_ids):
            return jsonify({"error": "Invalid hold IDs"}), 400

        if len(set(hold_ids)) != len(hold_ids):
            return jsonify({"error": "Duplicate hold IDs"}), 400

        # Lock journey to prevent alteration during booking
        journey = db.session.execute(
            text("""
                select journey_id, bus_id, status
                from journeys
                where journey_id = :journey_id
                for share
            """),
            {"journey_id": journey_id}
        ).first()

        if not journey:
            db.session.rollback()
            return jsonify({"error": "Journey not found"}), 404

        if journey.status != "SCHEDULED":
            db.session.rollback()
            return jsonify({"error": "Journey is not available"}), 409

        # Lock all requested holds
        holds = db.session.execute(
            text("""
                select hold_id, user_id, bus_id, journey_id,
                       seat_id, expire_at, hold_status
                from seat_holds
                where hold_id in :hold_ids
                order by seat_id
                for update
            """).bindparams(bindparam("hold_ids", expanding=True)),
            {"hold_ids": hold_ids}
        ).fetchall()

        if len(holds) != len(hold_ids):
            db.session.rollback()
            return jsonify({"error": "One or more holds do not exist"}), 404

        for hold in holds:
            if hold.user_id != user_id:
                db.session.rollback()
                return jsonify({"error": "Hold does not belong to this user"}), 403

            if hold.journey_id != journey_id or hold.bus_id != journey.bus_id:
                db.session.rollback()
                return jsonify({"error": "Hold belongs to another journey"}), 409

            if hold.hold_status != "ACTIVE":
                db.session.rollback()
                return jsonify({"error": "Hold is no longer active"}), 409

        expired_ids = db.session.execute(
            text("""
                select hold_id
                from seat_holds
                where hold_id in :hold_ids
                  and expire_at <= now()
            """).bindparams(bindparam("hold_ids", expanding=True)),
            {"hold_ids": hold_ids}
        ).scalars().all()

        if expired_ids:
            db.session.execute(
                text("""
                    update seat_holds
                    set hold_status = 'EXPIRED'
                    where hold_id in :expired_ids
                """).bindparams(bindparam("expired_ids", expanding=True)),
                {"expired_ids": expired_ids}
            )
            db.session.commit()

            return jsonify({
                "error": "One or more holds have expired. Please select seats again.",
                "expired_hold_ids": expired_ids
            }), 409

        seat_ids = sorted(hold.seat_id for hold in holds)

        locked_seats = db.session.execute(
            text("""
                select seat_id
                from seats
                where seat_id in :seat_ids
                  and bus_id = :bus_id
                  and seat_status = 'ACTIVE'
                order by seat_id
                for update
            """).bindparams(bindparam("seat_ids", expanding=True)),
            {
                "seat_ids": seat_ids,
                "bus_id": journey.bus_id
            }
        ).scalars().all()

        if len(locked_seats) != len(seat_ids):
            db.session.rollback()
            return jsonify({"error": "One or more seats are unavailable"}), 409

        # Check for existing confirmed bookings
        existing = db.session.execute(
            text("""
                select seat_id
                from bookings
                where journey_id = :journey_id
                  and booking_status = 'CONFIRMED'
                  and seat_id in :seat_ids
            """).bindparams(bindparam("seat_ids", expanding=True)),
            {
                "journey_id": journey_id,
                "seat_ids": seat_ids
            }
        ).fetchall()

        if existing:
            db.session.rollback()
            return jsonify({"error": "One or more seats are already booked"}), 409

        bookings = []

        for hold in holds:
            result = db.session.execute(
                text("""insert into bookings (user_id,bus_id,journey_id,seat_id,booking_status,booking_time)
                    values (:user_id,:bus_id,:journey_id,:seat_id,'CONFIRMED',now())
                    returning booking_id, seat_id
                """),
                {
                    "user_id": user_id,
                    "bus_id": journey.bus_id,
                    "journey_id": journey_id,
                    "seat_id": hold.seat_id
                }
            ).first()

            bookings.append({
                "booking_id": result.booking_id,
                "seat_id": result.seat_id
            })

        db.session.execute(
            text("""
                update seat_holds
                set hold_status = 'CONVERTED'
                where hold_id in :hold_ids
            """).bindparams(bindparam("hold_ids", expanding=True)),
            {"hold_ids": hold_ids}
        )

        db.session.commit()

        return jsonify({
            "message": "Booking confirmed successfully",
            "user_id": user_id,
            "journey_id": journey_id,
            "total_seats": len(bookings),
            "bookings": bookings
        }), 201

    except Exception:
        db.session.rollback()
        app.logger.exception("Booking confirmation failed")

        return jsonify({
            "error": "Could not confirm booking"
        }), 500

@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "JSON data is required"}), 400

        user_id = data.get("user_id")

        if type(user_id) is not int or user_id <= 0:
            return jsonify({"error": "Invalid user_id"}), 400

        # Lock the booking and retrieve its journey
        booking = db.session.execute(
            text("""select b.booking_id,b.user_id,b.bus_id,b.journey_id,b.seat_id,b.booking_status,j.dept_time
                from bookings b join journeys j on j.journey_id = b.journey_id where b.booking_id = :booking_id
                for update of b
            """),
            {"booking_id": booking_id}
        ).first()

        if not booking:
            db.session.rollback()
            return jsonify({"error": "Booking not found"}), 404

        if booking.user_id != user_id:
            db.session.rollback()
            return jsonify({
                "error": "You cannot cancel another customer's booking"
            }), 403

        if booking.booking_status != "CONFIRMED":
            db.session.rollback()
            return jsonify({
                "error": "Booking is already cancelled or unavailable"
            }), 409

        current_time = db.session.execute(
            text("select now()")
        ).scalar()

        if booking.dept_time <= current_time:
            db.session.rollback()
            return jsonify({
                "error": "Cannot cancel a journey that has already departed"
            }), 409

        db.session.execute(
            text("""
                select seat_id
                from seats
                where seat_id = :seat_id
                  and bus_id = :bus_id
                for update
            """),
            {
                "seat_id": booking.seat_id,
                "bus_id": booking.bus_id
            }
        )

        db.session.execute(text("""update bookings set booking_status = 'CANCELLED',cancel_time = now() where booking_id = :booking_id"""),
            {"booking_id": booking_id}
        )

        db.session.commit()

        return jsonify({
            "message": "Ticket cancelled successfully",
            "booking_id": booking_id,
            "journey_id": booking.journey_id,
            "seat_id": booking.seat_id,
            "booking_status": "CANCELLED"
        }), 200

    except Exception:
        db.session.rollback()
        app.logger.exception("Ticket cancellation failed")

        return jsonify({
            "error": "Could not cancel ticket"
        }), 500

@app.route("/api/users/<int:user_id>/bookings", methods=["GET"])
def get_user_bookings(user_id):
    try:
        user = db.session.execute(
            text("""
                select user_id
                from users
                where user_id = :user_id
            """),
            {"user_id": user_id}
        ).first()

        if not user:
            return jsonify({
                "error": "User not found"
            }), 404

        result = db.session.execute(
            text("""select b.booking_id,b.user_id,b.journey_id,b.bus_id,bus.bus_no,b.seat_id,s.seat_number,
                    r.source,r.destination,j.dept_time,j.arrival_time,b.booking_status,b.booking_time,b.cancel_time
                from bookings b join journeys j on j.journey_id = b.journey_id
                join buses bus on bus.bus_id = b.bus_id join seats s on s.seat_id = b.seat_id and s.bus_id = b.bus_id
                join routes r on r.route_id = j.route_id
                where b.user_id = :user_id order by b.booking_time desc """),
            {"user_id": user_id}
        ).fetchall()

        bookings = []

        for row in result:
            bookings.append({
                "booking_id": row.booking_id,
                "journey_id": row.journey_id,
                "bus_id": row.bus_id,
                "bus_number": row.bus_no,
                "seat_id": row.seat_id,
                "seat_number": row.seat_number,
                "source": row.source,
                "destination": row.destination,
                "departure": row.dept_time.isoformat(),
                "arrival": row.arrival_time.isoformat(),
                "booking_status": row.booking_status,
                "booking_time": row.booking_time.isoformat(),
                "cancel_time": (
                    row.cancel_time.isoformat()
                    if row.cancel_time else None
                )
            })

        return jsonify({
            "user_id": user_id,
            "total_bookings": len(bookings),
            "bookings": bookings
        }), 200

    except Exception:
        db.session.rollback()
        app.logger.exception("Booking history retrieval failed")

        return jsonify({
            "error": "Could not retrieve booking history"
        }), 500


@app.route("/api/visitors", methods=["POST"])
def register_visitor():
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "JSON data is required"}), 400

        session_id = data.get("session_id")

        if not isinstance(session_id, str) or not session_id.strip():
            return jsonify({"error": "Valid session_id is required"}), 400

        session_id = session_id.strip()

        if len(session_id) > 150:
            return jsonify({"error": "Session ID is too long"}), 400

        result = db.session.execute(
            text("""
                insert into visitor_sessions (
                    session_id,
                    first_seen,
                    last_seen,
                    visit_count
                )
                values (
                    :session_id,
                    now(),
                    now(),
                    1
                )
                on conflict (session_id)
                do update set
                    last_seen = now(),
                    visit_count = visitor_sessions.visit_count + 1
                returning visitor_id, session_id,
                          first_seen, last_seen, visit_count
            """),
            {"session_id": session_id}
        ).first()

        db.session.commit()

        return jsonify({
            "message": "Visitor session registered successfully",
            "visitor_id": result.visitor_id,
            "session_id": result.session_id,
            "first_seen": result.first_seen.isoformat(),
            "last_seen": result.last_seen.isoformat(),
            "visit_count": result.visit_count
        }), 200

    except Exception:
        db.session.rollback()
        app.logger.exception("Visitor registration failed")

        return jsonify({
            "error": "Could not register visitor"
        }), 500

@app.route("/api/visitors/count", methods=["GET"])
def get_visitor_count():
    try:
        result = db.session.execute(
            text("""
                select
                    count(*) as unique_visitors,
                    coalesce(sum(visit_count), 0) as total_visits
                from visitor_sessions
            """)
        ).first()

        return jsonify({
            "unique_visitors": result.unique_visitors,
            "total_visits": result.total_visits
        }), 200

    except Exception:
        db.session.rollback()
        app.logger.exception("Visitor count retrieval failed")

        return jsonify({
            "error": "Could not retrieve visitor count"
        }), 500


if __name__ == '__main__':
    app.run(debug=True)
        