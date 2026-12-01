import bcrypt
import seed_data
from db import Base, engine, SessionLocal
from models import User, Route, Trip, Booking, Ledger

def load():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    data = seed_data.build()
    with SessionLocal() as db:
        for row in data['users']:
            hashed = bcrypt.hashpw(seed_data.DEMO_PASSWORD.encode(), bcrypt.gensalt()).decode()
            db.add(User(**row, password_hash=hashed))
        db.flush()
        for name, model in [('routes', Route), ('trips', Trip), ('bookings', Booking), ('ledger', Ledger)]:
            db.add_all(model(**row) for row in data[name])
            db.flush()
        db.commit()
    print('loaded: ' + ' '.join(f'{key}={len(data[key])}' for key in ['users','routes','trips','bookings','ledger']))

if __name__ == '__main__':
    load()
