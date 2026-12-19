# from flask import Blueprint, request, jsonify, session
# from functools import wraps
# from werkzeug.security import check_password_hash
# from sqlalchemy import text
# from backend.activity_logger import log_activity
# from .database import db

# admin_bp = Blueprint("admin", __name__)


# def admin_required(func):
#     @wraps(func)
#     def wrapper(*args, **kwargs):

#         admin_id = session.get("admin_id")

#         if not admin_id:
#             return jsonify({
#                 "error": "Admin login required"
#             }), 401

#         # Verify that the admin account is still active
#         admin = db.session.execute(
#             text("""
#                 select admin_id
#                 from admins
#                 where admin_id = :admin_id
#                   and acc_status = 'ACTIVE'
#             """),
#             {"admin_id": admin_id}
#         ).first()

#         if not admin:
#             session.pop("admin_id", None)
#             session.pop("admin_name", None)

#             return jsonify({
#                 "error": "Admin account is inactive or unavailable"
#             }), 403

#         return func(*args, **kwargs)

#     return wrapper


# # -----------------------------------------
# # ADMIN LOGIN
# # -----------------------------------------

# @admin_bp.route("/api/admin/login", methods=["POST"])
# def admin_login():

#     try:
#         data = request.get_json()

#         if not data:
#             return jsonify({
#                 "error": "JSON data is required"
#             }), 400

#         admin_name = data.get("admin_name")
#         password = data.get("password")

#         if not admin_name or not password:
#             return jsonify({
#                 "error": "Admin name and password are required"
#             }), 400

#         admin = db.session.execute(
#             text("""
#                 select admin_id, admin_name, pwd_hash, acc_status
#                 from admins
#                 where admin_name = :admin_name
#             """),
#             {"admin_name": admin_name}
#         ).first()

#         if not admin:
#             return jsonify({
#                 "error": "Invalid username or password"
#             }), 401

#         if admin.acc_status != "ACTIVE":
#             return jsonify({
#                 "error": "Admin account is inactive"
#             }), 403

#         if not check_password_hash(admin.pwd_hash, password):
#             return jsonify({
#                 "error": "Invalid username or password"
#             }), 401

#         # Start a fresh authenticated session
#         session.clear()
#         session["admin_id"] = admin.admin_id
#         session["admin_name"] = admin.admin_name

#         log_activity(
#             event="ADMIN_LOGIN",
#             user_id=admin.admin_id,
#             details={
#                 "admin_name": admin.admin_name
#             }
#         )

#         return jsonify({
#             "message": "Admin login successful",
#             "admin_id": admin.admin_id,
#             "admin_name": admin.admin_name
#         }), 200

#     except Exception:
#         db.session.rollback()
#         return jsonify({
#             "error": "Could not process admin login"
#         }), 500


# # -----------------------------------------
# # ADMIN LOGOUT
# # -----------------------------------------

# @admin_bp.route("/api/admin/logout", methods=["POST"])
# @admin_required
# def admin_logout():
#     admin_id = session.get("admin_id")
#     session.pop("admin_id", None)
#     session.pop("admin_name", None)
#     log_activity(
#         event="ADMIN_LOGOUT",
#         user_id=admin_id,
#         details={
#             "message": "Admin logged out"
#         }
#     )
#     return jsonify({
#         "message": "Admin logged out successfully"
#     }), 200


# # -----------------------------------------
# # JOURNEY OCCUPANCY
# # -----------------------------------------

# @admin_bp.route("/api/admin/journeys/occupancy", methods=["GET"])
# @admin_required
# def get_journey_occupancy():

#     try:
#         result = db.session.execute(
#             text("""
#                 select
#                     j.journey_id,
#                     j.bus_id,
#                     bus.bus_no,
#                     j.route_id,
#                     r.source,
#                     r.destination,
#                     j.dept_time,
#                     j.arrival_time,

#                     (
#                         select count(*)
#                         from seats s
#                         where s.bus_id = j.bus_id
#                           and s.seat_status = 'ACTIVE'
#                     ) as total_seats,

#                     (
#                         select count(*)
#                         from bookings b
#                         join seats s
#                           on s.seat_id = b.seat_id
#                          and s.bus_id = b.bus_id
#                         where b.journey_id = j.journey_id
#                           and b.booking_status = 'CONFIRMED'
#                           and s.seat_status = 'ACTIVE'
#                     ) as confirmed_bookings

#                 from journeys j
#                 join buses bus
#                     on bus.bus_id = j.bus_id
#                 join routes r
#                     on r.route_id = j.route_id

#                 where j.status = 'SCHEDULED'
#                 order by j.dept_time, j.journey_id
#             """)
#         ).fetchall()

#         journeys = []

#         for row in result:

#             total_seats = row.total_seats
#             confirmed = row.confirmed_bookings

#             load_factor = (
#                 confirmed / total_seats
#                 if total_seats > 0 else 0
#             )

#             journeys.append({
#                 "journey_id": row.journey_id,
#                 "bus_id": row.bus_id,
#                 "bus_number": row.bus_no,
#                 "route_id": row.route_id,
#                 "source": row.source,
#                 "destination": row.destination,
#                 "travel_date": row.dept_time.date().isoformat(),
#                 "departure": row.dept_time.isoformat(),
#                 "arrival": row.arrival_time.isoformat(),
#                 "total_seats": total_seats,
#                 "confirmed_bookings": confirmed,
#                 "available_seats": total_seats - confirmed,
#                 "load_factor": round(load_factor, 4),
#                 "load_percentage": round(load_factor * 100, 2)
#             })

#         return jsonify({
#             "total_journeys": len(journeys),
#             "journeys": journeys
#         }), 200

#     except Exception:
#         db.session.rollback()
#         return jsonify({
#             "error": "Could not retrieve journey occupancy"
#         }), 500


# # -----------------------------------------
# # BUS OPERATION HISTORY
# # -----------------------------------------

# @admin_bp.route("/api/admin/operations", methods=["GET"])
# @admin_required
# def get_admin_operations():

#     try:
#         result = db.session.execute(
#             text("""
#                 select
#                     operation_id,
#                     operation_type,
#                     admin_id,
#                     operation_status,
#                     created_at,
#                     completed_at,
#                     details
#                 from bus_operations
#                 order by created_at desc
#             """)
#         ).fetchall()

#         operations = []

#         for row in result:
#             operations.append({
#                 "operation_id": row.operation_id,
#                 "operation_type": row.operation_type,
#                 "admin_id": row.admin_id,
#                 "operation_status": row.operation_status,
#                 "created_at": row.created_at.isoformat(),
#                 "completed_at": (
#                     row.completed_at.isoformat()
#                     if row.completed_at else None
#                 ),
#                 "details": row.details
#             })

#         return jsonify({
#             "total_operations": len(operations),
#             "operations": operations
#         }), 200

#     except Exception:
#         db.session.rollback()
#         return jsonify({
#             "error": "Could not retrieve admin operations"
#         }), 500

# @admin_bp.route("/api/admin/merge-journeys", methods=["POST"])
# @admin_required
# def merge_journeys():

#     import json

#     data = request.get_json(silent=True) or {}

#     source_id = data.get("source_journey_id")
#     target_id = data.get("target_journey_id")

#     # -----------------------------------------
#     # INPUT VALIDATION
#     # -----------------------------------------

#     if source_id is None or target_id is None:
#         return jsonify({
#             "error": "Both source_journey_id and target_journey_id are required"
#         }), 400

#     try:
#         source_id = int(source_id)
#         target_id = int(target_id)
#     except (ValueError, TypeError):
#         return jsonify({
#             "error": "Journey IDs must be valid integers"
#         }), 400

#     if source_id <= 0 or target_id <= 0:
#         return jsonify({
#             "error": "Journey IDs must be positive"
#         }), 400

#     if source_id == target_id:
#         return jsonify({
#             "error": "Source and target journeys must be different"
#         }), 400

#     admin_id = session.get("admin_id")
#     operation_id = None

#     # =========================================
#     # TRANSACTION 1: VALIDATE AND START ALTERATION
#     # =========================================

#     try:

#         # Lock both journeys in ascending ID order.
#         journeys = db.session.execute(
#             text("""
#                 select
#                     journey_id,
#                     bus_id,
#                     route_id,
#                     dept_time,
#                     arrival_time,
#                     status
#                 from journeys
#                 where journey_id in (:source_id, :target_id)
#                 order by journey_id
#                 for update
#             """),
#             {
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         ).fetchall()

#         if len(journeys) != 2:
#             raise ValueError(
#                 "Source or target journey does not exist"
#             )

#         journey_map = {
#             row.journey_id: row
#             for row in journeys
#         }

#         source = journey_map[source_id]
#         target = journey_map[target_id]

#         # Both journeys must be scheduled.
#         if (
#             source.status != "SCHEDULED"
#             or target.status != "SCHEDULED"
#         ):
#             raise ValueError(
#                 "Both journeys must have SCHEDULED status"
#             )

#         # Check route and timings.
#         if (
#             source.route_id != target.route_id
#             or source.dept_time != target.dept_time
#             or source.arrival_time != target.arrival_time
#         ):
#             raise ValueError(
#                 "Journeys must have the same route, "
#                 "departure time and arrival time"
#             )

#         # -----------------------------------------
#         # CHECK SOURCE OCCUPANCY
#         # -----------------------------------------

#         source_stats = db.session.execute(
#             text("""
#                 select
#                     (
#                         select count(*)
#                         from seats
#                         where bus_id = :bus_id
#                           and seat_status = 'ACTIVE'
#                     ) as total_seats,

#                     (
#                         select count(*)
#                         from bookings
#                         where journey_id = :journey_id
#                           and booking_status = 'CONFIRMED'
#                     ) as confirmed_bookings
#             """),
#             {
#                 "bus_id": source.bus_id,
#                 "journey_id": source_id
#             }
#         ).first()

#         total_seats = source_stats.total_seats
#         confirmed_bookings = source_stats.confirmed_bookings

#         if total_seats == 0:
#             raise ValueError(
#                 "Source journey has no active seats"
#             )

#         load_factor = confirmed_bookings / total_seats

#         if load_factor >= 0.20:
#             raise ValueError(
#                 f"Source journey occupancy is "
#                 f"{load_factor * 100:.2f}%. "
#                 "It must be below 20%."
#             )

#         # -----------------------------------------
#         # CHECK ACTIVE SEAT HOLDS
#         # -----------------------------------------

#         active_holds = db.session.execute(
#             text("""
#                 select count(*)
#                 from seat_holds
#                 where journey_id in (:source_id, :target_id)
#                   and hold_status = 'ACTIVE'
#                   and expire_at > current_timestamp
#             """),
#             {
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         ).scalar_one()

#         if active_holds > 0:
#             raise ValueError(
#                 f"Cannot merge journeys. "
#                 f"{active_holds} active seat hold(s) exist."
#             )

#         # -----------------------------------------
#         # CREATE OPERATION RECORD
#         # -----------------------------------------

#         operation_id = db.session.execute(
#             text("""
#                 insert into bus_operations (
#                     operation_type,
#                     admin_id,
#                     operation_status,
#                     details
#                 )
#                 values (
#                     'MERGE_JOURNEYS',
#                     :admin_id,
#                     'STARTED',
#                     cast(:details as jsonb)
#                 )
#                 returning operation_id
#             """),
#             {
#                 "admin_id": admin_id,
#                 "details": json.dumps({
#                     "source_journey_id": source_id,
#                     "target_journey_id": target_id,
#                     "source_load_factor": round(load_factor, 4),
#                     "confirmed_bookings_before_merge": confirmed_bookings
#                 })
#             }
#         ).scalar_one()

#         # Record source and target journeys.
#         db.session.execute(
#             text("""
#                 insert into bus_operation_journeys (
#                     operation_id,
#                     journey_id,
#                     journey_role
#                 )
#                 values
#                     (:operation_id, :source_id, 'SOURCE'),
#                     (:operation_id, :target_id, 'TARGET')
#             """),
#             {
#                 "operation_id": operation_id,
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         )

#         # Set both journeys to alteration status.
#         db.session.execute(
#             text("""
#                 update journeys
#                 set status = 'ALTERATION_IN_PROGRESS'
#                 where journey_id in (:source_id, :target_id)
#             """),
#             {
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         )

#         # Commit so customers can see the alteration status.
#         db.session.commit()

#     except ValueError as error:

#         db.session.rollback()

#         return jsonify({
#             "error": str(error)
#         }), 409

#     except Exception as error:

#         import traceback
#         traceback.print_exc()

#         db.session.rollback()

#         return jsonify({
#             "error": "Could not start journey alteration",
#             "reason": str(error)
#         }), 500

#     # =========================================
#     # TRANSACTION 2: TRANSFER BOOKINGS
#     # =========================================

#     try:

#         # Lock both journeys again.
#         journeys = db.session.execute(
#             text("""
#                 select
#                     journey_id,
#                     bus_id,
#                     route_id,
#                     dept_time,
#                     arrival_time,
#                     status
#                 from journeys
#                 where journey_id in (:source_id, :target_id)
#                 order by journey_id
#                 for update
#             """),
#             {
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         ).fetchall()

#         if len(journeys) != 2:
#             raise Exception(
#                 "Could not retrieve both journeys during merge"
#             )

#         journey_map = {
#             row.journey_id: row
#             for row in journeys
#         }

#         source = journey_map[source_id]
#         target = journey_map[target_id]

#         if (
#             source.status != "ALTERATION_IN_PROGRESS"
#             or target.status != "ALTERATION_IN_PROGRESS"
#         ):
#             raise Exception(
#                 "Journey alteration status changed unexpectedly"
#             )

#         # -----------------------------------------
#         # FETCH SOURCE BOOKINGS
#         # -----------------------------------------

#         source_bookings = db.session.execute(
#             text("""
#                 select
#                     booking_id,
#                     user_id,
#                     bus_id,
#                     seat_id,
#                     journey_id
#                 from bookings
#                 where journey_id = :source_id
#                   and booking_status = 'CONFIRMED'
#                 order by booking_id
#                 for update
#             """),
#             {
#                 "source_id": source_id
#             }
#         ).fetchall()

#         # -----------------------------------------
#         # FIND AVAILABLE TARGET SEATS
#         # -----------------------------------------

#         target_seats = db.session.execute(
#             text("""
#                 select s.seat_id
#                 from seats s

#                 where s.bus_id = :target_bus_id
#                   and s.seat_status = 'ACTIVE'

#                   and not exists (
#                       select 1
#                       from bookings b
#                       where b.journey_id = :target_id
#                         and b.seat_id = s.seat_id
#                         and b.booking_status = 'CONFIRMED'
#                   )

#                   and not exists (
#                       select 1
#                       from seat_holds h
#                       where h.journey_id = :target_id
#                         and h.seat_id = s.seat_id
#                         and h.hold_status = 'ACTIVE'
#                         and h.expire_at > current_timestamp
#                   )

#                 order by s.seat_id
#                 for update of s
#             """),
#             {
#                 "target_bus_id": target.bus_id,
#                 "target_id": target_id
#             }
#         ).fetchall()

#         if len(target_seats) < len(source_bookings):
#             raise Exception(
#                 "Target journey does not have enough available seats"
#             )

#         # -----------------------------------------
#         # TRANSFER BOOKINGS
#         # -----------------------------------------

#         transfer_history = []

#         for index, booking in enumerate(source_bookings):

#             new_seat_id = target_seats[index].seat_id

#             db.session.execute(
#                 text("""
#                     update bookings
#                     set
#                         journey_id = :target_id,
#                         bus_id = :target_bus_id,
#                         seat_id = :new_seat_id
#                     where booking_id = :booking_id
#                       and booking_status = 'CONFIRMED'
#                 """),
#                 {
#                     "target_id": target_id,
#                     "target_bus_id": target.bus_id,
#                     "new_seat_id": new_seat_id,
#                     "booking_id": booking.booking_id
#                 }
#             )

#             transfer_history.append({
#                 "booking_id": booking.booking_id,
#                 "user_id": booking.user_id,
#                 "old_journey_id": source_id,
#                 "old_bus_id": booking.bus_id,
#                 "old_seat_id": booking.seat_id,
#                 "new_journey_id": target_id,
#                 "new_bus_id": target.bus_id,
#                 "new_seat_id": new_seat_id
#             })

#         # -----------------------------------------
#         # MARK SOURCE JOURNEY AS MERGED
#         # -----------------------------------------

#         db.session.execute(
#             text("""
#                 update journeys
#                 set
#                     status = 'MERGED',
#                     merged_into_journey_id = :target_id
#                 where journey_id = :source_id
#             """),
#             {
#                 "source_id": source_id,
#                 "target_id": target_id
#             }
#         )

#                 # -----------------------------------------
#         # DEACTIVATE SOURCE BUS IF NO OTHER
#         # SCHEDULED JOURNEYS EXIST
#         # -----------------------------------------

#         bus_deactivation = db.session.execute(
#             text("""
#                 update buses
#                 set bus_status = 'INACTIVE'
#                 where bus_id = :source_bus_id
#                   and bus_status = 'ACTIVE'

#                   and not exists (
#                       select 1
#                       from journeys j
#                       where j.bus_id = :source_bus_id
#                         and j.status in (
#                             'SCHEDULED',
#                             'ALTERATION_IN_PROGRESS'
#                         )
#                   )

#                 returning bus_id, bus_no
#             """),
#             {
#                 "source_bus_id": source.bus_id
#             }
#         ).first()

#         deactivated_bus = (
#             bus_deactivation.bus_no
#             if bus_deactivation else None
#         )
        
#         # Target journey becomes available again.
#         db.session.execute(
#             text("""
#                 update journeys
#                 set status = 'SCHEDULED'
#                 where journey_id = :target_id
#             """),
#             {
#                 "target_id": target_id
#             }
#         )

#         # -----------------------------------------
#         # COMPLETE OPERATION HISTORY
#         # -----------------------------------------

#         db.session.execute(
#             text("""
#                 update bus_operations
#                 set
#                     operation_status = 'COMPLETED',
#                     completed_at = current_timestamp,
#                     details = cast(:details as jsonb)
#                 where operation_id = :operation_id
#             """),
#             {
#                 "operation_id": operation_id,
#                 "details": json.dumps({
#                     "source_journey_id": source_id,
#                     "target_journey_id": target_id,
#                     "transferred_bookings": len(transfer_history),
#                     "booking_transfers": transfer_history,
#                     "deactivated_bus": deactivated_bus,
#                     "bus_status": (
#                         "INACTIVE" if deactivated_bus else "ACTIVE"
#                     )
#                 })
#             }
#         )

#         # Commit all booking transfers and status changes.
#         db.session.commit()

#         log_activity(
#             event="ADMIN_JOURNEY_MERGED",
#             user_id=admin_id,
#             details={
#                 "operation_id": operation_id,
#                 "source_journey_id": source_id,
#                 "target_journey_id": target_id,
#                 "transferred_bookings": len(transfer_history),
#                 "deactivated_bus": deactivated_bus
#             }
#         )

#         return jsonify({
#             "message": "Journeys merged successfully",
#             "operation_id": operation_id,
#             "source_journey_id": source_id,
#             "target_journey_id": target_id,
#             "transferred_bookings": len(transfer_history),
#             "source_status": "MERGED",
#             "target_status": "SCHEDULED",
#             "deactivated_bus": deactivated_bus,
#             "bus_status": (
#                 "INACTIVE" if deactivated_bus else "ACTIVE"
#             )
#         }), 200

#     # =========================================
#     # HANDLE MERGE FAILURE
#     # =========================================

#     except Exception as error:

#         import traceback
#         traceback.print_exc()

#         # Undo all changes made in transaction 2.
#         db.session.rollback()

#         # Restore journey statuses and mark operation failed.
#         try:

#             db.session.execute(
#                 text("""
#                     update journeys
#                     set status = 'SCHEDULED'
#                     where journey_id in (:source_id, :target_id)
#                       and status = 'ALTERATION_IN_PROGRESS'
#                 """),
#                 {
#                     "source_id": source_id,
#                     "target_id": target_id
#                 }
#             )

#             db.session.execute(
#                 text("""
#                     update bus_operations
#                     set
#                         operation_status = 'FAILED',
#                         completed_at = current_timestamp,
#                         details = cast(:details as jsonb)
#                     where operation_id = :operation_id
#                 """),
#                 {
#                     "operation_id": operation_id,
#                     "details": json.dumps({
#                         "source_journey_id": source_id,
#                         "target_journey_id": target_id,
#                         "error": str(error)
#                     })
#                 }
#             )

#             db.session.commit()

#         except Exception:

#             traceback.print_exc()
#             db.session.rollback()

#             return jsonify({
#                 "error": "Merge failed and recovery also failed",
#                 "reason": str(error),
#                 "operation_id": operation_id
#             }), 500

#         return jsonify({
#             "error": "Journey merge failed",
#             "reason": str(error),
#             "operation_id": operation_id
#         }), 500
from flask import Blueprint, request, jsonify, session
from functools import wraps
from werkzeug.security import check_password_hash
from sqlalchemy import text
from backend.activity_logger import log_activity
from .database import db

admin_bp = Blueprint("admin", __name__)


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        admin_id = session.get("admin_id")

        if not admin_id:
            return jsonify({
                "error": "Admin login required"
            }), 401

        # Verify that the admin account is still active
        admin = db.session.execute(
            text("""
                select admin_id
                from admins
                where admin_id = :admin_id
                  and acc_status = 'ACTIVE'
            """),
            {"admin_id": admin_id}
        ).first()

        if not admin:
            session.pop("admin_id", None)
            session.pop("admin_name", None)

            return jsonify({
                "error": "Admin account is inactive or unavailable"
            }), 403

        return func(*args, **kwargs)

    return wrapper


# -----------------------------------------
# ADMIN LOGIN
# -----------------------------------------

@admin_bp.route("/api/admin/login", methods=["POST"])
def admin_login():

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "JSON data is required"
            }), 400

        admin_name = data.get("admin_name")
        password = data.get("password")

        if not admin_name or not password:
            return jsonify({
                "error": "Admin name and password are required"
            }), 400

        admin = db.session.execute(
            text("""
                select admin_id, admin_name, pwd_hash, acc_status
                from admins
                where admin_name = :admin_name
            """),
            {"admin_name": admin_name}
        ).first()

        if not admin:
            return jsonify({
                "error": "Invalid username or password"
            }), 401

        if admin.acc_status != "ACTIVE":
            return jsonify({
                "error": "Admin account is inactive"
            }), 403

        if not check_password_hash(admin.pwd_hash, password):
            return jsonify({
                "error": "Invalid username or password"
            }), 401

        # Start a fresh authenticated session
        session.clear()
        session["admin_id"] = admin.admin_id
        session["admin_name"] = admin.admin_name

        log_activity(
            event="ADMIN_LOGIN",
            user_id=admin.admin_id,
            details={
                "admin_name": admin.admin_name
            }
        )

        return jsonify({
            "message": "Admin login successful",
            "admin_id": admin.admin_id,
            "admin_name": admin.admin_name
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Could not process admin login"
        }), 500


# -----------------------------------------
# ADMIN LOGOUT
# -----------------------------------------

@admin_bp.route("/api/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    admin_id = session.get("admin_id")
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    log_activity(
        event="ADMIN_LOGOUT",
        user_id=admin_id,
        details={
            "message": "Admin logged out"
        }
    )
    return jsonify({
        "message": "Admin logged out successfully"
    }), 200


# -----------------------------------------
# ADD BUS (ADMIN ONLY)
# -----------------------------------------

@admin_bp.route("/api/admin/buses", methods=["POST"])
@admin_required
def add_bus():
    data = request.get_json(silent=True) or {}
    try:
        capacity = int(data.get("capacity", 40))
        if capacity < 1 or capacity > 100:
            return jsonify({"error": "Capacity must be between 1 and 100"}), 400

        admin_id = session.get("admin_id")
        config = db.session.execute(
            text("select maximum_bus_count from system_config where config_id = 1 for update")
        ).first()
        if not config:
            db.session.rollback()
            return jsonify({"error": "System configuration not found"}), 500

        current_count = db.session.execute(
            text("select count(*) from buses")
        ).scalar_one()
        if current_count >= config.maximum_bus_count:
            db.session.rollback()
            return jsonify({"error": "Maximum fleet limit reached"}), 409

        requested_bus_no = str(data.get("bus_no", "")).strip()
        if requested_bus_no:
            if len(requested_bus_no) > 20:
                db.session.rollback()
                return jsonify({"error": "Bus number cannot exceed 20 characters"}), 400
            duplicate = db.session.execute(
                text("select 1 from buses where lower(bus_no) = lower(:bus_no)"),
                {"bus_no": requested_bus_no},
            ).first()
            if duplicate:
                db.session.rollback()
                return jsonify({"error": "Bus number already exists"}), 409
            bus_no = requested_bus_no
        else:
            # Find the next unused numeric BUS-### identifier.
            next_number = db.session.execute(text("""
                select coalesce(max((substring(bus_no from '[0-9]+'))::integer), 0) + 1
                from buses where bus_no ~ '^BUS-[0-9]+$'
            """)).scalar_one()
            bus_no = f"BUS-{int(next_number):03d}"

        bus = db.session.execute(
            text("""insert into buses (bus_no, capacity, bus_status)
                    values (:bus_no, :capacity, 'ACTIVE')
                    returning bus_id, bus_no, capacity, bus_status"""),
            {"bus_no": bus_no, "capacity": capacity},
        ).first()

        db.session.execute(
            text("""insert into seats (bus_id, seat_number, seat_type, seat_status)
                    select :bus_id, n::varchar, 'REGULAR', 'ACTIVE'
                    from generate_series(1, :capacity) as n"""),
            {"bus_id": bus.bus_id, "capacity": capacity},
        )

        operation = db.session.execute(
            text("""insert into bus_operations
                    (operation_type, admin_id, operation_status, completed_at, details)
                    values ('ADD_BUS', :admin_id, 'COMPLETED', now(),
                            jsonb_build_object('bus_id', :bus_id, 'bus_no', :bus_no, 'capacity', :capacity))
                    returning operation_id"""),
            {"admin_id": admin_id, "bus_id": bus.bus_id,
             "bus_no": bus.bus_no, "capacity": capacity},
        ).first()

        db.session.commit()
        log_activity("ADMIN_BUS_ADDED", user_id=admin_id,
                     details={"bus_id": bus.bus_id, "bus_no": bus.bus_no,
                              "capacity": capacity, "operation_id": operation.operation_id})
        return jsonify({"message": "Bus added successfully",
                        "bus": {"bus_id": bus.bus_id, "bus_no": bus.bus_no,
                                "capacity": bus.capacity, "bus_status": bus.bus_status},
                        "seats_created": capacity,
                        "operation_id": operation.operation_id}), 201
    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({"error": "Capacity must be a valid integer"}), 400
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not add bus"}), 500


# -----------------------------------------
# JOURNEY OCCUPANCY
# -----------------------------------------

@admin_bp.route("/api/admin/journeys/occupancy", methods=["GET"])
@admin_required
def get_journey_occupancy():

    try:
        result = db.session.execute(
            text("""
                select
                    j.journey_id,
                    j.bus_id,
                    bus.bus_no,
                    j.route_id,
                    r.source,
                    r.destination,
                    j.dept_time,
                    j.arrival_time,

                    (
                        select count(*)
                        from seats s
                        where s.bus_id = j.bus_id
                          and s.seat_status = 'ACTIVE'
                    ) as total_seats,

                    (
                        select count(*)
                        from bookings b
                        join seats s
                          on s.seat_id = b.seat_id
                         and s.bus_id = b.bus_id
                        where b.journey_id = j.journey_id
                          and b.booking_status = 'CONFIRMED'
                          and s.seat_status = 'ACTIVE'
                    ) as confirmed_bookings

                from journeys j
                join buses bus
                    on bus.bus_id = j.bus_id
                join routes r
                    on r.route_id = j.route_id

                where j.status = 'SCHEDULED'
                order by j.dept_time, j.journey_id
            """)
        ).fetchall()

        journeys = []

        for row in result:

            total_seats = row.total_seats
            confirmed = row.confirmed_bookings

            load_factor = (
                confirmed / total_seats
                if total_seats > 0 else 0
            )

            journeys.append({
                "journey_id": row.journey_id,
                "bus_id": row.bus_id,
                "bus_number": row.bus_no,
                "route_id": row.route_id,
                "source": row.source,
                "destination": row.destination,
                "travel_date": row.dept_time.date().isoformat(),
                "departure": row.dept_time.isoformat(),
                "arrival": row.arrival_time.isoformat(),
                "total_seats": total_seats,
                "confirmed_bookings": confirmed,
                "available_seats": total_seats - confirmed,
                "load_factor": round(load_factor, 4),
                "load_percentage": round(load_factor * 100, 2)
            })

        return jsonify({
            "total_journeys": len(journeys),
            "journeys": journeys
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Could not retrieve journey occupancy"
        }), 500


# -----------------------------------------
# BUS OPERATION HISTORY
# -----------------------------------------

@admin_bp.route("/api/admin/operations", methods=["GET"])
@admin_required
def get_admin_operations():

    try:
        result = db.session.execute(
            text("""
                select
                    operation_id,
                    operation_type,
                    admin_id,
                    operation_status,
                    created_at,
                    completed_at,
                    details
                from bus_operations
                order by created_at desc
            """)
        ).fetchall()

        operations = []

        for row in result:
            operations.append({
                "operation_id": row.operation_id,
                "operation_type": row.operation_type,
                "admin_id": row.admin_id,
                "operation_status": row.operation_status,
                "created_at": row.created_at.isoformat(),
                "completed_at": (
                    row.completed_at.isoformat()
                    if row.completed_at else None
                ),
                "details": row.details
            })

        return jsonify({
            "total_operations": len(operations),
            "operations": operations
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "error": "Could not retrieve admin operations"
        }), 500

@admin_bp.route("/api/admin/merge-journeys", methods=["POST"])
@admin_required
def merge_journeys():

    import json

    data = request.get_json(silent=True) or {}

    source_id = data.get("source_journey_id")
    target_id = data.get("target_journey_id")

    # -----------------------------------------
    # INPUT VALIDATION
    # -----------------------------------------

    if source_id is None or target_id is None:
        return jsonify({
            "error": "Both source_journey_id and target_journey_id are required"
        }), 400

    try:
        source_id = int(source_id)
        target_id = int(target_id)
    except (ValueError, TypeError):
        return jsonify({
            "error": "Journey IDs must be valid integers"
        }), 400

    if source_id <= 0 or target_id <= 0:
        return jsonify({
            "error": "Journey IDs must be positive"
        }), 400

    if source_id == target_id:
        return jsonify({
            "error": "Source and target journeys must be different"
        }), 400

    admin_id = session.get("admin_id")
    operation_id = None

    # =========================================
    # TRANSACTION 1: VALIDATE AND START ALTERATION
    # =========================================

    try:

        # Lock both journeys in ascending ID order.
        journeys = db.session.execute(
            text("""
                select
                    journey_id,
                    bus_id,
                    route_id,
                    dept_time,
                    arrival_time,
                    status
                from journeys
                where journey_id in (:source_id, :target_id)
                order by journey_id
                for update
            """),
            {
                "source_id": source_id,
                "target_id": target_id
            }
        ).fetchall()

        if len(journeys) != 2:
            raise ValueError(
                "Source or target journey does not exist"
            )

        journey_map = {
            row.journey_id: row
            for row in journeys
        }

        source = journey_map[source_id]
        target = journey_map[target_id]

        # Both journeys must be scheduled.
        if (
            source.status != "SCHEDULED"
            or target.status != "SCHEDULED"
        ):
            raise ValueError(
                "Both journeys must have SCHEDULED status"
            )

        # Check route and timings.
        if (
            source.route_id != target.route_id
            or source.dept_time != target.dept_time
            or source.arrival_time != target.arrival_time
        ):
            raise ValueError(
                "Journeys must have the same route, "
                "departure time and arrival time"
            )

        # -----------------------------------------
        # CHECK SOURCE OCCUPANCY
        # -----------------------------------------

        source_stats = db.session.execute(
            text("""
                select
                    (
                        select count(*)
                        from seats
                        where bus_id = :bus_id
                          and seat_status = 'ACTIVE'
                    ) as total_seats,

                    (
                        select count(*)
                        from bookings
                        where journey_id = :journey_id
                          and booking_status = 'CONFIRMED'
                    ) as confirmed_bookings
            """),
            {
                "bus_id": source.bus_id,
                "journey_id": source_id
            }
        ).first()

        total_seats = source_stats.total_seats
        confirmed_bookings = source_stats.confirmed_bookings

        if total_seats == 0:
            raise ValueError(
                "Source journey has no active seats"
            )

        load_factor = confirmed_bookings / total_seats

        if load_factor >= 0.20:
            raise ValueError(
                f"Source journey occupancy is "
                f"{load_factor * 100:.2f}%. "
                "It must be below 20%."
            )

        # -----------------------------------------
        # CHECK ACTIVE SEAT HOLDS
        # -----------------------------------------

        active_holds = db.session.execute(
            text("""
                select count(*)
                from seat_holds
                where journey_id in (:source_id, :target_id)
                  and hold_status = 'ACTIVE'
                  and expire_at > current_timestamp
            """),
            {
                "source_id": source_id,
                "target_id": target_id
            }
        ).scalar_one()

        if active_holds > 0:
            raise ValueError(
                f"Cannot merge journeys. "
                f"{active_holds} active seat hold(s) exist."
            )

        # -----------------------------------------
        # CREATE OPERATION RECORD
        # -----------------------------------------

        operation_id = db.session.execute(
            text("""
                insert into bus_operations (
                    operation_type,
                    admin_id,
                    operation_status,
                    details
                )
                values (
                    'MERGE_JOURNEYS',
                    :admin_id,
                    'STARTED',
                    cast(:details as jsonb)
                )
                returning operation_id
            """),
            {
                "admin_id": admin_id,
                "details": json.dumps({
                    "source_journey_id": source_id,
                    "target_journey_id": target_id,
                    "source_load_factor": round(load_factor, 4),
                    "confirmed_bookings_before_merge": confirmed_bookings
                })
            }
        ).scalar_one()

        # Record source and target journeys.
        db.session.execute(
            text("""
                insert into bus_operation_journeys (
                    operation_id,
                    journey_id,
                    journey_role
                )
                values
                    (:operation_id, :source_id, 'SOURCE'),
                    (:operation_id, :target_id, 'TARGET')
            """),
            {
                "operation_id": operation_id,
                "source_id": source_id,
                "target_id": target_id
            }
        )

        # Set both journeys to alteration status.
        db.session.execute(
            text("""
                update journeys
                set status = 'ALTERATION_IN_PROGRESS'
                where journey_id in (:source_id, :target_id)
            """),
            {
                "source_id": source_id,
                "target_id": target_id
            }
        )

        # Commit so customers can see the alteration status.
        db.session.commit()

    except ValueError as error:

        db.session.rollback()

        return jsonify({
            "error": str(error)
        }), 409

    except Exception as error:

        import traceback
        traceback.print_exc()

        db.session.rollback()

        return jsonify({
            "error": "Could not start journey alteration",
            "reason": str(error)
        }), 500

    # =========================================
    # TRANSACTION 2: TRANSFER BOOKINGS
    # =========================================

    try:

        # Lock both journeys again.
        journeys = db.session.execute(
            text("""
                select
                    journey_id,
                    bus_id,
                    route_id,
                    dept_time,
                    arrival_time,
                    status
                from journeys
                where journey_id in (:source_id, :target_id)
                order by journey_id
                for update
            """),
            {
                "source_id": source_id,
                "target_id": target_id
            }
        ).fetchall()

        if len(journeys) != 2:
            raise Exception(
                "Could not retrieve both journeys during merge"
            )

        journey_map = {
            row.journey_id: row
            for row in journeys
        }

        source = journey_map[source_id]
        target = journey_map[target_id]

        if (
            source.status != "ALTERATION_IN_PROGRESS"
            or target.status != "ALTERATION_IN_PROGRESS"
        ):
            raise Exception(
                "Journey alteration status changed unexpectedly"
            )

        # -----------------------------------------
        # FETCH SOURCE BOOKINGS
        # -----------------------------------------

        source_bookings = db.session.execute(
            text("""
                select
                    booking_id,
                    user_id,
                    bus_id,
                    seat_id,
                    journey_id
                from bookings
                where journey_id = :source_id
                  and booking_status = 'CONFIRMED'
                order by booking_id
                for update
            """),
            {
                "source_id": source_id
            }
        ).fetchall()

        # -----------------------------------------
        # FIND AVAILABLE TARGET SEATS
        # -----------------------------------------

        target_seats = db.session.execute(
            text("""
                select s.seat_id
                from seats s

                where s.bus_id = :target_bus_id
                  and s.seat_status = 'ACTIVE'

                  and not exists (
                      select 1
                      from bookings b
                      where b.journey_id = :target_id
                        and b.seat_id = s.seat_id
                        and b.booking_status = 'CONFIRMED'
                  )

                  and not exists (
                      select 1
                      from seat_holds h
                      where h.journey_id = :target_id
                        and h.seat_id = s.seat_id
                        and h.hold_status = 'ACTIVE'
                        and h.expire_at > current_timestamp
                  )

                order by s.seat_id
                for update of s
            """),
            {
                "target_bus_id": target.bus_id,
                "target_id": target_id
            }
        ).fetchall()

        if len(target_seats) < len(source_bookings):
            raise Exception(
                "Target journey does not have enough available seats"
            )

        # -----------------------------------------
        # TRANSFER BOOKINGS
        # -----------------------------------------

        transfer_history = []

        for index, booking in enumerate(source_bookings):

            new_seat_id = target_seats[index].seat_id

            db.session.execute(
                text("""
                    update bookings
                    set
                        journey_id = :target_id,
                        bus_id = :target_bus_id,
                        seat_id = :new_seat_id
                    where booking_id = :booking_id
                      and booking_status = 'CONFIRMED'
                """),
                {
                    "target_id": target_id,
                    "target_bus_id": target.bus_id,
                    "new_seat_id": new_seat_id,
                    "booking_id": booking.booking_id
                }
            )

            transfer_history.append({
                "booking_id": booking.booking_id,
                "user_id": booking.user_id,
                "old_journey_id": source_id,
                "old_bus_id": booking.bus_id,
                "old_seat_id": booking.seat_id,
                "new_journey_id": target_id,
                "new_bus_id": target.bus_id,
                "new_seat_id": new_seat_id
            })

        # -----------------------------------------
        # MARK SOURCE JOURNEY AS MERGED
        # -----------------------------------------

        db.session.execute(
            text("""
                update journeys
                set
                    status = 'MERGED',
                    merged_into_journey_id = :target_id
                where journey_id = :source_id
            """),
            {
                "source_id": source_id,
                "target_id": target_id
            }
        )

                # -----------------------------------------
        # DEACTIVATE SOURCE BUS IF NO OTHER
        # SCHEDULED JOURNEYS EXIST
        # -----------------------------------------

        bus_deactivation = db.session.execute(
            text("""
                update buses
                set bus_status = 'INACTIVE'
                where bus_id = :source_bus_id
                  and bus_status = 'ACTIVE'

                  and not exists (
                      select 1
                      from journeys j
                      where j.bus_id = :source_bus_id
                        and j.status in (
                            'SCHEDULED',
                            'ALTERATION_IN_PROGRESS'
                        )
                  )

                returning bus_id, bus_no
            """),
            {
                "source_bus_id": source.bus_id
            }
        ).first()

        deactivated_bus = (
            bus_deactivation.bus_no
            if bus_deactivation else None
        )
        
        # Target journey becomes available again.
        db.session.execute(
            text("""
                update journeys
                set status = 'SCHEDULED'
                where journey_id = :target_id
            """),
            {
                "target_id": target_id
            }
        )

        # -----------------------------------------
        # COMPLETE OPERATION HISTORY
        # -----------------------------------------

        db.session.execute(
            text("""
                update bus_operations
                set
                    operation_status = 'COMPLETED',
                    completed_at = current_timestamp,
                    details = cast(:details as jsonb)
                where operation_id = :operation_id
            """),
            {
                "operation_id": operation_id,
                "details": json.dumps({
                    "source_journey_id": source_id,
                    "target_journey_id": target_id,
                    "transferred_bookings": len(transfer_history),
                    "booking_transfers": transfer_history,
                    "deactivated_bus": deactivated_bus,
                    "bus_status": (
                        "INACTIVE" if deactivated_bus else "ACTIVE"
                    )
                })
            }
        )

        # Commit all booking transfers and status changes.
        db.session.commit()

        log_activity(
            event="ADMIN_JOURNEY_MERGED",
            user_id=admin_id,
            details={
                "operation_id": operation_id,
                "source_journey_id": source_id,
                "target_journey_id": target_id,
                "transferred_bookings": len(transfer_history),
                "deactivated_bus": deactivated_bus
            }
        )

        return jsonify({
            "message": "Journeys merged successfully",
            "operation_id": operation_id,
            "source_journey_id": source_id,
            "target_journey_id": target_id,
            "transferred_bookings": len(transfer_history),
            "source_status": "MERGED",
            "target_status": "SCHEDULED",
            "deactivated_bus": deactivated_bus,
            "bus_status": (
                "INACTIVE" if deactivated_bus else "ACTIVE"
            )
        }), 200

    # =========================================
    # HANDLE MERGE FAILURE
    # =========================================

    except Exception as error:

        import traceback
        traceback.print_exc()

        # Undo all changes made in transaction 2.
        db.session.rollback()

        # Restore journey statuses and mark operation failed.
        try:

            db.session.execute(
                text("""
                    update journeys
                    set status = 'SCHEDULED'
                    where journey_id in (:source_id, :target_id)
                      and status = 'ALTERATION_IN_PROGRESS'
                """),
                {
                    "source_id": source_id,
                    "target_id": target_id
                }
            )

            db.session.execute(
                text("""
                    update bus_operations
                    set
                        operation_status = 'FAILED',
                        completed_at = current_timestamp,
                        details = cast(:details as jsonb)
                    where operation_id = :operation_id
                """),
                {
                    "operation_id": operation_id,
                    "details": json.dumps({
                        "source_journey_id": source_id,
                        "target_journey_id": target_id,
                        "error": str(error)
                    })
                }
            )

            db.session.commit()

        except Exception:

            traceback.print_exc()
            db.session.rollback()

            return jsonify({
                "error": "Merge failed and recovery also failed",
                "reason": str(error),
                "operation_id": operation_id
            }), 500

        return jsonify({
            "error": "Journey merge failed",
            "reason": str(error),
            "operation_id": operation_id
        }), 500
