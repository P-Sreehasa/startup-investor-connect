import re

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_password(password):
    if len(password) < 6:
        return False
    if not re.search(r'[A-Z]', password):
        return False
    if not re.search(r'[a-z]', password):
        return False
    if not re.search(r'[0-9]', password):
        return False
    return True

def validate_name(name):
    return bool(re.match(r'^[A-Za-z ]{2,50}$', name.strip()))

def validate_phone(phone):
    return bool(re.match(r'^[6-9][0-9]{9}$', phone))

def sanitize_text(text):
    return text.strip().title()

def sanitize_email(email):
    return email.strip().lower()

def validate_pitch_strict(text):
    """
    Validates pitch text to ensure it's not gibberish or random characters.
    Rules:
    1. Min Length: 50 chars
    2. Min Words: 5
    3. Max Avg Word Length: 15 (Protects against 'dshfdskjhfkjdsfh')
    4. Vowel Ratio: Must be > 10% (Protects against 'bcdfghjklmnpqrstvwxyz')
    5. Common Words: Must contain at least 2 common English stop words.
    6. Max Repetition: No character repeating > 4 times in a row ('aaaaa')
    """
    text = text.strip()
    if len(text) < 50:
        return False, "Pitch must be at least 50 characters."

    # Repetition Check (e.g. 'aaaaa')
    if re.search(r'(.)\1{4,}', text):
        return False, "Pitch contains excessive repeating characters."

    words = text.split()
    if len(words) < 5:
        return False, "Pitch is too short (minimum 5 words)."

    # Average Word Length Check
    avg_len = sum(len(w) for w in words) / len(words)
    if avg_len > 15:
        return False, "Pitch contains suspiciously long words. Please use real sentences."

    # Vowel Check
    vowels = len(re.findall(r'[aeiouAEIOU]', text))
    vowel_ratio = vowels / len(text)
    if vowel_ratio < 0.1: # 10% minimum
        return False, "Pitch text looks unrecognizable (too few vowels). Please use English."

    # Common Word Check
    common_words = {'the', 'and', 'to', 'of', 'a', 'in', 'is', 'it', 'you', 'that', 'for', 'on', 'with', 'as', 'at', 'be', 'this', 'have', 'from', 'or', 'one', 'had', 'by', 'word', 'but', 'not', 'what', 'all', 'were', 'we', 'when', 'your', 'can', 'said', 'there', 'use', 'an', 'each', 'which', 'she', 'do', 'how', 'their', 'if'}
    
    found_common = sum(1 for w in words if w.lower().strip(",.!?") in common_words)
    if found_common < 2:
        return False, "Pitch text does not resemble a valid sentence structure."

    return True, "Valid"
