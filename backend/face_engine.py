import face_recognition
import os

def verify_face(uploaded_img_path, saved_img_path):
    try:
        # Load the uploaded image and the saved (reference) image
        uploaded_image = face_recognition.load_image_file(uploaded_img_path)
        saved_image = face_recognition.load_image_file(saved_img_path)

        # Get the face encodings
        uploaded_encodings = face_recognition.face_encodings(uploaded_image)
        saved_encodings = face_recognition.face_encodings(saved_image)

        if not uploaded_encodings or not saved_encodings:
            return False, "No face detected in one or both images"

        # Compare faces
        result = face_recognition.compare_faces(
            [saved_encodings[0]], uploaded_encodings[0]
        )[0]

        return result, "Face Match ✅" if result else "Face does NOT Match ❌"
    except Exception as e:
        return False, f"Error: {str(e)}"
