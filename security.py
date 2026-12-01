import os
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from db import get_db
from models import User

bearer = HTTPBearer(auto_error=False)

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def check_password(password, hashed):
    return len(password.encode()) <= 72 and bcrypt.checkpw(password.encode(), hashed.encode())

def token_for(user):
    payload = {'sub': str(user.id), 'role': user.role, 'exp': datetime.now(timezone.utc)+timedelta(minutes=int(os.getenv('JWT_EXPIRE_MINUTES','60')))}
    return {'access_token': jwt.encode(payload, os.environ['JWT_SECRET'], algorithm='HS256'), 'token_type':'bearer'}

def current_user(credentials=Depends(bearer), db=Depends(get_db)):
    error = HTTPException(401, 'Invalid or missing token')
    if credentials is None:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, os.environ['JWT_SECRET'], algorithms=['HS256'], options={'require':['exp','sub','role']})
        user = db.get(User, int(payload['sub']))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise error
    if user is None or user.role != payload['role']:
        raise error
    return user

def roles(*allowed):
    def check(user=Depends(current_user)):
        if user.role not in allowed:
            raise HTTPException(403, 'Access denied')
        return user
    return check
