# ローカル開発手順

## 前提

- Python 3.13
- uv
- Docker Compose
- ローカル認証は `MATERIALDB_AUTH_MODE=mock`

## セットアップ

```powershell
uv sync
Copy-Item .env.example .env
```

## DB / MinIO / API / Admin の起動

```powershell
docker compose up --build
```

主なURL:

- FastAPI: <http://localhost:8000>
- OpenAPI: <http://localhost:8000/docs>
- NiceGUI Admin: <http://localhost:8080>
- MinIO Console: <http://localhost:9001>

## マイグレーション

Docker Compose起動後に別ターミナルで実行します。

```powershell
uv run alembic upgrade head
```

初期マイグレーションでは、材料カテゴリと材料形状のseedも投入します。

## ローカル認証ヘッダー

閲覧ユーザー:

```text
X-Dev-User: local-viewer
X-Dev-Groups: material-db-viewer
```

管理者:

```text
X-Dev-User: local-admin
X-Dev-Groups: material-db-admin
```

GET系APIはadmin/viewerを許可し、POST/PUT/DELETE系APIはadminのみ許可します。

## テストと静的チェック

```powershell
uv run pytest
uv run ruff check .
```

## Phase 1 の対象範囲

Phase 1は材料マスタCRUDまでです。

- `material_categories`
- `material_forms`
- `materials`
- `material_variants`

MinIOはPhase 1では起動と設定のみ用意し、documents APIとpresigned URLフローは次フェーズで実装します。
