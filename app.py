"""
Flaskアプリケーションエントリーポイント
"""
from main import create_app

app = create_app()

if __name__ == '__main__':
    # デバッグモードで実行（本番環境では無効にすること）
    app.run(host='0.0.0.0', port=5000, debug=True)
