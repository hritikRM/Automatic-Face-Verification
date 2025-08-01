import cv2
import numpy as np
import av
import mediapipe as mp
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase

class BlinkLivenessDetector:
    """Detector for liveness by blink using MediaPipe Face Mesh and EAR."""
    def _init_(self, ear_threshold=0.5, consec_frames=2):
        self.ear_threshold = ear_threshold
        self.consec_frames = consec_frames
        self.counter = 0
        self.blinked = False

        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        self.mp_drawing = mp.solutions.drawing_utils
        self.face_connections = self.mp_face_mesh.FACEMESH_FACE_OVAL
        self.left_eye_connections = self.mp_face_mesh.FACEMESH_LEFT_EYE
        self.right_eye_connections = self.mp_face_mesh.FACEMESH_RIGHT_EYE

        self.left_eye_indices = [33, 159, 160, 133, 144, 145]
        self.right_eye_indices = [362, 387, 386, 263, 373, 374]

    def _del_(self):
        self.face_mesh.close()

    def eye_aspect_ratio(self, landmarks, img_w, img_h, eye_idxs):
        coords = []
        for idx in eye_idxs:
            lm = landmarks.landmark[idx]
            coords.append((int(lm.x * img_w), int(lm.y * img_h)))
        (x1, y1), (x2, y2), (x3, y3), (x4, y4), (x5, y5), (x6, y6) = coords
        dist_vert1 = np.linalg.norm(np.array([x2, y2]) - np.array([x6, y6]))
        dist_vert2 = np.linalg.norm(np.array([x3, y3]) - np.array([x5, y5]))
        dist_horiz = np.linalg.norm(np.array([x1, y1]) - np.array([x4, y4]))
        if dist_horiz == 0:
            return 0.0
        ear = (dist_vert1 + dist_vert2) / (2.0 * dist_horiz)
        return ear

    def process(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            cv2.putText(frame, "No face detected", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            return frame, False

        face_landmarks = results.multi_face_landmarks[0]
        h, w, _ = frame.shape

        self.mp_drawing.draw_landmarks(
            image=frame,
            landmark_list=face_landmarks,
            connections=self.face_connections,
            landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=1, circle_radius=1),
            connection_drawing_spec=self.mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=1)
        )
        self.mp_drawing.draw_landmarks(
            image=frame,
            landmark_list=face_landmarks,
            connections=self.left_eye_connections,
            landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1, circle_radius=1),
            connection_drawing_spec=self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1)
        )
        self.mp_drawing.draw_landmarks(
            image=frame,
            landmark_list=face_landmarks,
            connections=self.right_eye_connections,
            landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1, circle_radius=1),
            connection_drawing_spec=self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=1)
        )

        leftEAR = self.eye_aspect_ratio(face_landmarks, w, h, self.left_eye_indices)
        rightEAR = self.eye_aspect_ratio(face_landmarks, w, h, self.right_eye_indices)

        if leftEAR < self.ear_threshold and rightEAR < self.ear_threshold:
            self.counter += 1
        else:
            if self.counter >= self.consec_frames:
                self.blinked = True
            self.counter = 0

        instruction = "Please blink now"
        (text_w, text_h), _ = cv2.getTextSize(instruction, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
        text_x = (w - text_w) // 2
        text_y = h - 30
        cv2.putText(frame, instruction, (text_x, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

        return frame, self.blinked


class VideoFrameHandler(VideoProcessorBase):
    def _init_(self):
        self.detector = BlinkLivenessDetector()
        self.blinked = False

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        img = frame.to_ndarray(format="bgr24")
        annotated, blink_detected = self.detector.process(img)
        if blink_detected:
            self.blinked = True
        return av.VideoFrame.from_ndarray(annotated, format="bgr24")


def get_webrtc_context():
    return webrtc_streamer(
        key="blink",
        video_processor_factory=VideoFrameHandler,
        media_stream_constraints={"video": True, "audio": False},
        rtc_configuration={
            "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
        },
        async_processing=True,
    )