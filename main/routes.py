"""
Flaskルーティング定義 - 顔認証勤怠管理システム
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, date
from main.database import Database

# face_recognitionパッケージの有無を確認
try:
    from main.face_recognition_service import FaceRecognitionService
except ImportError:
    print("⚠️ face_recognition not installed, using mock service")
    from main.face_recognition_service_mock import FaceRecognitionService

# Blueprintの作成
api = Blueprint('api', __name__)

# データベースと顔認証サービスの初期化
db = Database()
face_service = FaceRecognitionService()

# 起動時に既知の顔をロード
face_service.load_known_faces(db.get_all_face_encodings())


@api.route('/health', methods=['GET'])
def health_check():
    """ヘルスチェック"""
    return jsonify({'status': 'ok', 'message': 'Face Recognition API is running'})


# ユーザー管理API
@api.route('/users', methods=['GET'])
def get_users():
    """全ユーザーを取得"""
    users = db.get_all_users()
    return jsonify({
        'success': True,
        'users': [user.to_dict() for user in users]
    })


@api.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """特定のユーザーを取得"""
    user = db.get_user(user_id)
    if user:
        return jsonify({
            'success': True,
            'user': user.to_dict()
        })
    return jsonify({
        'success': False,
        'message': 'User not found'
    }), 404


@api.route('/users', methods=['POST'])
def create_user():
    """新しいユーザーを作成"""
    data = request.get_json()
    
    if not data or 'name' not in data:
        return jsonify({
            'success': False,
            'message': 'Name is required'
        }), 400
    
    role = data.get('role', 'user')
    if role not in ['user', 'manager', 'admin']:
        return jsonify({
            'success': False,
            'message': 'Invalid role. Must be user, manager, or admin'
        }), 400
    
    user_id = db.create_user(data['name'], role)
    
    if user_id:
        return jsonify({
            'success': True,
            'user_id': user_id,
            'message': 'User created successfully'
        }), 201
    
    return jsonify({
        'success': False,
        'message': 'Failed to create user'
    }), 500


@api.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """ユーザー情報を更新"""
    data = request.get_json()
    
    if not data:
        return jsonify({
            'success': False,
            'message': 'No data provided'
        }), 400
    
    name = data.get('name')
    role = data.get('role')
    
    if role and role not in ['user', 'manager', 'admin']:
        return jsonify({
            'success': False,
            'message': 'Invalid role'
        }), 400
    
    if db.update_user(user_id, name, role):
        return jsonify({
            'success': True,
            'message': 'User updated successfully'
        })
    
    return jsonify({
        'success': False,
        'message': 'Failed to update user'
    }), 500


@api.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    """ユーザーを削除"""
    if db.delete_user(user_id):
        # 顔データを再ロード
        face_service.load_known_faces(db.get_all_face_encodings())
        return jsonify({
            'success': True,
            'message': 'User deleted successfully'
        })
    
    return jsonify({
        'success': False,
        'message': 'User not found'
    }), 404


# 顔認証API
@api.route('/faces/register', methods=['POST'])
def register_face():
    """顔を登録"""
    data = request.get_json()
    
    if not data or 'user_id' not in data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'user_id and image are required'
        }), 400
    
    user_id = data['user_id']
    image_base64 = data['image']
    
    # ユーザーの存在確認
    user = db.get_user(user_id)
    if not user:
        return jsonify({
            'success': False,
            'message': 'User not found'
        }), 404
    
    # 顔エンコーディングを生成
    encoding = face_service.encode_face_from_base64(image_base64)
    
    if encoding is None:
        return jsonify({
            'success': False,
            'message': 'No face detected in the image'
        }), 400
    
    # データベースに保存
    encoding_id = db.save_face_encoding(user_id, encoding)
    
    if encoding_id:
        # 既知の顔を再ロード
        face_service.load_known_faces(db.get_all_face_encodings())
        
        return jsonify({
            'success': True,
            'encoding_id': encoding_id,
            'message': 'Face registered successfully'
        }), 201
    
    return jsonify({
        'success': False,
        'message': 'Failed to save face encoding'
    }), 500


@api.route('/faces/recognize', methods=['POST'])
def recognize_face():
    """顔認証のみ（勤怠記録なし）"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    action = data.get('action', 'recognition')
    
    # 顔エンコーディングを生成
    encoding = face_service.encode_face_from_base64(image_base64)
    
    if encoding is None:
        # ログを記録（顔検出失敗）
        db.log_recognition(None, False, 0.0, action)
        return jsonify({
            'success': False,
            'message': 'No face detected in the image'
        }), 400
    
    # 顔認証
    user_id, confidence = face_service.recognize_face(encoding)
    
    # ログを記録
    db.log_recognition(user_id, user_id is not None, confidence, action)
    
    if user_id:
        user = db.get_user(user_id)
        return jsonify({
            'success': True,
            'recognized': True,
            'user': user.to_dict(),
            'confidence': confidence
        })
    
    return jsonify({
        'success': True,
        'recognized': False,
        'message': 'Face not recognized',
        'confidence': confidence
    })


@api.route('/faces/detect', methods=['POST'])
def detect_faces():
    """画像内の顔を検出"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    
    # 顔検出
    faces = face_service.detect_faces_in_image(image_base64)
    
    return jsonify({
        'success': True,
        'faces': faces,
        'count': len(faces)
    })


# ===== 勤怠管理API =====

@api.route('/attendance/clock-in', methods=['POST'])
def clock_in():
    """出勤打刻（顔認証）"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    
    # 顔認証
    encoding = face_service.encode_face_from_base64(image_base64)
    if encoding is None:
        db.log_recognition(None, False, 0.0, 'clock_in')
        return jsonify({
            'success': False,
            'message': 'No face detected'
        }), 400
    
    user_id, confidence = face_service.recognize_face(encoding)
    
    if not user_id:
        db.log_recognition(None, False, confidence, 'clock_in')
        return jsonify({
            'success': False,
            'message': 'Face not recognized'
        }), 401
    
    # 認証成功 - ログ記録
    db.log_recognition(user_id, True, confidence, 'clock_in')
    
    # 今日既に出勤しているかチェック
    today_attendance = db.get_today_attendance(user_id)
    if today_attendance:
        return jsonify({
            'success': False,
            'message': 'Already clocked in today',
            'attendance': today_attendance.to_dict()
        }), 409
    
    # 出勤記録
    attendance_id = db.clock_in(user_id)
    
    if attendance_id:
        user = db.get_user(user_id)
        attendance = db.get_attendance(attendance_id)
        return jsonify({
            'success': True,
            'message': 'Clocked in successfully',
            'user': user.to_dict(),
            'attendance': attendance.to_dict(),
            'confidence': confidence
        }), 201
    
    return jsonify({
        'success': False,
        'message': 'Failed to clock in'
    }), 500


@api.route('/attendance/clock-out', methods=['POST'])
def clock_out():
    """退勤打刻（顔認証）"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    
    # 顔認証
    encoding = face_service.encode_face_from_base64(image_base64)
    if encoding is None:
        db.log_recognition(None, False, 0.0, 'clock_out')
        return jsonify({
            'success': False,
            'message': 'No face detected'
        }), 400
    
    user_id, confidence = face_service.recognize_face(encoding)
    
    if not user_id:
        db.log_recognition(None, False, confidence, 'clock_out')
        return jsonify({
            'success': False,
            'message': 'Face not recognized'
        }), 401
    
    # 認証成功
    db.log_recognition(user_id, True, confidence, 'clock_out')
    
    # 今日の出勤記録を取得
    today_attendance = db.get_today_attendance(user_id)
    
    if not today_attendance:
        return jsonify({
            'success': False,
            'message': 'No clock-in record found for today'
        }), 404
    
    if today_attendance.clock_out_at:
        return jsonify({
            'success': False,
            'message': 'Already clocked out',
            'attendance': today_attendance.to_dict()
        }), 409
    
    # 退勤記録
    if db.clock_out(today_attendance.attendance_id):
        user = db.get_user(user_id)
        attendance = db.get_attendance(today_attendance.attendance_id)
        return jsonify({
            'success': True,
            'message': 'Clocked out successfully',
            'user': user.to_dict(),
            'attendance': attendance.to_dict(),
            'confidence': confidence
        })
    
    return jsonify({
        'success': False,
        'message': 'Failed to clock out'
    }), 500


@api.route('/attendance/break-start', methods=['POST'])
def break_start():
    """休憩開始（顔認証）"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    
    # 顔認証
    encoding = face_service.encode_face_from_base64(image_base64)
    if encoding is None:
        db.log_recognition(None, False, 0.0, 'break_start')
        return jsonify({
            'success': False,
            'message': 'No face detected'
        }), 400
    
    user_id, confidence = face_service.recognize_face(encoding)
    
    if not user_id:
        db.log_recognition(None, False, confidence, 'break_start')
        return jsonify({
            'success': False,
            'message': 'Face not recognized'
        }), 401
    
    # 認証成功
    db.log_recognition(user_id, True, confidence, 'break_start')
    
    # 今日の出勤記録を取得
    today_attendance = db.get_today_attendance(user_id)
    
    if not today_attendance:
        return jsonify({
            'success': False,
            'message': 'No clock-in record found'
        }), 404
    
    if today_attendance.status == 'break':
        return jsonify({
            'success': False,
            'message': 'Already on break'
        }), 409
    
    if today_attendance.clock_out_at:
        return jsonify({
            'success': False,
            'message': 'Already clocked out'
        }), 409
    
    # 休憩開始
    break_id = db.start_break(today_attendance.attendance_id)
    
    if break_id:
        user = db.get_user(user_id)
        return jsonify({
            'success': True,
            'message': 'Break started',
            'user': user.to_dict(),
            'break_id': break_id,
            'confidence': confidence
        })
    
    return jsonify({
        'success': False,
        'message': 'Failed to start break'
    }), 500


@api.route('/attendance/break-end', methods=['POST'])
def break_end():
    """休憩終了（顔認証）"""
    data = request.get_json()
    
    if not data or 'image' not in data:
        return jsonify({
            'success': False,
            'message': 'image is required'
        }), 400
    
    image_base64 = data['image']
    
    # 顔認証
    encoding = face_service.encode_face_from_base64(image_base64)
    if encoding is None:
        db.log_recognition(None, False, 0.0, 'break_end')
        return jsonify({
            'success': False,
            'message': 'No face detected'
        }), 400
    
    user_id, confidence = face_service.recognize_face(encoding)
    
    if not user_id:
        db.log_recognition(None, False, confidence, 'break_end')
        return jsonify({
            'success': False,
            'message': 'Face not recognized'
        }), 401
    
    # 認証成功
    db.log_recognition(user_id, True, confidence, 'break_end')
    
    # 今日の出勤記録を取得
    today_attendance = db.get_today_attendance(user_id)
    
    if not today_attendance:
        return jsonify({
            'success': False,
            'message': 'No clock-in record found'
        }), 404
    
    if today_attendance.status != 'break':
        return jsonify({
            'success': False,
            'message': 'Not on break'
        }), 409
    
    # 進行中の休憩を取得
    active_break = db.get_active_break(today_attendance.attendance_id)
    
    if not active_break:
        return jsonify({
            'success': False,
            'message': 'No active break found'
        }), 404
    
    # 休憩終了
    if db.end_break(active_break.break_id, today_attendance.attendance_id):
        user = db.get_user(user_id)
        return jsonify({
            'success': True,
            'message': 'Break ended',
            'user': user.to_dict(),
            'confidence': confidence
        })
    
    return jsonify({
        'success': False,
        'message': 'Failed to end break'
    }), 500


@api.route('/attendance/today/<int:user_id>', methods=['GET'])
def get_today_attendance(user_id):
    """今日の勤怠状況を取得"""
    attendance = db.get_today_attendance(user_id)
    
    if not attendance:
        return jsonify({
            'success': True,
            'attendance': None,
            'message': 'No attendance record for today'
        })
    
    # 休憩記録も取得
    breaks = db.get_breaks_by_attendance(attendance.attendance_id)
    
    return jsonify({
        'success': True,
        'attendance': attendance.to_dict(),
        'breaks': [b.to_dict() for b in breaks]
    })


@api.route('/attendance/history/<int:user_id>', methods=['GET'])
def get_attendance_history(user_id):
    """勤怠履歴を取得"""
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    start_date = date.fromisoformat(start_date_str) if start_date_str else None
    end_date = date.fromisoformat(end_date_str) if end_date_str else None
    
    attendances = db.get_user_attendances(user_id, start_date, end_date)
    
    # 各勤怠記録の休憩も取得
    result = []
    for att in attendances:
        breaks = db.get_breaks_by_attendance(att.attendance_id)
        result.append({
            'attendance': att.to_dict(),
            'breaks': [b.to_dict() for b in breaks]
        })
    
    return jsonify({
        'success': True,
        'records': result
    })


@api.route('/attendance/all', methods=['GET'])
def get_all_attendances():
    """全ユーザーの今日の勤怠状況を取得（管理者用）"""
    users = db.get_all_users()
    results = []
    
    for user in users:
        attendance = db.get_today_attendance(user.user_id)
        results.append({
            'user': user.to_dict(),
            'attendance': attendance.to_dict() if attendance else None
        })
    
    return jsonify({
        'success': True,
        'attendances': results
    })


# 認証ログAPI
@api.route('/logs', methods=['GET'])
def get_logs():
    """認証ログを取得"""
    limit = request.args.get('limit', 50, type=int)
    logs = db.get_recent_logs(limit)
    
    return jsonify({
        'success': True,
        'logs': [log.to_dict() for log in logs]
    })
