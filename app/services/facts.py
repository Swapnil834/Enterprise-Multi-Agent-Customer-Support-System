"""Extract explicit personal facts. Store only user-declared facts, never model guesses."""
import re

LANGS = r'python|java|javascript|typescript|go|rust|c\+\+|c#|c|kotlin|swift|ruby|php|sql|scala|r'

PATTERNS = [
    ('name', r'\bmy name is\s+([a-z][a-z -]{0,35}?)(?=\s+and\b|[.,!?]|$)'),
    ('favorite_programming_language', r'\bmy favou?rite programming language is\s+([a-z+#.0-9-]+)'),
    ('favorite_programming_language', rf'\b(?:i prefer|i now prefer|i prefer using)\s+({LANGS})\b(?![a-z])'),
    ('order_id', r'\b(ORD[- ]?\d{4})\b'),
    ('notification_preference', r'\bi prefer\s+(email|sms|text|phone)\s+notifications?\b'),
]

MEMORY_PHRASES = (
    'what is my name', "what's my name", 'what was my name',
    'what is my favorite', "what's my favorite", 'what is my favourite',
    'what programming language', 'what language do i prefer',
    'what did i tell you', 'what was my order number', 'what is my order number',
    'what is my order id', 'which order did i mention',
    'remember about me', 'remember my', 'what do you know about me',
    'summarize our conversation', 'summarise our conversation', 'summarize the conversation',
    'summarise the conversation', 'what did we discuss', 'what did we talk about',
    'how do i like to be notified', 'how should you notify me',
)


def extract_facts(text):
    found = {}
    for key, pattern in PATTERNS:
        if key in found:
            continue
        m = re.search(pattern, text, re.I)
        if m:
            value = m.group(1).strip().rstrip('.,!?')
            if key == 'order_id':
                value = value.upper().replace(' ', '-')
                if '-' not in value:
                    value = 'ORD-' + value[3:]
            if key == 'name':
                value = value.title()
            if key == 'notification_preference':
                value = value.lower()
            found[key] = value
    return found


def memory_question(q):
    low = q.lower()
    return any(x in low for x in MEMORY_PHRASES)