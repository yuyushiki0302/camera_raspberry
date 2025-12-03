"""
顔認証サービスのモック実装（face_recognitionパッケージなしでも動作）
本番環境では face_recognition_service.py を使用
"""
import base64
import numpy as np
from typing import List, Tuple, Optional
from io import BytesIO
from PIL import Image


class FaceRecognitionService:
    """顔認証サービスクラス（モック版）"""
    
    def __init__(self):
        self.known_face_encodings = []
        self.known_face_user_ids = []
        self.tolerance = 0.6
        print("⚠️ Warning: Using mock face recognition service (face_recognition package not installed)")
    
    def load_known_faces(self, face_data: List[Tuple[int, np.ndarray]]):
        """既知の顔データを読み込む"""
        self.known_face_encodings = []
        self.known_face_user_ids = []
        
        for user_id, encoding in face_data:
            self.known_face_encodings.append(encoding)
            self.known_face_user_ids.append(user_id)
        print(f"✓ Loaded {len(face_data)} face encodings")
    
    def encode_face_from_base64(self, image_base64: str) -> Optional[np.ndarray]:
        """
        Base64エンコードされた画像から顔エンコーディングを生成（モック）
        実際のface_recognitionパッケージが必要な場合はエラーメッセージを返す
        """
        try:
            # 画像のデコードチェック
            image_data = base64.b64decode(image_base64.split(',')[1] if ',' in image_base64 else image_base64)
            image = Image.open(BytesIO(image_data))
            image_np = np.array(image.convert('RGB'))
            
            # モックエンコーディング（ランダム）
            mock_encoding = np.random.rand(128)
            return mock_encoding
            
        except Exception as e:
            print(f"Error encoding face: {e}")
            return None
    
    def encode_face_from_file(self, image_path: str) -> Optional[np.ndarray]:
        """画像ファイルから顔エンコーディングを生成（モック）"""
        try:
            # モックエンコーディング
            mock_encoding = np.random.rand(128)
            return mock_encoding
        except Exception as e:
            print(f"Error encoding face from file: {e}")
            return None
    
    def recognize_face(self, face_encoding: np.ndarray) -> Tuple[Optional[int], float]:
        """
        顔エンコーディングから既知の顔を認証（モック）
        モック版では常に最初のユーザーを返す
        """
        if not self.known_face_encodings:
            return None, 0.0
        
        # モック: 常に最初のユーザーを90%の信頼度で認証
        if len(self.known_face_user_ids) > 0:
            return self.known_face_user_ids[0], 0.90
        
        return None, 0.0
    
    def detect_faces_in_image(self, image_base64: str) -> List[dict]:
        """画像内の全ての顔を検出（モック）"""
        try:
            # 画像のデコードチェック
            image_data = base64.b64decode(image_base64.split(',')[1] if ',' in image_base64 else image_base64)
            image = Image.open(BytesIO(image_data))
            width, height = image.size
            
            # モック: 1つの顔を検出したことにする
            faces = [{
                'top': int(height * 0.2),
                'right': int(width * 0.6),
                'bottom': int(height * 0.8),
                'left': int(width * 0.4),
                'width': int(width * 0.2),
                'height': int(height * 0.6)
            }]
            
            return faces
            
        except Exception as e:
            print(f"Error detecting faces: {e}")
            return []
    
    def compare_faces(self, encoding1: np.ndarray, encoding2: np.ndarray) -> Tuple[bool, float]:
        """2つの顔エンコーディングを比較（モック）"""
        # モック: ランダムな距離
        distance = np.random.rand() * 0.5
        match = distance <= self.tolerance
        return match, float(distance)
