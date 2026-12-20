let thread = null;
const chat = document.querySelector('#chat');
const events = document.querySelector('#events');
const approval = document.querySelector('#approval');

function bubble(text, cls) {
    const d = document.createElement('div');
    d.className = 'bubble ' + cls;
    d.textContent = text;
    chat.append(d);
    chat.scrollTop = chat.scrollHeight;
}

async function responseJson(response) {
    const text = await response.text();
    let data;

    try {
        data = text ? JSON.parse(text) : null;
    } catch {
        const detail = text || response.statusText || 'Empty response';
        throw Error(
            `Server returned HTTP ${response.status}: ${detail}. ` +
            'Check the Uvicorn terminal for the traceback.'
        );
    }

    if (!response.ok) {
        const detail = data && typeof data.detail === 'string'
            ? data.detail
            : `Request failed with HTTP ${response.status}`;
        throw Error(detail);
    }

    return data;
}

async function post(url, data) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    });
    return responseJson(response);
}

async function refresh() {
    if (!thread) return;

    try {
        const response = await fetch('/api/events/' + encodeURIComponent(thread));
        const rows = await responseJson(response);
        events.replaceChildren();
        rows.forEach(x => {
            const d = document.createElement('div');
            d.className = 'event';
            const b = document.createElement('b');
            b.textContent = x.kind;
            const s = document.createElement('small');
            s.textContent = JSON.stringify(x.detail);
            d.append(b, s);
            events.append(d);
        });
    } catch (err) {
        events.textContent = 'Unable to load events: ' + err.message;
    }
}

function render(x) {
    thread = x.thread_id;
    if (x.status === 'approval_required') {
        approval.classList.remove('hidden');
        document.querySelector('#approvalText').textContent =
            'Order ' + x.approval.order_id + ' · $' + x.approval.amount +
            ' · ' + x.approval.reason;
        bubble('A human reviewer must approve this refund.', 'ai');
    } else {
        approval.classList.add('hidden');
        bubble(x.answer, 'ai');
    }
    refresh();
}

document.querySelector('#form').addEventListener('submit', async e => {
    e.preventDefault();
    const input = document.querySelector('#question');
    const q = input.value.trim();
    if (!q) return;
    input.value = '';
    bubble(q, 'user');
    try {
        render(await post('/api/chat', {question: q, thread_id: thread}));
    } catch (err) {
        bubble('Error: ' + err.message, 'ai');
    }
});

async function decide(approved) {
    try {
        const data = await post('/api/approve', {thread_id: thread, approved});
        render(data);
    } catch (err) {
        bubble('Error: ' + err.message, 'ai');
    }
}

document.querySelector('#yes').onclick = () => decide(true);
document.querySelector('#no').onclick = () => decide(false);
document.querySelector('#new').onclick = () => {
    thread = null;
    approval.classList.add('hidden');
    chat.replaceChildren();
    events.textContent = 'Agent events will appear here.';
    bubble('New case started. Enter an order number.', 'ai');
};
