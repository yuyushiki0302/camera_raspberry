"""
顔認証処理モジュール
"""
import cv2
import face_recognition
import numpy as np
from typing import List, Tuple, Optional
import base64
from io import BytesIO
from PIL import Image


class FaceRecognitionService:
    """顔認証サービスクラス"""
    
    def __init__(self):
        self.known_face_encodings = []
        self.known_face_user_ids = []
        self.tolerance = 0.6  # 顔照合の閾値（低いほど厳格）
    
    def load_known_faces(self, face_data: List[Tuple[int, np.ndarray]]):
        """
        既知の顔データを読み込む
        
        Args:
            face_data: (user_id, encoding)のタプルのリスト
        """
        self.known_face_encodings = []
        self.known_face_user_ids = []
        
        for user_id, encoding in face_data:
            self.known_face_encodings.append(encoding)
            self.known_face_user_ids.append(user_id)
    
    def encode_face_from_base64(self, image_base64: str) -> Optional[np.ndarray]:
        """
        Base64エンコードされた画像から顔エンコーディングを生成
        
        Args:
            image_base64: Base64エンコードされた画像文字列
            
        Returns:
            顔エンコーディング配列、顔が検出されない場合はNone
        """
        try:
            # Base64デコード
            image_data = base64.b64decode(image_base64.split(',')[1] if ',' in image_base64 else image_base64)
            image = Image.open(BytesIO(image_data))
            
            # RGB形式に変換
            image_np = np.array(image.convert('RGB'))
            
            # 顔検出とエンコーディング
            face_locations = face_recognition.face_locations(image_np)
            
            if not face_locations:
                return None
            
            # 最初の顔のエンコーディングを取得
            face_encodings = face_recognition.face_encodings(image_np, face_locations)
            
            if face_encodings:
                return face_encodings[0]
            
            return None
            
        except Exception as e:
            print(f"Error encoding face: {e}")
            return None
    
    def encode_face_from_file(self, image_path: str) -> Optional[np.ndarray]:
        """
        画像ファイルから顔エンコーディングを生成
        
        Args:
            image_path: 画像ファイルのパス
            
        Returns:
            顔エンコーディング配列、顔が検出されない場合はNone
        """
        try:
            # 画像を読み込み
            image = face_recognition.load_image_file(image_path)
            
            # 顔検出とエンコーディング
            face_locations = face_recognition.face_locations(image)
            
            if not face_locations:
                return None
            
            face_encodings = face_recognition.face_encodings(image, face_locations)
            
            if face_encodings:
                return face_encodings[0]
            
            return None
            
        except Exception as e:
            print(f"Error encoding face from file: {e}")
            return None
    
    def recognize_face(self, face_encoding: np.ndarray) -> Tuple[Optional[int], float]:
        """
        顔エンコーディングから既知の顔を認証
        
        Args:
            face_encoding: 認証する顔のエンコーディング
            
        Returns:
            (user_id, confidence): マッチしたユーザーID(なければNone)と信頼度
        """
        if not self.known_face_encodings:
            return None, 0.0
        
        # 既知の顔と比較
        face_distances = face_recognition.face_distance(
            self.known_face_encodings, 
            face_encoding
        )
        
        # 最も距離が近い顔を取得
        best_match_index = np.argmin(face_distances)
        best_distance = face_distances[best_match_index]
        
        # 閾値以下ならマッチと判定
        if best_distance <= self.tolerance:
            user_id = self.known_face_user_ids[best_match_index]
            confidence = 1.0 - best_distance  # 距離を信頼度に変換
            return user_id, float(confidence)
        
        return None, 0.0
    
    def detect_faces_in_image(self, image_base64: str) -> List[dict]:
        """
        画像内の全ての顔を検出
        
        Args:
            image_base64: Base64エンコードされた画像文字列
            
        Returns:
            検出された顔の情報リスト
        """
        try:
            # Base64デコード
            image_data = base64.b64decode(image_base64.split(',')[1] if ',' in image_base64 else image_base64)
            image = Image.open(BytesIO(image_data))
            image_np = np.array(image.convert('RGB'))
            
            # 顔検出
            face_locations = face_recognition.face_locations(image_np)
            
            faces = []
            for top, right, bottom, left in face_locations:
                faces.append({
                    'top': top,
                    'right': right,
                    'bottom': bottom,
                    'left': left,
                    'width': right - left,
                    'height': bottom - top
                })
            
            return faces
            
        except Exception as e:
            print(f"Error detecting faces: {e}")
            return []
    
    def compare_faces(self, encoding1: np.ndarray, encoding2: np.ndarray) -> Tuple[bool, float]:
        """
        2つの顔エンコーディングを比較
        
        Args:
            encoding1: 最初の顔エンコーディング
            encoding2: 2番目の顔エンコーディング
            
        Returns:
            (match, distance): マッチするかどうかと距離
        """
        distance = face_recognition.face_distance([encoding1], encoding2)[0]
        match = distance <= self.tolerance
        return match, float(distance)
