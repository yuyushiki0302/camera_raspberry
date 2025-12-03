# Pythonベースイメージ
FROM python:3.10-slim

# 作業ディレクトリの設定
WORKDIR /app

# システム依存関係のインストール（OpenCV用）
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    cmake \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# requirements.txtをコピーして依存関係をインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションのコピー
COPY . .

# ポート公開
EXPOSE 5000

# アプリケーション起動
CMD ["python", "app.py"]
