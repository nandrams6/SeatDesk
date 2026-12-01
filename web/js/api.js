const API = 'http://127.0.0.1:8000';
function searchTrips(query) {
    return fetch(API + '/trips' + query).then(res => res.json());
}
function postData(path, body, token) {
    const headers = {'Content-Type': 'application/json'};
    if (token) headers.Authorization = 'Bearer ' + token;
    return fetch(API + path, {method: 'POST', headers, body: JSON.stringify(body)})
        .then(res => res.json().then(data => ({status: res.status, data})));
}
