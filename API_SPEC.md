# 顔認証勤怠管理システム - API仕様書

## 概要
顔認証による勤怠管理システムのREST API仕様

## ベースURL
```
http://localhost:5000/api
```

## 認証
現バージョンでは認証なし（今後JWT実装予定）

---

## エンドポイント一覧

### ヘルスチェック
**GET** `/health`

サーバー稼働確認

---

## ユーザー管理

### 全ユーザー取得
**GET** `/users`

**Response:**
```json
{
  "success": true,
  "users": [
    {
      "user_id": 1,
      "name": "山田太郎",
      "role": "user",
      "created_at": "2025-12-03T10:00:00",
      "updated_at": "2025-12-03T10:00:00"
    }
  ]
}
```

### ユーザー作成
**POST** `/users`

**Request:**
```json
{
  "name": "山田太郎",
  "role": "user"  // user, manager, admin
}
```

**Response:**
```json
{
  "success": true,
  "user_id": 1,
  "message": "User created successfully"
}
```

### ユーザー更新
**PUT** `/users/{user_id}`

**Request:**
```json
{
  "name": "山田花子",
  "role": "manager"
}
```

### ユーザー削除
**DELETE** `/users/{user_id}`

---

## 顔登録・認証

### 顔登録
**POST** `/faces/register`

**Request:**
```json
{
  "user_id": 1,
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

**Response:**
```json
{
  "success": true,
  "encoding_id": 1,
  "message": "Face registered successfully"
}
```

### 顔認証（テスト用）
**POST** `/faces/recognize`

勤怠記録を行わない顔認証のみ

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ...",
  "action": "recognition"  // オプション
}
```

**Response:**
```json
{
  "success": true,
  "recognized": true,
  "user": {
    "user_id": 1,
    "name": "山田太郎",
    "role": "user"
  },
  "confidence": 0.95
}
```

### 顔検出
**POST** `/faces/detect`

画像内の顔を検出

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

---

## 勤怠管理

### 出勤打刻
**POST** `/attendance/clock-in`

顔認証で出勤を記録

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

**Response:**
```json
{
  "success": true,
  "message": "Clocked in successfully",
  "user": {
    "user_id": 1,
    "name": "山田太郎"
  },
  "attendance": {
    "attendance_id": 1,
    "user_id": 1,
    "clock_in_at": "2025-12-03T09:00:00",
    "clock_out_at": null,
    "status": "working"
  },
  "confidence": 0.95
}
```

### 退勤打刻
**POST** `/attendance/clock-out`

顔認証で退勤を記録

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 休憩開始
**POST** `/attendance/break-start`

顔認証で休憩開始を記録

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

**Response:**
```json
{
  "success": true,
  "message": "Break started",
  "user": {
    "user_id": 1,
    "name": "山田太郎"
  },
  "break_id": 1,
  "confidence": 0.95
}
```

### 休憩終了
**POST** `/attendance/break-end`

顔認証で休憩終了を記録

**Request:**
```json
{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 今日の勤怠状況取得
**GET** `/attendance/today/{user_id}`

**Response:**
```json
{
  "success": true,
  "attendance": {
    "attendance_id": 1,
    "user_id": 1,
    "clock_in_at": "2025-12-03T09:00:00",
    "clock_out_at": null,
    "status": "working"
  },
  "breaks": [
    {
      "break_id": 1,
      "attendance_id": 1,
      "break_start_at": "2025-12-03T12:00:00",
      "break_end_at": "2025-12-03T13:00:00"
    }
  ]
}
```

### 勤怠履歴取得
**GET** `/attendance/history/{user_id}?start_date=2025-12-01&end_date=2025-12-31`

**Query Parameters:**
- `start_date` (optional): 開始日 (YYYY-MM-DD)
- `end_date` (optional): 終了日 (YYYY-MM-DD)

**Response:**
```json
{
  "success": true,
  "records": [
    {
      "attendance": {
        "attendance_id": 1,
        "clock_in_at": "2025-12-03T09:00:00",
        "clock_out_at": "2025-12-03T18:00:00",
        "status": "completed"
      },
      "breaks": [...]
    }
  ]
}
```

### 全ユーザーの今日の勤怠取得（管理者用）
**GET** `/attendance/all`

**Response:**
```json
{
  "success": true,
  "attendances": [
    {
      "user": {
        "user_id": 1,
        "name": "山田太郎"
      },
      "attendance": {
        "attendance_id": 1,
        "clock_in_at": "2025-12-03T09:00:00",
        "status": "working"
      }
    }
  ]
}
```

---

## 認証ログ

### 認証ログ取得
**GET** `/logs?limit=50`

**Query Parameters:**
- `limit` (optional): 取得件数 (デフォルト: 50)

**Response:**
```json
{
  "success": true,
  "logs": [
    {
      "log_id": 1,
      "user_id": 1,
      "recognized": true,
      "confidence": 0.95,
      "action": "clock_in",
      "timestamp": "2025-12-03T09:00:00"
    }
  ]
}
```

---

## エラーレスポンス

### 400 Bad Request
```json
{
  "success": false,
  "message": "image is required"
}
```

### 401 Unauthorized
```json
{
  "success": false,
  "message": "Face not recognized"
}
```

### 404 Not Found
```json
{
  "success": false,
  "message": "User not found"
}
```

### 409 Conflict
```json
{
  "success": false,
  "message": "Already clocked in today"
}
```

### 500 Internal Server Error
```json
{
  "success": false,
  "message": "Failed to clock in"
}
```

---

## ステータス

### 勤怠ステータス (status)
- `working`: 勤務中
- `break`: 休憩中
- `completed`: 退勤済み

### ユーザー権限 (role)
- `user`: 一般ユーザー
- `manager`: マネージャー
- `admin`: 管理者

### 認証アクション (action)
- `clock_in`: 出勤
- `clock_out`: 退勤
- `break_start`: 休憩開始
- `break_end`: 休憩終了
- `recognition`: 認証のみ
