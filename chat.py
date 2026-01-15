import time
import os
from hashlib import md5
from datetime import datetime
from flask import (
    Flask,
    request,
    session,
    url_for,
    redirect,
    render_template,
    abort,
    g,
    flash,
    jsonify,
)
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, User, Chatroom, Message
from sqlalchemy.sql import exists

import json

app = Flask(__name__)

# Configuration
# PER_PAGE = 30
DEBUG = True
SECRET_KEY = "development key" # Much secret, many wow

SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(app.root_path, "chat.db")

app.config.from_object(__name__)
# app.config.from_envvar("MINITWIT_SETTINGS", silent=True)

db.init_app(app)

@app.cli.command("initdb")
def initdb_command():
    """Creates the database tables."""
    db.drop_all()
    db.create_all()
    db.session.commit()
    print("Initialized the database.")
    
def get_user_id(username):
    """Convenience method to look up the id for a username."""
    rv = db.session.execute(db.select(User).where(User.username == username)).scalar()
    return rv.user_id if rv else None

@app.before_request
def before_request():
    g.user = None
    if "user_id" in session:
        g.user = db.session.execute(db.select(User).where(User.user_id == session["user_id"])).scalar()


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("home"))
    error = None
    if request.method == "POST":
        user = db.session.execute(db.select(User).where(User.username == request.form["username"])).scalar()
        # Why not check both individually?
        if user is None or not check_password_hash(user.pw_hash, request.form["password"]):
            error = "Invalid username/password combination"
        else:
            flash("You were logged in")
            session["user_id"] = user.user_id
            return redirect(url_for("home"))
    return render_template("login.html", error=error)

@app.route("/home", methods=["GET", "POST"])
def home():
    if not g.user:
        return redirect(url_for('login'))
    
    message = request.args.get("message")
    
    # The only case where we don't reset to 0 is when a mismatch occured
    if (message and message != "mismatch") or not message:
        g.user.cur_room = 0 # 0 for home
        db.session.commit()
    
    if message:
        if message == "deletion":
            flash("The room you were in was deleted. Sad face.")
        elif message == "mismatch":
            flash("It appears you entered another page. You may only be in one room at a time.")
            
    if request.method == "POST":
        # Delete the chatroom
        room_id = request.form["room_id"]
        if room_id:
            chatroom = Chatroom.query.get(room_id)
            if chatroom:
                db.session.delete(chatroom)
                db.session.commit()
                flash("Chatroom deleted successfully")
            else:
                flash("Failed to delete chatroom")
        else:
            flash("That action could not be completed")
                
    chatrooms = Chatroom.query.all()
    return render_template("home.html", user=g.user, chatrooms=chatrooms)

@app.route("/logout")
def logout():
    """Logs the user out."""
    g.user.cur_room = 0
    db.session.commit()
    flash("You were logged out")
    session.pop("user_id", None)
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET" and g.user:
        return redirect(url_for("home"))
    
    error = None
    if request.method == "POST":
        if not request.form["username"]:
            error = "You have to enter a username"
        elif not request.form["password"]:
            error = "You have to enter a password"
        elif request.form["password"] != request.form["password2"]:
            error = "The two passwords do not match"
        elif get_user_id(request.form["username"]) is not None:
            error = "The username is already taken"
        else:
            db.session.add(
                User(
                    request.form["username"],
                    generate_password_hash(request.form["password"]),
                )
            )
            db.session.commit()
            flash("You were successfully registered and can login now")
            return redirect(url_for("login"))
    return render_template("register.html", error=error)

@app.route('/room/', methods=["GET"])
def room():
    if not g.user:
        return redirect(url_for("login"))
    
    if g.user.cur_room and g.user.cur_room != 0:
        flash(f"You are already in room {g.user.cur_room}. Please leave the room to create a new room. You were redirected.")
        return redirect(url_for("room_with_id", room_id=g.user.cur_room))

    chatroom = Chatroom(g.user.user_id)
    db.session.add(chatroom)
    db.session.commit()
    
    g.user.cur_room = int(chatroom.room_id)
    db.session.commit()
    
    return redirect(url_for("room_with_id", room_id=chatroom.room_id))
        
@app.route('/room/<room_id>', methods=["GET", "POST"])
def room_with_id(room_id):

    # Make sure that room _id is valid
    room_exists = db.session.query(exists().where(Chatroom.room_id == room_id)).scalar()
    if not room_exists:
        return redirect(url_for("home"))
    
    if g.user.cur_room and g.user.cur_room != int(room_id):
        flash(f"You are already in room {g.user.cur_room}. Please leave the room to create a new room. You were redirected.")
        return redirect(url_for("room_with_id", room_id=g.user.cur_room))
    
    g.user.cur_room = int(room_id)
    db.session.commit()
            
    error = None
    if request.method == "POST":
        message_content = request.form.get("message", "").strip()
        message_time = int(request.form.get("lastPolledTime"))

        if not message_content:
            error = "No message body"
        elif not message_time:
            error = "No time"
        else:
            db.session.add(
                Message(
                    room_id,
                    message_content,
                    message_time, # Milliseconds
                )
            )
            db.session.commit()
    
    chatroom = db.session.execute(db.select(Chatroom).where(Chatroom.room_id == int(room_id))).scalar()
    return render_template("room.html", chatroom=chatroom, error = error)


@app.route("/new_item", methods=["POST"])
def add():

    room_id = int(request.form["room_id"])
    item = request.form["item"]
    lastPolledTime = request.form["lastPolledTime"]

    db.session.add(
        Message(
            room_id,
            item,
            int(lastPolledTime),
        )
    )
    db.session.commit()

    # Only getting new messages
    messages = db.session.scalars(
        db.select(Message).filter(Message.room_id == room_id, Message.datetime >= int(lastPolledTime))
    ).all()   
    
    items = [{"id": msg.message_id, "room_id": msg.room_id, "content": msg.message_content} for msg in messages]   
    return jsonify(items)
 
@app.route("/items/<int:room_id>/<int:timestamp>")
def get_items(room_id, timestamp):
    room_exists = db.session.query(
        exists().where(Chatroom.room_id == room_id)
    ).scalar()

    page_mismatch = g.user.cur_room != int(room_id)

    messages = db.session.scalars(
        db.select(Message).filter(Message.room_id == room_id, Message.datetime >= timestamp)
    ).all()

    items = [{"id": msg.message_id, "room_id": msg.room_id, "content": msg.message_content} for msg in messages]

    return jsonify({"page_mismatch":page_mismatch, "room_exists": room_exists, "items": items})
