import face_recognition
import os

def save_uploaded_image(uploaded_file, save_dir='uploads'):
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    file_path = os.path.join(save_dir, uploaded_file.name)
    with open(file_path, 'wb') as f:
        f.write(uploaded_file.getbuffer())
    return file_path

def get_face_encoding(image_path):
    image = face_recognition.load_image_file(image_path)
    encodings = face_recognition.face_encodings(image)
    if encodings:
        return encodings[0]
    else:
        return None

def compare_faces(known_encoding, unknown_encoding, tolerance=0.6):
    results = face_recognition.compare_faces([known_encoding], unknown_encoding, tolerance)
    return results[0]
