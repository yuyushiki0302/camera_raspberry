# 顔認証勤怠管理システム

Flask + React + SQLiteを使用した顔認証による勤怠管理システム

## 機能

### 勤怠管理
- ✅ **顔認証による出勤打刻**
- ✅ **顔認証による退勤打刻**
- ✅ **顔認証による休憩開始/終了**（複数回対応）
- ✅ **今日の勤怠状況確認**
- ✅ **勤怠履歴の取得**（期間指定可能）
- ✅ **全ユーザーの勤怠状況確認**（管理者向け）

### ユーザー管理
- ✅ **ユーザー登録**（一般/マネージャー/管理者）
- ✅ **顔データ登録**（複数登録可能）
- ✅ **ユーザー情報更新**
- ✅ **認証ログ記録**（成功/失敗の全履歴）

### セキュリティ
- ✅ **認証失敗ログ**（不正アクセス検知）
- ✅ **勤怠修正履歴**（改ざん防止）
- ✅ **外部キー制約**によるデータ整合性保証

## 技術スタック

### バックエンド
- **Flask 3.0.0** - Webフレームワーク
- **Flask-CORS 4.0.0** - CORS対応
- **face-recognition 1.3.0** - 顔認証
- **OpenCV 4.8.1** - 画像処理
- **SQLite** - データベース

### データベース設計

#### Usersテーブル
```sql
- user_id (PK)
- name
- role (user/manager/admin)
- created_at
- updated_at
```

#### FaceEncodingsテーブル（複数登録対応）
```sql
- encoding_id (PK)
- user_id (FK)
- encoding (BLOB)
- image_path
- created_at
```

#### Attendancesテーブル
```sql
- attendance_id (PK)
- user_id (FK)
- clock_in_at
- clock_out_at (NULL可)
- status (working/break/completed)
- created_at
- updated_at
```

#### Breaksテーブル（複数休憩対応）
```sql
- break_id (PK)
- attendance_id (FK)
- break_start_at
- break_end_at (NULL可)
- created_at
```

#### RecognitionLogsテーブル
```sql
- log_id (PK)
- user_id (FK)
- recognized (成功/失敗)
- confidence
- action (clock_in/clock_out/break_start/break_end)
- timestamp
```

#### AttendanceCorrectionsテーブル
```sql
- correction_id (PK)
- attendance_id (FK)
- corrected_by (FK)
- field_name
- old_value
- new_value
- reason
- created_at
```

## ディレクトリ構造

```
camera_raspberry/
├── app.py                           # エントリーポイント
├── config.py                        # アプリケーション設定
├── requirements.txt                 # Python依存関係
├── API_SPEC.md                      # API仕様書
├── Dockerfile                       # Dockerイメージ定義
├── docker-compose.yml               # Docker Compose設定
├── main/
│   ├── __init__.py                 # Flaskアプリ初期化
│   ├── routes.py                   # 勤怠管理APIルーティング
│   ├── models.py                   # データモデル
│   ├── database.py                 # データベース操作
│   ├── face_recognition_service.py # 顔認証サービス
│   ├── static/
│   └── templates/
│       └── index.html
└── data/                           # データベースファイル
    └── face_recognition.db         # SQLite DB
```

## セットアップ

### 前提条件
- Python 3.10以上
- Docker & Docker Compose（コンテナ実行の場合）

### ローカル開発

1. **仮想環境の作成**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. **依存関係のインストール**
```powershell
pip install -r requirements.txt
```

3. **サーバー起動**
```powershell
python app.py
```

サーバーは `http://localhost:5000` で起動

### Docker環境（推奨）

```powershell
# ビルド＆起動
docker-compose up --build

# バックグラウンド起動
docker-compose up -d

# 停止
docker-compose down
```

## API使用例

### 1. ユーザー作成
```bash
POST http://localhost:5000/api/users
Content-Type: application/json

{
  "name": "山田太郎",
  "role": "user"
}
```

### 2. 顔登録
```bash
POST http://localhost:5000/api/faces/register
Content-Type: application/json

{
  "user_id": 1,
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 3. 出勤打刻
```bash
POST http://localhost:5000/api/attendance/clock-in
Content-Type: application/json

{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

**レスポンス:**
```json
{
  "success": true,
  "message": "Clocked in successfully",
  "user": {
    "user_id": 1,
    "name": "山田太郎",
    "role": "user"
  },
  "attendance": {
    "attendance_id": 1,
    "clock_in_at": "2025-12-03T09:00:00",
    "status": "working"
  },
  "confidence": 0.95
}
```

### 4. 休憩開始
```bash
POST http://localhost:5000/api/attendance/break-start
Content-Type: application/json

{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 5. 休憩終了
```bash
POST http://localhost:5000/api/attendance/break-end
Content-Type: application/json

{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 6. 退勤打刻
```bash
POST http://localhost:5000/api/attendance/clock-out
Content-Type: application/json

{
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

### 7. 今日の勤怠確認
```bash
GET http://localhost:5000/api/attendance/today/1
```

### 8. 勤怠履歴取得
```bash
GET http://localhost:5000/api/attendance/history/1?start_date=2025-12-01&end_date=2025-12-31
```

詳細なAPI仕様は [API_SPEC.md](./API_SPEC.md) を参照してください。

## ワークフロー

### 通常の1日の流れ

1. **出勤** → カメラで顔認証 → 出勤記録
2. **休憩開始** → カメラで顔認証 → 休憩開始記録
3. **休憩終了** → カメラで顔認証 → 勤務再開
4. **退勤** → カメラで顔認証 → 退勤記録

### エラーハンドリング

- **顔検出失敗** → エラーメッセージ表示、ログ記録
- **顔認証失敗** → 認証失敗ログ記録（セキュリティ）
- **二重打刻防止** → 既に出勤済みの場合はエラー
- **休憩中の退勤防止** → 休憩を終了してから退勤

## 設定

### 環境変数 (.env)
```bash
DATABASE_PATH=face_recognition.db
SECRET_KEY=your-secret-key
FLASK_DEBUG=True
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
FACE_RECOGNITION_TOLERANCE=0.6
```

### 顔認証精度調整
`main/face_recognition_service.py` の `tolerance` パラメータで調整
- デフォルト: 0.6
- 低い値 (0.4-0.5): より厳格（偽陽性↓、偽陰性↑）
- 高い値 (0.7-0.8): より緩い（偽陽性↑、偽陰性↓)

## トラブルシューティング

### face_recognitionのインストール失敗
→ [INSTALL_GUIDE.md](./INSTALL_GUIDE.md) を参照

### ポート衝突
→ `app.py` または `docker-compose.yml` でポート変更

### データベース初期化
```powershell
# データベースファイルを削除して再起動
rm face_recognition.db
python app.py
```

## 今後の実装予定

- [ ] JWT認証
- [ ] 勤怠修正機能（管理者権限）
- [ ] 統計・レポート機能
- [ ] メール通知（打刻忘れアラート）
- [ ] リアルタイムカメラストリーミング
- [ ] Reactフロントエンド
- [ ] モバイルアプリ対応

## ライセンス

MIT License
