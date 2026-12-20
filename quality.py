import re


def needs_context(text):
    body = re.sub(r"^Narrated [^:]{1,130}:\s*", "", text, flags=re.I)
    return bool('???' in body or len(body) < 30 or
                re.match(r'[( ]*(?:as above|same as|see (?:the )?(?:above|hadith)|as in |as \d)',body,re.I) or
                (len(body)<350 and re.search(r'(?:same (?:chain|hadith)|another chain|similar hadith|like this|same effect|same words|same authority|above.mentioned)',body,re.I)))
