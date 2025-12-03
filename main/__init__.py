"""
Mainパッケージ初期化
"""
from flask import Flask
from flask_cors import CORS


def create_app():
    """Flaskアプリケーションを作成"""
    app = Flask(__name__)
    
    # CORS設定（React開発サーバーからのアクセスを許可）
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:5173"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # ルーティングを登録
    from main.routes import api
    app.register_blueprint(api, url_prefix='/api')
    
    return app
