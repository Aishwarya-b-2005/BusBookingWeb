# from flask import Flask,jsonify
# from sqlalchemy import text
# from database import db,get_database_url

# app = Flask(__name__)
# app.config["SQLALCHEMY_DATABASE_URI"] = get_database_url()
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# db.init_app(app)

# @app.route("/")
# def home():
#     return jsonify({
#         "msg":"Welcome to busflow api",
#         "status":"running"
#     })

# if __name__ == '__main__':
#     app.run()


from flask import Flask,jsonify,request
from sqlalchemy import text
from datetime import datetime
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

@app.route("/api/route",methods = ['POST'])
def create_route():
    data = request.get_json()
    if not data:
        return jsonify({"error: json data is required"}),400
    source = data.get("source","").strip()
    destionation = data.get("destination","").strip()

    if source.casefold() == destionation.casefold():
        return jsonify({"error: source and destination cannot be same"}),400
    if not source or not destionation:
        return jsonify("error: source and destination is required"),400

    try:
        existing_route = db.session.execute(text('''
            select route_id from routes where lower(source) = lower(:source) and lower(destination) = lower(:destination)
        '''),{
            "source":source,"destination":destionation
        }).first()

        if existing_route:
            return jsonify({"error: this route already exists"}),409
        
        result = db.session.execute(text('''
            insert into routes(source,destination) values(:source,:destination) returning route_id,source,destination
        '''),{  
            'source':source,
            'destination': destionation
        }).first()

        db.session.commit()
        return jsonify({"message": "Route created successfully",
            "route": dict(result)}),201
    except Exception:
        db.session.rollback()
        app.logger.exception("route creation failed")
        return jsonify({"Error: couldnt create route...."}),500

@app.route("/api/routes",methods = ['GET'])
def get_route():
    result = db.session.execute(text('''
        select route_id,source,destination,created_at from routes order by route_id
    '''))
    routes = [dict(row._mapping) for row in result]
    return jsonify(routes)

@app.route("/api/journeys",methods = ['POST'])
def create_journey():
    data = request.get_data()
    if not data:
        return jsonify({"error: journey data required"}),400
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
                "error": "Both timestamps must include a timezone offset"
            }), 400
        if arrival_time <= dept_time:
            return jsonify({"error: arrival time lesser than departure time"}),400
        
        bus = db.session.execute(text('''
            select bus_id from buses where bus_id = :bus_id and bus_status = 'ACTIVE'
        '''),{
            "bus_id":bus_id
        }).first()

        if not bus:
            return jsonify({"error: bus does not exists or inactive "}),400
        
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
            insert into journey(bus_id,route_id,dept_time,arrival_time) values(:bus_id,:route_id,:dept_values,:arrival_time)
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

if __name__ == '__main__':
    app.run(debug=True)
