# 顔認証パッケージのインストールガイド

## face-recognitionのインストールに失敗する場合

`face-recognition`パッケージは`dlib`に依存しており、WindowsでビルドするにはCMakeが必要です。

### 解決方法1: CMakeをインストール（推奨）

1. CMakeをダウンロード: https://cmake.org/download/
2. インストール時に「Add CMake to the system PATH」にチェック
3. Visual Studio Build Toolsをインストール: https://visualstudio.microsoft.com/downloads/
   - 「Desktop development with C++」を選択
4. 再度インストール実行:
```powershell
pip install face-recognition
```

### 解決方法2: プリビルドバイナリを使用

```powershell
# 1. dlibのプリビルドバイナリをインストール
pip install https://github.com/jloh02/dlib/releases/download/v19.22/dlib-19.22.99-cp311-cp311-win_amd64.whl

# 2. face-recognitionをインストール
pip install face-recognition
```

### 解決方法3: Docker環境で実行（最も簡単）

Dockerを使用すれば、ビルド環境の問題を回避できます：

```powershell
docker-compose up --build
```

Dockerfileには必要な依存関係がすべて含まれています。

### 解決方法4: Anaconda/Miniconda環境を使用

```powershell
# conda環境でインストール
conda install -c conda-forge dlib
pip install face-recognition
```

## 現在のステータス

以下のパッケージは正常にインストール済みです：
- Flask
- Flask-CORS
- opencv-python
- numpy
- Pillow

`face-recognition`のみインストール保留中です。

## テスト実行

`face-recognition`なしでもFlaskサーバーは起動できますが、顔認証機能は使用できません：

```powershell
python app.py
```

サーバーが起動したら、ヘルスチェックでテスト：
```
http://localhost:5000/api/health
```
