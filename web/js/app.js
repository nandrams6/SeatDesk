const byId = id => document.getElementById(id);
const message = byId('message');
const list = byId('trip-list');
function addText(parent, tag, value) {
    const node = document.createElement(tag);
    node.textContent = value;
    parent.appendChild(node);
    return node;
}
function drawTrips(items) {
    list.replaceChildren();
    if (!items.length) {
        addText(list, 'p', 'No trips found').className = 'empty';
        return;
    }
    items.forEach(trip => {
        const card = document.createElement('article');
        card.className = 'trip-card';
        addText(card, 'h3', trip.origin + ' to ' + trip.destination);
        addText(card, 'p', trip.operator + ' - ' + trip.bus_type);
        addText(card, 'p', trip.departure_at);
        addText(card, 'p', 'INR ' + trip.fare_inr);
        addText(card, 'p', trip.seats_left + ' seats left');
        const button = addText(card, 'button', 'Book seat');
        button.className = 'book-btn';
        button.dataset.tripId = trip.id;
        list.appendChild(card);
    });
}
function loadTrips(keepMessage = false) {
    const fare = byId('max-fare').value.trim();
    if (fare && (!/^\d+$/.test(fare) || !Number.isSafeInteger(Number(fare)) || Number(fare) <= 0)) {
        message.textContent = 'Max fare must be a positive whole number';
        return Promise.resolve();
    }
    const values = [['origin', byId('origin').value.trim()], ['destination', byId('destination').value.trim()], ['max_fare', fare]];
    const query = values.filter(pair => pair[1]).map(pair => pair[0] + '=' + encodeURIComponent(pair[1])).join('&');
    return searchTrips(query ? '?' + query : '').then(data => {
        drawTrips(data.items);
        if (!keepMessage) message.textContent = data.total + ' trips found';
    }).catch(() => { message.textContent = 'Could not reach SeatDesk'; });
}
byId('search-form').addEventListener('submit', event => { event.preventDefault(); loadTrips(); });
byId('login-form').addEventListener('submit', event => {
    event.preventDefault();
    const email = byId('email').value;
    postData('/auth/login', {email, password: byId('password').value}).then(({status, data}) => {
        if (status === 200) {
            localStorage.setItem('seatdesk_token', data.access_token);
            message.textContent = 'Logged in as ' + email;
        } else {
            localStorage.removeItem('seatdesk_token');
            message.textContent = data.detail;
        }
    }).catch(() => { message.textContent = 'Could not reach SeatDesk'; });
});
list.addEventListener('click', event => {
    if (!event.target.classList.contains('book-btn')) return;
    const token = localStorage.getItem('seatdesk_token');
    if (!token) { message.textContent = 'Please log in first'; return; }
    postData('/bookings', {trip_id: Number(event.target.dataset.tripId), seats: 1}, token).then(({status, data}) => {
        if (status === 201) {
            message.textContent = 'Seat held: booking #' + data.id + ', INR ' + data.amount_inr;
            return loadTrips(true);
        }
        message.textContent = typeof data.detail === 'string' ? data.detail : 'Booking failed';
    }).catch(() => { message.textContent = 'Could not reach SeatDesk'; });
});
loadTrips();
