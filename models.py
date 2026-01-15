from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Boolean, Date, Text, Column, ForeignKey

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class User(db.Model):
    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(24))
    pw_hash: Mapped[str] = mapped_column(String(64))
    cur_room: Mapped[int]
    
    def __init__(self, username, pw_hash, cur_room=0):
        self.username = username
        self.pw_hash = pw_hash
        self.cur_room = cur_room

    def __repr__(self):
        return "{}".format(self.username)
    
class Chatroom(db.Model):
    room_id: Mapped[int] = mapped_column(primary_key=True)
    messages: Mapped[list["Message"]] = relationship("Message", back_populates="chatroom", cascade="all, delete-orphan") 
    user_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"))
    
    def __init__(self, user_id):
        self.user_id = user_id
    
    def __repr__(self):
        return "Chatroom {}, creator: {}".format(self.room_id, self.user_id)
    
class Message(db.Model):
    message_id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("chatroom.room_id"))
    message_content: Mapped[str] = mapped_column(String(280))
    datetime: Mapped[int]
    
    chatroom = relationship("Chatroom", back_populates="messages")
    
    def __init__(self, room_id, message_content, datetime):
        self.room_id = room_id
        self.message_content = message_content
        self.datetime = datetime
    
    def __repr__(self):
        return "{}".format(self.message_content)
    
