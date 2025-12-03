"""
データベースモデル定義 - 勤怠管理システム
"""
from datetime import datetime
from typing import Optional, List, Dict


class User:
    """ユーザーモデル"""
    def __init__(self, user_id: Optional[int] = None, name: str = "", 
                 role: str = "user", created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None):
        self.user_id = user_id
        self.name = name
        self.role = role  # 'user', 'manager', 'admin'
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'user_id': self.user_id,
            'name': self.name,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class FaceEncoding:
    """顔エンコーディングモデル（複数登録可能）"""
    def __init__(self, encoding_id: Optional[int] = None, user_id: int = 0,
                 encoding: bytes = b'', image_path: Optional[str] = None,
                 created_at: Optional[datetime] = None):
        self.encoding_id = encoding_id
        self.user_id = user_id
        self.encoding = encoding  # バイナリ形式で保存
        self.image_path = image_path  # 顔画像パス（オプション）
        self.created_at = created_at or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'encoding_id': self.encoding_id,
            'user_id': self.user_id,
            'image_path': self.image_path,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Attendance:
    """勤怠記録モデル"""
    def __init__(self, attendance_id: Optional[int] = None, user_id: int = 0,
                 clock_in_at: Optional[datetime] = None,
                 clock_out_at: Optional[datetime] = None,
                 status: str = "working",
                 created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None):
        self.attendance_id = attendance_id
        self.user_id = user_id
        self.clock_in_at = clock_in_at
        self.clock_out_at = clock_out_at
        self.status = status  # 'working', 'break', 'completed'
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'attendance_id': self.attendance_id,
            'user_id': self.user_id,
            'clock_in_at': self.clock_in_at.isoformat() if self.clock_in_at else None,
            'clock_out_at': self.clock_out_at.isoformat() if self.clock_out_at else None,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Break:
    """休憩記録モデル（複数回対応）"""
    def __init__(self, break_id: Optional[int] = None, attendance_id: int = 0,
                 break_start_at: Optional[datetime] = None,
                 break_end_at: Optional[datetime] = None,
                 created_at: Optional[datetime] = None):
        self.break_id = break_id
        self.attendance_id = attendance_id
        self.break_start_at = break_start_at
        self.break_end_at = break_end_at
        self.created_at = created_at or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'break_id': self.break_id,
            'attendance_id': self.attendance_id,
            'break_start_at': self.break_start_at.isoformat() if self.break_start_at else None,
            'break_end_at': self.break_end_at.isoformat() if self.break_end_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class RecognitionLog:
    """顔認証ログモデル（成功・失敗の全履歴）"""
    def __init__(self, log_id: Optional[int] = None, user_id: Optional[int] = None,
                 recognized: bool = False, confidence: float = 0.0,
                 action: str = "recognition", timestamp: Optional[datetime] = None):
        self.log_id = log_id
        self.user_id = user_id
        self.recognized = recognized
        self.confidence = confidence
        self.action = action  # 'clock_in', 'clock_out', 'break_start', 'break_end', 'recognition'
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'log_id': self.log_id,
            'user_id': self.user_id,
            'recognized': self.recognized,
            'confidence': self.confidence,
            'action': self.action,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }


class AttendanceCorrection:
    """勤怠修正履歴モデル"""
    def __init__(self, correction_id: Optional[int] = None, 
                 attendance_id: int = 0, corrected_by: int = 0,
                 field_name: str = "", old_value: str = "",
                 new_value: str = "", reason: str = "",
                 created_at: Optional[datetime] = None):
        self.correction_id = correction_id
        self.attendance_id = attendance_id
        self.corrected_by = corrected_by  # 修正を行ったユーザーID
        self.field_name = field_name  # 修正したフィールド名
        self.old_value = old_value
        self.new_value = new_value
        self.reason = reason
        self.created_at = created_at or datetime.now()
    
    def to_dict(self) -> Dict:
        """辞書形式に変換"""
        return {
            'correction_id': self.correction_id,
            'attendance_id': self.attendance_id,
            'corrected_by': self.corrected_by,
            'field_name': self.field_name,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
