"""
SQLiteデータベース接続と操作 - 勤怠管理システム
"""
import sqlite3
import pickle
import numpy as np
from typing import Optional, List, Tuple, Dict
from contextlib import contextmanager
from datetime import datetime, date
from main.models import User, FaceEncoding, Attendance, Break, RecognitionLog, AttendanceCorrection


class Database:
    """データベース操作クラス"""
    
    def __init__(self, db_path: str = 'face_recognition.db'):
        self.db_path = db_path
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """データベース接続を取得するコンテキストマネージャー"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_database(self):
        """データベースとテーブルの初期化"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 外部キー制約を有効化
            cursor.execute('PRAGMA foreign_keys = ON')
            
            # ユーザーテーブル
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    role TEXT DEFAULT 'user' CHECK(role IN ('user', 'manager', 'admin')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 顔エンコーディングテーブル（複数登録可能）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS face_encodings (
                    encoding_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    encoding BLOB NOT NULL,
                    image_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
                )
            ''')
            
            # 勤怠記録テーブル
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS attendances (
                    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    clock_in_at TIMESTAMP NOT NULL,
                    clock_out_at TIMESTAMP,
                    status TEXT DEFAULT 'working' CHECK(status IN ('working', 'break', 'completed')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
                )
            ''')
            
            # 休憩記録テーブル（複数回対応）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS breaks (
                    break_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attendance_id INTEGER NOT NULL,
                    break_start_at TIMESTAMP NOT NULL,
                    break_end_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (attendance_id) REFERENCES attendances(attendance_id) ON DELETE CASCADE
                )
            ''')
            
            # 認証ログテーブル
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS recognition_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    recognized BOOLEAN NOT NULL,
                    confidence REAL,
                    action TEXT DEFAULT 'recognition',
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
                )
            ''')
            
            # 勤怠修正履歴テーブル
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS attendance_corrections (
                    correction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attendance_id INTEGER NOT NULL,
                    corrected_by INTEGER NOT NULL,
                    field_name TEXT NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (attendance_id) REFERENCES attendances(attendance_id) ON DELETE CASCADE,
                    FOREIGN KEY (corrected_by) REFERENCES users(user_id) ON DELETE CASCADE
                )
            ''')
            
            # インデックスの作成
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_name ON users(name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_role ON users(role)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_face_user_id ON face_encodings(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_attendance_user_id ON attendances(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendances(clock_in_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_attendance_status ON attendances(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_break_attendance ON breaks(attendance_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_timestamp ON recognition_logs(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_log_user ON recognition_logs(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_correction_attendance ON attendance_corrections(attendance_id)')
    
    # ===== ユーザー操作 =====
    def create_user(self, name: str, role: str = 'user') -> Optional[int]:
        """新しいユーザーを作成"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO users (name, role) VALUES (?, ?)',
                    (name, role)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error creating user: {e}")
            return None
    
    def get_user(self, user_id: int) -> Optional[User]:
        """ユーザーIDでユーザーを取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            if row:
                return User(
                    user_id=row['user_id'],
                    name=row['name'],
                    role=row['role'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
            return None
    
    def get_all_users(self) -> List[User]:
        """全ユーザーを取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
            rows = cursor.fetchall()
            return [
                User(
                    user_id=row['user_id'],
                    name=row['name'],
                    role=row['role'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
                for row in rows
            ]
    
    def update_user(self, user_id: int, name: Optional[str] = None, 
                   role: Optional[str] = None) -> bool:
        """ユーザー情報を更新"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                updates = []
                params = []
                
                if name:
                    updates.append('name = ?')
                    params.append(name)
                if role:
                    updates.append('role = ?')
                    params.append(role)
                
                if not updates:
                    return False
                
                updates.append('updated_at = CURRENT_TIMESTAMP')
                params.append(user_id)
                
                query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
                cursor.execute(query, params)
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating user: {e}")
            return False
    
    def delete_user(self, user_id: int) -> bool:
        """ユーザーを削除"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
            return cursor.rowcount > 0
    
    # ===== 顔エンコーディング操作 =====
    def save_face_encoding(self, user_id: int, encoding: np.ndarray, 
                          image_path: Optional[str] = None) -> Optional[int]:
        """顔エンコーディングを保存"""
        try:
            encoding_binary = pickle.dumps(encoding)
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO face_encodings (user_id, encoding, image_path) VALUES (?, ?, ?)',
                    (user_id, encoding_binary, image_path)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error saving face encoding: {e}")
            return None
    
    def get_face_encodings(self, user_id: int) -> List[np.ndarray]:
        """ユーザーの顔エンコーディングを取得（複数）"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT encoding FROM face_encodings WHERE user_id = ?',
                (user_id,)
            )
            rows = cursor.fetchall()
            return [pickle.loads(row['encoding']) for row in rows]
    
    def get_all_face_encodings(self) -> List[Tuple[int, np.ndarray]]:
        """全ての顔エンコーディングを取得 (user_id, encoding)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT user_id, encoding FROM face_encodings')
            rows = cursor.fetchall()
            return [(row['user_id'], pickle.loads(row['encoding'])) for row in rows]
    
    def delete_face_encoding(self, encoding_id: int) -> bool:
        """顔エンコーディングを削除"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM face_encodings WHERE encoding_id = ?', (encoding_id,))
            return cursor.rowcount > 0
    
    # ===== 勤怠記録操作 =====
    def clock_in(self, user_id: int) -> Optional[int]:
        """出勤を記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''INSERT INTO attendances (user_id, clock_in_at, status) 
                       VALUES (?, CURRENT_TIMESTAMP, 'working')''',
                    (user_id,)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error clocking in: {e}")
            return None
    
    def clock_out(self, attendance_id: int) -> bool:
        """退勤を記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''UPDATE attendances 
                       SET clock_out_at = CURRENT_TIMESTAMP, 
                           status = 'completed',
                           updated_at = CURRENT_TIMESTAMP
                       WHERE attendance_id = ?''',
                    (attendance_id,)
                )
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error clocking out: {e}")
            return False
    
    def get_today_attendance(self, user_id: int) -> Optional[Attendance]:
        """今日の勤怠記録を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT * FROM attendances 
                   WHERE user_id = ? 
                   AND DATE(clock_in_at) = DATE('now', 'localtime')
                   ORDER BY clock_in_at DESC LIMIT 1''',
                (user_id,)
            )
            row = cursor.fetchone()
            if row:
                return Attendance(
                    attendance_id=row['attendance_id'],
                    user_id=row['user_id'],
                    clock_in_at=datetime.fromisoformat(row['clock_in_at']),
                    clock_out_at=datetime.fromisoformat(row['clock_out_at']) if row['clock_out_at'] else None,
                    status=row['status'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
            return None
    
    def get_attendance(self, attendance_id: int) -> Optional[Attendance]:
        """勤怠記録を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM attendances WHERE attendance_id = ?', (attendance_id,))
            row = cursor.fetchone()
            if row:
                return Attendance(
                    attendance_id=row['attendance_id'],
                    user_id=row['user_id'],
                    clock_in_at=datetime.fromisoformat(row['clock_in_at']),
                    clock_out_at=datetime.fromisoformat(row['clock_out_at']) if row['clock_out_at'] else None,
                    status=row['status'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
            return None
    
    def get_user_attendances(self, user_id: int, start_date: Optional[date] = None, 
                            end_date: Optional[date] = None) -> List[Attendance]:
        """ユーザーの勤怠履歴を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = 'SELECT * FROM attendances WHERE user_id = ?'
            params = [user_id]
            
            if start_date:
                query += ' AND DATE(clock_in_at) >= ?'
                params.append(start_date.isoformat())
            if end_date:
                query += ' AND DATE(clock_in_at) <= ?'
                params.append(end_date.isoformat())
            
            query += ' ORDER BY clock_in_at DESC'
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                Attendance(
                    attendance_id=row['attendance_id'],
                    user_id=row['user_id'],
                    clock_in_at=datetime.fromisoformat(row['clock_in_at']),
                    clock_out_at=datetime.fromisoformat(row['clock_out_at']) if row['clock_out_at'] else None,
                    status=row['status'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
                for row in rows
            ]
    
    def update_attendance_status(self, attendance_id: int, status: str) -> bool:
        """勤怠ステータスを更新"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''UPDATE attendances 
                       SET status = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE attendance_id = ?''',
                    (status, attendance_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating attendance status: {e}")
            return False
    
    # ===== 休憩記録操作 =====
    def start_break(self, attendance_id: int) -> Optional[int]:
        """休憩開始を記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # 勤怠ステータスを'break'に更新
                cursor.execute(
                    '''UPDATE attendances 
                       SET status = 'break', updated_at = CURRENT_TIMESTAMP
                       WHERE attendance_id = ?''',
                    (attendance_id,)
                )
                # 休憩記録を作成
                cursor.execute(
                    '''INSERT INTO breaks (attendance_id, break_start_at) 
                       VALUES (?, CURRENT_TIMESTAMP)''',
                    (attendance_id,)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error starting break: {e}")
            return None
    
    def end_break(self, break_id: int, attendance_id: int) -> bool:
        """休憩終了を記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # 休憩終了時刻を更新
                cursor.execute(
                    '''UPDATE breaks 
                       SET break_end_at = CURRENT_TIMESTAMP
                       WHERE break_id = ?''',
                    (break_id,)
                )
                # 勤怠ステータスを'working'に戻す
                cursor.execute(
                    '''UPDATE attendances 
                       SET status = 'working', updated_at = CURRENT_TIMESTAMP
                       WHERE attendance_id = ?''',
                    (attendance_id,)
                )
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error ending break: {e}")
            return False
    
    def get_active_break(self, attendance_id: int) -> Optional[Break]:
        """進行中の休憩を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT * FROM breaks 
                   WHERE attendance_id = ? AND break_end_at IS NULL
                   ORDER BY break_start_at DESC LIMIT 1''',
                (attendance_id,)
            )
            row = cursor.fetchone()
            if row:
                return Break(
                    break_id=row['break_id'],
                    attendance_id=row['attendance_id'],
                    break_start_at=datetime.fromisoformat(row['break_start_at']),
                    break_end_at=datetime.fromisoformat(row['break_end_at']) if row['break_end_at'] else None,
                    created_at=datetime.fromisoformat(row['created_at'])
                )
            return None
    
    def get_breaks_by_attendance(self, attendance_id: int) -> List[Break]:
        """勤怠記録に紐づく全ての休憩を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT * FROM breaks 
                   WHERE attendance_id = ?
                   ORDER BY break_start_at''',
                (attendance_id,)
            )
            rows = cursor.fetchall()
            return [
                Break(
                    break_id=row['break_id'],
                    attendance_id=row['attendance_id'],
                    break_start_at=datetime.fromisoformat(row['break_start_at']),
                    break_end_at=datetime.fromisoformat(row['break_end_at']) if row['break_end_at'] else None,
                    created_at=datetime.fromisoformat(row['created_at'])
                )
                for row in rows
            ]
    
    # ===== 認証ログ操作 =====
    def log_recognition(self, user_id: Optional[int], recognized: bool, 
                       confidence: float = 0.0, action: str = 'recognition') -> Optional[int]:
        """認証ログを記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''INSERT INTO recognition_logs 
                       (user_id, recognized, confidence, action) 
                       VALUES (?, ?, ?, ?)''',
                    (user_id, recognized, confidence, action)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error logging recognition: {e}")
            return None
    
    def get_recent_logs(self, limit: int = 50) -> List[RecognitionLog]:
        """最近の認証ログを取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT * FROM recognition_logs 
                   ORDER BY timestamp DESC LIMIT ?''',
                (limit,)
            )
            rows = cursor.fetchall()
            return [
                RecognitionLog(
                    log_id=row['log_id'],
                    user_id=row['user_id'],
                    recognized=bool(row['recognized']),
                    confidence=row['confidence'],
                    action=row['action'],
                    timestamp=datetime.fromisoformat(row['timestamp'])
                )
                for row in rows
            ]
    
    # ===== 勤怠修正履歴操作 =====
    def log_attendance_correction(self, attendance_id: int, corrected_by: int,
                                  field_name: str, old_value: str, new_value: str,
                                  reason: str = "") -> Optional[int]:
        """勤怠修正履歴を記録"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    '''INSERT INTO attendance_corrections 
                       (attendance_id, corrected_by, field_name, old_value, new_value, reason)
                       VALUES (?, ?, ?, ?, ?, ?)''',
                    (attendance_id, corrected_by, field_name, old_value, new_value, reason)
                )
                return cursor.lastrowid
        except Exception as e:
            print(f"Error logging correction: {e}")
            return None
    
    def get_corrections_by_attendance(self, attendance_id: int) -> List[AttendanceCorrection]:
        """勤怠記録の修正履歴を取得"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT * FROM attendance_corrections 
                   WHERE attendance_id = ?
                   ORDER BY created_at DESC''',
                (attendance_id,)
            )
            rows = cursor.fetchall()
            return [
                AttendanceCorrection(
                    correction_id=row['correction_id'],
                    attendance_id=row['attendance_id'],
                    corrected_by=row['corrected_by'],
                    field_name=row['field_name'],
                    old_value=row['old_value'],
                    new_value=row['new_value'],
                    reason=row['reason'],
                    created_at=datetime.fromisoformat(row['created_at'])
                )
                for row in rows
            ]
