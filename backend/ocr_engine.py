import easyocr
import re

reader = easyocr.Reader(['en'])
def extr_text_from_img(image_path):
    result = reader.readtext(image_path, detail=0)
    return " ".join(result)

def extract_fields(raw_text):
    data = {}

    # Normalize text (remove extra spaces and line breaks)
    text = " ".join(raw_text.split())

    # Name
    name_match = re.search(r'(?:Name|NAME)[:\s]*([A-Z][a-zA-Z\s]+)', text)
    if name_match:
        data['name'] = name_match.group(1).strip()

    # Father's Name
    father_match = re.search(r"(?:Father(?:'s)? Name|S/O|Son of|D/O|Daughter of)[:\s]*([A-Z][a-zA-Z\s]+)", text)
    if father_match:
        data['father_name'] = father_match.group(1).strip()

    # DOB
    dob_match = re.search(r'(?:DOB|D.O.B|Date of Birth)[:\s]*([0-9]{2}[-/][0-9]{2}[-/][0-9]{4})', text)
    if dob_match:
        data['dob'] = dob_match.group(1).strip()

    # ID Number (PAN/Aadhar/Other)
    id_match = re.search(r'\b([A-Z]{5}[0-9]{4}[A-Z])\b', text)  # PAN format
    if not id_match:
        id_match = re.search(r'\b[0-9]{4}\s[0-9]{4}\s[0-9]{4}\b', text)  # Aadhaar format
    if id_match:
        data['id_number'] = id_match.group(1).strip()

    # Address (just a basic capture, adjust as needed)
    address_match = re.search(r'(?:Address|Addr)[:\s]*(.*?)(?:Email|Contact|Phone|$)', text)
    if address_match:
        data['address'] = address_match.group(1).strip()

    # Email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    if email_match:
        data['email'] = email_match.group(0).strip()

    # Contact Number (10-digit mobile)
    contact_match = re.search(r'\b[6-9]\d{9}\b', text)
    if contact_match:
        data['contact'] = contact_match.group(0).strip()

    return data

