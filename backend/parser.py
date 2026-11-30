"""Deterministic, offline-first parser for common Indian garage speech."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

try:
    from . import database
except ImportError:  # Supports `uvicorn main:app` from backend/.
    import database  # type: ignore[no-redef]


PART_ALIASES: dict[str, tuple[str, int]] = {
    "kalach": ("Clutch Plate", 1200), "klach": ("Clutch Plate", 1200),
    "clutch plate": ("Clutch Plate", 1200), "clutch": ("Clutch Plate", 1200),
    "brek": ("Brake Shoe", 350), "brake shoe": ("Brake Shoe", 350),
    "brake pad": ("Brake Shoe", 350), "brake": ("Brake Shoe", 350),
    "oyel": ("Engine Oil", 550), "engine oil": ("Engine Oil", 550),
    "mobil": ("Engine Oil", 550), "oil": ("Engine Oil", 550),
    "spak plag": ("Spark Plug", 150), "spark plug": ("Spark Plug", 150),
    "plug": ("Spark Plug", 150), "air filter": ("Air Filter", 250),
    "oil filter": ("Air Filter", 250), "filter": ("Air Filter", 250),
    "chain set": ("Chain Sprocket Kit", 1450), "sprocket": ("Chain Sprocket Kit", 1450),
    "chain sprocket": ("Chain Sprocket Kit", 1450),
    "betri": ("Battery", 1350), "battery": ("Battery", 1350),
    "clutch wire": ("Control Cable", 180), "accelerator wire": ("Control Cable", 180),
    "cable": ("Control Cable", 180), "wire": ("Control Cable", 180),
    "headlight": ("Headlight & Indicator Bulb", 220), "bulb": ("Headlight & Indicator Bulb", 220),
    "indicator": ("Headlight & Indicator Bulb", 220), "tyre": ("Tube & Puncture Repair", 300),
    "tube": ("Tube & Puncture Repair", 300), "puncture": ("Tube & Puncture Repair", 300),
    "sarvising": ("Full Servicing", 850), "full service": ("Full Servicing", 850),
    "servicing": ("Full Servicing", 850), "service": ("Full Servicing", 850),
}

VEHICLE_ALIASES: dict[str, str] = {
    "splendor": "Hero Splendor", "hf deluxe": "Hero HF Deluxe", "deluxe": "Hero HF Deluxe",
    "activa": "Honda Activa 6G", "shine": "Honda Shine", "unicorn": "Honda Unicorn",
    "pulsar": "Bajaj Pulsar 150", "platina": "Bajaj Platina", "apache": "TVS Apache RTR",
    "jupiter": "TVS Jupiter", "bullet": "Royal Enfield Classic 350",
    "classic 350": "Royal Enfield Classic 350", "royal enfield": "Royal Enfield Classic 350",
    "wagonr": "Maruti WagonR", "wagon r": "Maruti WagonR", "swift": "Maruti Swift",
    "alto": "Maruti Alto", "bolero": "Mahindra Bolero",
}

NUMBER_WORDS: dict[str, int] = {
    "zero": 0, "ek": 1, "एक": 1, "do": 2, "दो": 2, "teen": 3, "तीन": 3,
    "char": 4, "chaar": 4, "चार": 4, "paanch": 5, "पांच": 5, "पाँच": 5,
    "chhe": 6, "छह": 6, "saat": 7, "सात": 7, "aath": 8, "आठ": 8,
    "nau": 9, "नौ": 9, "das": 10, "बारह": 12,
}

# Longest phrases are checked first to avoid matching a shorter suffix.
SPOKEN_AMOUNTS: dict[str, int] = {
    "saade nau sau": 950, "nau sau pachas": 950, "atharah sau pachas": 1850,
    "solah sau pachas": 1650, "saade paanch sau": 550, "saade aath sau": 850,
    "saade char sau": 450, "saade teen sau": 350, "dedh sau": 150,
    "dhai sau": 250, "pachis sau": 2500, "pandrah sau": 1500,
    "gyarah sau": 1100, "barah sau": 1200, "atharah sau": 1800,
    "ek hazaar": 1000, "do hazaar": 2000,
    "paanch sau": 500, "chhe sau": 600, "saat sau": 700,
    "aath sau": 800, "nau sau": 900, "char sau": 400, "chaar sau": 400,
    "teen sau": 300, "do sau": 200, "sau": 100,
}


SCRIPT_WORDS = {'स्प्लेंडर': 'splendor', 'एक्टिवा': 'activa', 'शाइन': 'shine', 'पल्सर': 'pulsar', 'अपाचे': 'apache', 'बुलेट': 'bullet', 'प्लैटिना': 'platina', 'वैगनआर': 'wagonr', 'स्विफ्ट': 'swift', 'क्लच प्लेट': 'clutch plate', 'क्लच': 'clutch plate', 'ब्रेक शू': 'brake shoe', 'ब्रेक': 'brake shoe', 'इंजन ऑयल': 'engine oil', 'ऑयल': 'engine oil', 'स्पार्क प्लग': 'spark plug', 'प्लग': 'spark plug', 'एयर फिल्टर': 'air filter', 'फिल्टर': 'air filter', 'चेन सेट': 'chain sprocket', 'बैटरी': 'battery', 'सर्विसिंग': 'servicing', 'सर्विस': 'servicing', 'जोड़ दो': 'jod do', 'ऐड करो': 'jod do', 'रेडी': 'ready', 'तैयार': 'ready', 'व्हाट्सएप': 'whatsapp', 'व्हाट्सऐप': 'whatsapp', 'व्हाट्सएप्प': 'whatsapp', 'अंडू': 'undo', 'वापस': 'undo', 'कन्फर्म': 'confirm', 'हां': 'confirm', 'हाँ': 'confirm', 'रुपये': 'rupaye', 'रुपए': 'rupaye', 'सौ': 'sau', 'हज़ार': 'hazaar', 'हजार': 'hazaar', 'साढ़े': 'saade', 'डेढ़': 'dedh', 'ढाई': 'dhai', 'शर्मा': 'Sharma', 'रमेश': 'Ramesh', 'वर्मा': 'Verma', 'खान': 'Khan', 'गुप्ता': 'Gupta', 'पटेल': 'Patel', 'जी': 'ji', 'भाई': 'bhai', 'साहब': 'sahab', 'की': 'ki', 'का': 'ka', 'के': 'ke', 'और': 'aur', 'कुल': 'total', 'टोटल': 'total', 'करो': 'karo', 'अठारह': 'atharah', 'सोलह': 'solah', 'पंद्रह': 'pandrah', 'बारह': 'barah', 'ग्यारह': 'gyarah', 'पच्चीस': 'pachis', 'पचास': 'pachas', 'एक': 'ek', 'दो': 'do', 'तीन': 'teen', 'चार': 'char', 'पांच': 'paanch', 'पाँच': 'paanch', 'छह': 'chhe', 'सात': 'saat', 'आठ': 'aath', 'नौ': 'nau'}


def normalize_script(text: str) -> str:
    """Translate known Hindi phrases before punctuation normalization."""
    value = unicodedata.normalize("NFC", text or "").translate(
        str.maketrans("०१२३४५६७८९", "0123456789"))
    pattern = "|".join(re.escape(word) for word in sorted(SCRIPT_WORDS, key=len, reverse=True))
    return re.sub(pattern, lambda match: " " + SCRIPT_WORDS[match.group()] + " ", value)


def normalize_text(text: str) -> str:
    """Normalize whitespace and punctuation while preserving Devanagari."""
    value = unicodedata.normalize("NFKC", normalize_script(text)).lower()
    value = value.replace("₹", " rs ").replace("/-", " ")
    value = re.sub(r"[^\w\s,.-]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def _whole_phrase_present(text: str, phrase: str) -> bool:
    escaped = re.escape(phrase.lower()).replace(r"\ ", r"\s+")
    return re.search(rf"(?<![\w]){escaped}(?![\w])", text.lower()) is not None


def extract_parts(transcript: str) -> list[dict[str, Any]]:
    """Find recognized parts in speech order, deduplicating alias collisions."""
    text = normalize_text(transcript)
    found: list[tuple[int, int, int, str, int]] = []
    for alias, (name, price) in PART_ALIASES.items():
        pattern = re.compile(rf"(?<![\w]){re.escape(alias)}(?![\w])", re.IGNORECASE)
        for match in pattern.finditer(text):
            found.append((match.start(), match.end(), -len(alias), name, price))
    found.sort(key=lambda entry: (entry[0], entry[2]))
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    accepted_spans: list[tuple[int, int]] = []
    for start, end, _, name, price in found:
        # Prefer a full multiword part over a shorter alias contained within it
        # (for example, "clutch wire" should not also become a clutch plate).
        if any(start < accepted_end and end > accepted_start
               for accepted_start, accepted_end in accepted_spans):
            continue
        key = name.casefold()
        if key not in seen:
            results.append({"name": name, "price": price})
            seen.add(key)
            accepted_spans.append((start, end))
    return results


def extract_vehicle(transcript: str) -> str | None:
    text = normalize_text(transcript)
    aliases = sorted(VEHICLE_ALIASES, key=len, reverse=True)
    for alias in aliases:
        if _whole_phrase_present(text, alias):
            return VEHICLE_ALIASES[alias]
    return None


def extract_customer(transcript: str) -> str | None:
    text = re.sub(r"\s+", " ", normalize_script(transcript)).strip()
    # Honor familiar honorifics first, with common surnames included naturally.
    honorific = re.search(
        r"\b([A-Za-z][A-Za-z'-]*)\s+(ji|jee|bhai|sahab|saab)\b", text, re.IGNORECASE
    )
    if honorific:
        name, suffix = honorific.groups()
        cleaned_suffix = "bhai" if suffix.lower() == "bhai" else "ji"
        return f"{name.capitalize()} {cleaned_suffix}"
    # At utterance start, possessive phrases imply the familiar customer form.
    possessive = re.match(r"^\s*([A-Za-z][A-Za-z'-]*)\s+(?:ki|ka|ke)\b", text, re.IGNORECASE)
    if possessive:
        return f"{possessive.group(1).capitalize()} ji"
    vehicle = extract_vehicle(text)
    if vehicle:
        for alias, canonical in sorted(VEHICLE_ALIASES.items(), key=lambda pair: len(pair[0]), reverse=True):
            if canonical != vehicle:
                continue
            match = re.match(r"^([A-Za-z][A-Za-z'-]*)\s+" + re.escape(alias) + r"\b", text, re.I)
            if match and match.group(1).lower() not in {"hero", "honda", "bajaj", "tvs", "maruti", "mahindra", "royal", "new"}:
                return f"{match.group(1).capitalize()} ji"
    hindi_name = re.match(r"^([^\W\d_]+)\s+(?:ji|bhai|ki|ka|ke)\b", text)
    if hindi_name:
        return f"{hindi_name.group(1)} ji"
    return None


def _parse_devanagari_amount(text: str) -> int | None:
    """Read a useful subset of spoken Hindi number constructions."""
    tokens = re.findall(r"[\w]+", text.lower(), flags=re.UNICODE)
    value = 0
    current = 0
    seen = False
    for token in tokens:
        if token in {"sau", "सौ"}:
            current = max(current, 1) * 100
            value += current
            current = 0
            seen = True
        elif token in {"hazaar", "हजार", "हज़ार"}:
            value += max(current, 1) * 1000
            current = 0
            seen = True
        elif token in NUMBER_WORDS:
            current += NUMBER_WORDS[token]
            seen = True
        else:
            continue
    result = value + current
    return result if seen and result > 0 else None


def extract_rupee_amount(transcript: str) -> int | None:
    """Extract explicit INR digits first, then common Hindi speech phrases."""
    text = normalize_text(transcript)
    text = re.sub(r"\b(pulsar|classic|apache|activa)\s+(?:150|350|160|6g)\b", r"\1", text)
    digit_patterns = [
        r"(?:₹|rs\.?\s*)\s*([0-9][0-9,]*)",
        r"([0-9][0-9,]*)\s*(?:rup(?:aye|ay)?|rupees?|rs\b)",
        r"(?:estimate|total|ka|ke|ki|mein)\s+([0-9][0-9,]*)\b",
        r"\b([0-9][0-9,]*)\s+ka\b",
        r"\b([0-9][0-9,]*)\b",
    ]
    for pattern in digit_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            digits = match.group(1).replace(",", "")
            try:
                return int(digits)
            except ValueError:
                pass
    padded = f" {text} "
    for phrase, amount in sorted(SPOKEN_AMOUNTS.items(), key=lambda pair: len(pair[0]), reverse=True):
        if _whole_phrase_present(padded, phrase):
            return amount
    return _parse_devanagari_amount(text)


def resolve_target_job(transcript: str, jobs: list[dict[str, Any]] | None = None) -> tuple[str, Any]:
    """Resolve a named customer/vehicle, preserving duplicate ambiguity."""
    jobs = jobs if jobs is not None else database.get_all_jobs()
    customer = extract_customer(transcript)
    vehicle = extract_vehicle(transcript)
    normalized = normalize_text(transcript)
    matches = list(jobs)
    if customer:
        surname = customer.split()[0].casefold()
        matches = [job for job in matches if surname in job["customer_name"].casefold()]
    if vehicle:
        canonical_words = vehicle.casefold()
        model_token = next((alias for alias, canonical in VEHICLE_ALIASES.items()
                            if canonical == vehicle and _whole_phrase_present(normalized, alias)), None)
        matches = [job for job in matches if job["vehicle_model"].casefold() == canonical_words
                   or (model_token and model_token in job["vehicle_model"].casefold())]
    elif customer and len(matches) >= 2:
        return "AMBIGUOUS", matches
    if not customer and not vehicle:
        return "NOT_FOUND", None
    if len(matches) == 1:
        return "FOUND", matches[0]
    if len(matches) > 1 and customer and not vehicle:
        return "AMBIGUOUS", matches
    return "NOT_FOUND", None


def _contains(text: str, *phrases: str) -> bool:
    normalized = normalize_text(text)
    return any(_whole_phrase_present(normalized, phrase) for phrase in phrases)


def _most_recent(jobs: list[dict[str, Any]]) -> dict[str, Any] | None:
    return jobs[0] if jobs else None


def _ambiguity_result(matches: list[dict[str, Any]]) -> dict[str, Any]:
    models = list(dict.fromkeys(job["vehicle_model"] for job in matches))
    choices = " ya ".join(models)
    return {"intent": "DISAMBIGUATE", "job_card": None,
            "spoken_response": f"Kaunsi gaadi—{choices}?", "needs_disambiguation": True}


def _format_whatsapp(job: dict[str, Any]) -> str:
    lines = ["MistryBol Garage Estimate", f"Customer: {job['customer_name']}",
             f"Vehicle: {job['vehicle_model']}", "Items:"]
    lines.extend(f"• {item['name']}: ₹{int(item['price']):,}" for item in job["items"])
    lines.extend([f"Total: ₹{int(job['total_estimate']):,}", f"Status: {job['status']}",
                  "Dhanyavaad! Please confirm this estimate."])
    return "\n".join(lines)


def _process_voice_command(transcript: str, confidence: float = 0.95) -> dict[str, Any]:
    """Route a recognized utterance to the local job-card operations."""
    raw = transcript or ""
    text = normalize_text(raw)
    base: dict[str, Any] = {"intent": "LOW_CONFIDENCE", "transcript": raw,
        "job_card": None, "spoken_response": "Awaz clear nahi aayi, gaadi aur kaam dobara boliye.",
        "needs_disambiguation": False, "open_whatsapp_modal": False, "whatsapp_text": ""}
    if not raw.strip() or len(raw.strip()) < 3 or confidence < 0.35:
        return base

    # Undo always takes precedence over any part/customer words in a sentence.
    if _contains(text, "undo", "pichla hatao", "pichla entry hatao", "galti ho gayi", "wapas karo"):
        label = database.restore_last_snapshot()
        base.update(intent="UNDO", spoken_response=("Pichla badlav hata diya gaya hai." if label
                     else "Abhi undo karne ke liye koi pichla badlav nahi hai."))
        return base

    jobs = database.get_all_jobs()
    if _contains(text, "whatsapp", "estimate bhej", "bill bhej", "receipt"):
        state, target = resolve_target_job(raw, jobs)
        if state == "AMBIGUOUS":
            return {**base, **_ambiguity_result(target)}
        job = target if state == "FOUND" else (None if extract_customer(raw) or extract_vehicle(raw) else _most_recent(jobs))
        if job:
            base.update(intent="SEND_WHATSAPP", job_card=job, open_whatsapp_modal=True,
                        whatsapp_text=_format_whatsapp(job),
                        spoken_response=f"{job['customer_name']} ki {job['vehicle_model']} ka WhatsApp estimate taiyar hai.")
        else:
            base.update(intent="SEND_WHATSAPP", spoken_response="Abhi bhejne ke liye koi estimate nahi hai.")
        return base

    if _contains(text, "ready", "taiyar", "ho gayi", "complete"):
        state, target = resolve_target_job(raw, jobs)
        if state == "AMBIGUOUS":
            return {**base, **_ambiguity_result(target)}
        job = target if state == "FOUND" else (None if extract_customer(raw) or extract_vehicle(raw) else _most_recent(jobs))
        if job:
            database.save_undo_snapshot("Mark job ready")
            updated = database.update_job_status(job["id"], "Ready")
            base.update(intent="MARK_READY", job_card=updated,
                        spoken_response=f"{updated['customer_name']} ki {updated['vehicle_model']} ready mark kar di gayi hai.")
        else:
            base.update(intent="MARK_READY", spoken_response="Koi job card nahi mila.")
        return base

    if "total" in text and _contains(text, "karo", "kardo", "badal", "change"):
        state, target = resolve_target_job(raw, jobs)
        if state == "AMBIGUOUS":
            return {**base, **_ambiguity_result(target)}
        amount = extract_rupee_amount(raw)
        job = target if state == "FOUND" else (None if extract_customer(raw) or extract_vehicle(raw) else _most_recent(jobs))
        if job and amount is not None:
            database.save_undo_snapshot("Update job total")
            updated = database.update_job_total(job["id"], amount)
            base.update(intent="UPDATE_TOTAL", job_card=updated,
                        spoken_response=f"{updated['customer_name']} ki {updated['vehicle_model']} ka naya total {amount} rupaye kar diya gaya hai.")
        else:
            base.update(intent="UPDATE_TOTAL", spoken_response="Naya total ya job card samajh nahi aaya.")
        return base

    if _contains(text, "confirm", "haan", "theek hai", "approve"):
        candidates = [job for job in jobs if job["status"] == "Diagnosed"]
        state, target = resolve_target_job(raw, jobs)
        if state == "AMBIGUOUS":
            return {**base, **_ambiguity_result(target)}
        job = target if state == "FOUND" else (None if extract_customer(raw) or extract_vehicle(raw) else _most_recent(candidates))
        if job:
            database.save_undo_snapshot("Approve estimate")
            updated = database.update_job_status(job["id"], "Approved")
            base.update(intent="CONFIRM_JOB", job_card=updated,
                        spoken_response=f"{updated['customer_name']} ki {updated['vehicle_model']} ka estimate confirm ho gaya hai.")
        else:
            base.update(intent="CONFIRM_JOB", spoken_response="Confirm karne ke liye diagnosed estimate nahi mila.")
        return base

    if _contains(text, "jod do", "add karo", "bhi daal do", "extra", "aur lagana"):
        state, target = resolve_target_job(raw, jobs)
        if state == "AMBIGUOUS":
            return {**base, **_ambiguity_result(target)}
        parts = extract_parts(raw)
        amount = extract_rupee_amount(raw)
        job = target if state == "FOUND" else (None if extract_customer(raw) or extract_vehicle(raw) else _most_recent(jobs))
        if job and parts:
            part_name = parts[0]["name"]
            part_price = amount if amount is not None else parts[0]["price"]
            database.save_undo_snapshot("Add item")
            updated = database.add_item_to_job(job["id"], part_name, part_price)
            base.update(intent="ADD_ITEM", job_card=updated,
                        spoken_response=f"{part_name} {part_price} rupaye joda gaya, naya total {updated['total_estimate']} rupaye.")
        else:
            base.update(intent="ADD_ITEM", spoken_response="Kaunsa part jodna hai, samajh nahi aaya.")
        return base

    # Remaining repair descriptions create a fresh Diagnosed card.
    parts = extract_parts(raw)
    amount = extract_rupee_amount(raw)
    if not parts:
        parts = [{"name": "Repair / Labor", "price": amount if amount is not None else 0}]
    total = amount if amount is not None else sum(part["price"] for part in parts)
    if len(parts) == 1:
        parts[0]["price"] = total
    else:
        weights = [max(0, int(part["price"])) for part in parts]
        weight_sum = sum(weights) or len(parts)
        # Distribute in ₹10 units and put remainder on the final line to sum exactly.
        allocated: list[int] = []
        remaining = total
        for index, weight in enumerate(weights):
            if index == len(weights) - 1:
                share = remaining
            else:
                raw_share = total * weight / weight_sum
                share = int(round(raw_share / 10) * 10)
                share = max(0, min(remaining, share))
            allocated.append(share)
            remaining -= share
        for part, share in zip(parts, allocated):
            part["price"] = share
    customer = extract_customer(raw) or "Walk-in Customer"
    vehicle = extract_vehicle(raw) or "Two-Wheeler"
    database.save_undo_snapshot("Create job")
    job = database.create_job(customer, vehicle, parts, total, "Diagnosed")
    parts_joined = " aur ".join(part["name"].lower() for part in parts)
    base.update(intent="CREATE_JOB", job_card=job,
                spoken_response=f"{customer} ki {vehicle}: {parts_joined}, total {total} rupaye. Confirm karein?")
    return base


def process_voice_command(transcript: str, confidence: float = 0.95) -> dict[str, Any]:
    """Route session controls without changing saved work; keep replies brief."""
    normalized = transcript.strip().lower().rstrip("।.!?")
    control = None
    if confidence >= 0.35:
        if normalized in {"stop", "stop listening", "स्टॉप", "बंद करो", "बस", "stop voice"}:
            control = ("STOP_LISTENING", "ठीक है, वॉइस सेशन बंद कर दिया।")
        elif normalized in {"new voice", "new session", "नया सेशन", "नई गाड़ी"}:
            control = ("NEW_SESSION", "नया सेशन शुरू। गाड़ी और काम बोलिए।")
    if control:
        return {"intent": control[0], "transcript": transcript, "job_card": None,
                "spoken_response": control[1], "needs_disambiguation": False,
                "open_whatsapp_modal": False, "whatsapp_text": "",
                "keep_listening": control[0] == "NEW_SESSION"}
    rejected = normalized in {"reject", "reject card", "hata do", "hata doo", "हटा दो", "नहीं हटाओ", "cancel card"}
    result = _process_voice_command("undo" if rejected else transcript, confidence)
    result["transcript"] = transcript
    original_reply = result["spoken_response"]
    intent = result["intent"]
    job = result.get("job_card")
    replies = {
        "LOW_CONFIDENCE": "आवाज़ साफ़ नहीं आई, दोबारा बोलिए।",
        "CONFIRM_JOB": "कन्फर्म हो गया! अगली गाड़ी बोलिए या स्टॉप कहें।",
        "UNDO": "पिछला बदलाव हटा दिया। दोबारा बोलिए।",
        "DISAMBIGUATE": "कौनसी गाड़ी? नीचे सही गाड़ी चुनिए।",
    }
    # Retain vehicle choices in the response for the selection UI.
    if intent != "DISAMBIGUATE" and intent in replies:
        result["spoken_response"] = replies[intent]
    if job:
        if intent == "CREATE_JOB":
            result["spoken_response"] = f"₹{job['total_estimate']} का कार्ड तैयार। कन्फर्म करूं या हटाऊं?"
        elif intent == "ADD_ITEM":
            result["spoken_response"] = f"पार्ट जोड़ा। नया टोटल ₹{job['total_estimate']}।"
        elif intent == "UPDATE_TOTAL":
            result["spoken_response"] = f"नया टोटल ₹{job['total_estimate']} कर दिया गया है।"
        elif intent == "MARK_READY":
            result["spoken_response"] = "गाड़ी रेडी मार्क हो गई।"
        elif intent == "SEND_WHATSAPP":
            result["spoken_response"] = "व्हाट्सएप एस्टीमेट तैयार है।"
    elif intent not in {"LOW_CONFIDENCE", "DISAMBIGUATE", "UNDO"}:
        result["spoken_response"] = "गाड़ी या काम नहीं मिला। दोबारा बोलिए।"
    if intent == "UNDO" and "Abhi undo" in original_reply:
        result["spoken_response"] = "अभी कोई पिछला बदलाव नहीं है।"
    result["keep_listening"] = intent != "SEND_WHATSAPP"
    return result
