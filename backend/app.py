# from flask import Flask

# app = Flask(__name__)

# @app.route("/")
# def home():
#     return "Welcome to the Home Page"

# @app.route("/about")
# def about():
#     return "About Flask Routing"

# @app.route("/contact")
# def contact():
#     return "Contact Page"

# if __name__ == "__main__":
#     app.run()
# from flask import Flask

# app = Flask(__name__)

# # Use <username> instead of hardcoding "test"
# @app.route("/user/<username>")
# def user_profile(username):
#     return f"Welcome, {username}"

# if __name__ == "__main__":
#     app.run()

# from flask import Flask, url_for

# app = Flask(__name__)

# @app.route("/")
# def home():
#     return url_for("profile", username="alice")

# @app.route("/user/<username>")
# def profile(username):
#     return f"Profile: {username}"

# if __name__ == "__main__":
#     app.run()


from flask import Flask,jsonify
from sqlalchemy import text
from database import db,get_database_url

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = get_database_url()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

@app.route("/")
def home():
    return jsonify({
        "msg":"Welcome to busflow api",
        "status":"running"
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

if __name__ == '__main__':
    app.run()