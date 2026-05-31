# 材料DB CRUDアプリ 設計書

作成日：2026-05-31  
対象：社内解析向け材料DB CRUDアプリ  
前提DB：PostgreSQL  
対象ソルバー：LS-DYNA  
対象材料モデル：MAT024、MAT125

---

## 1. 設計方針

本システムは、既存の解析条件設定アプリから参照可能な材料DBを提供する。  
構成は、材料DB APIを独立させ、解析条件設定アプリからAPI経由で材料データを参照する方式とする。

```mermaid
flowchart TD
    User[社内ユーザー] --> Cognito[Cognito SSO]
    Cognito --> AnalysisApp[解析条件設定アプリ<br>NiceGUI / ECS Fargate]
    Cognito --> AdminApp[材料DB管理画面<br>NiceGUI / ECS Fargate]

    AnalysisApp --> MaterialAPI[材料DB API<br>FastAPI / ECS Fargate]
    AdminApp --> MaterialAPI

    MaterialAPI --> RDS[(RDS PostgreSQL)]
    MaterialAPI --> S3[(S3<br>試験データ・レポート原本)]
```

---

## 2. 採用技術

| 項目 | 採用技術 |
|---|---|
| 管理画面 | NiceGUI |
| API | FastAPI |
| ORM | SQLAlchemy |
| マイグレーション | Alembic |
| DB | PostgreSQL / RDS |
| ファイル保管 | Amazon S3 |
| 認証 | Amazon Cognito |
| 実行環境 | ECS Fargate |
| コンテナレジストリ | ECR |
| ログ | CloudWatch Logs |
| 機密情報 | AWS Secrets Manager |

---

## 3. アプリケーション構成

### 3.1 推奨構成

```text
ECS Fargate
├─ analysis-condition-app
│   └─ 既存NiceGUI解析条件設定アプリ
│
├─ material-db-admin-app
│   └─ NiceGUI材料DB管理画面
│
└─ material-db-api
    └─ FastAPI材料DB API
```

既存解析条件設定アプリは、DBへ直接接続せず、材料DB APIを参照する。

---

## 4. 認証・認可設計

### 4.1 認証

Cognitoによる社内SSOを使用する。  
APIはCognito JWTを検証し、ユーザー識別とグループ情報を取得する。

### 4.2 Cognitoグループ

| グループ | 役割 |
|---|---|
| `material-db-admin` | 管理者 |
| `material-db-viewer` | 閲覧専用 |

### 4.3 API認可

FastAPI側でエンドポイントごとに権限をチェックする。

```text
GET系API:
  admin / viewer ともに許可

POST / PUT / DELETE系API:
  adminのみ許可
```

実装イメージ：

```python
def require_admin(user: AuthenticatedUser):
    if "material-db-admin" not in user.groups:
        raise HTTPException(status_code=403, detail="Admin permission required")
```

---

## 5. ドメインモデル設計

### 5.1 基本概念

```mermaid
erDiagram
    material_categories ||--o{ materials : has
    materials ||--o{ material_variants : has
    material_forms ||--o{ material_variants : has
    material_variants ||--o{ material_lots : has
    material_variants ||--o{ material_base_datasets : has
    material_base_datasets ||--o{ base_dataset_properties : has
    material_base_datasets ||--o{ base_dataset_curves : has
    base_dataset_curves ||--o{ base_dataset_curve_points : has
    material_base_datasets ||--o{ material_cards : referenced_by
    material_model_definitions ||--o{ material_cards : defines
    material_cards ||--o{ yu_parameter_sets : has
    yu_parameter_sets ||--o{ yu_parameters : has
    data_sources ||--o{ base_dataset_properties : source_of
    data_sources ||--o{ base_dataset_curves : source_of
    data_sources ||--o{ yu_parameters : source_of
```

---

## 6. DBテーブル設計

### 6.1 material_categories

材料カテゴリを管理する。

```sql
CREATE TABLE material_categories (
    id BIGSERIAL PRIMARY KEY,
    category_code INTEGER NOT NULL UNIQUE,
    category_name TEXT NOT NULL,
    parent_category_id BIGINT REFERENCES material_categories(id),
    description TEXT,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

初期カテゴリ例：

| category_code | category_name |
|---:|---|
| 10 | 純銅・高導電銅系 |
| 11 | りん青銅系 |
| 12 | コルソン合金系 |
| 13 | チタン銅系 |
| 14 | 洋白系 |
| 15 | その他銅合金系 |
| 19 | 銅系・詳細不明 |
| 20 | SUS系 |
| 21 | 鉄鋼系 |
| 30 | プラスチック・樹脂系 |
| 40 | その他非鉄金属系 |
| 90 | 仮登録・分類保留 |

---

### 6.2 material_forms

材料形状を管理する。

```sql
CREATE TABLE material_forms (
    id BIGSERIAL PRIMARY KEY,
    form_code TEXT NOT NULL UNIQUE,
    form_name TEXT NOT NULL,
    description TEXT,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);
```

初期値例：

| form_code | form_name |
|---|---|
| foil | 箔 |
| strip | 条 |
| sheet | 板 |
| wire | 線 |
| film | フィルム |
| bulk | バルク |
| unknown | 不明 |

---

### 6.3 materials

材料名を管理する。

```sql
CREATE TABLE materials (
    id BIGSERIAL PRIMARY KEY,
    category_id BIGINT NOT NULL REFERENCES material_categories(id),
    material_code TEXT NOT NULL,
    material_name TEXT NOT NULL,
    jis_code TEXT,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(category_id, material_code)
);
```

---

### 6.4 material_variants

解析条件設定アプリで実際に選択する材料単位。

```sql
CREATE TABLE material_variants (
    id BIGSERIAL PRIMARY KEY,
    material_id BIGINT NOT NULL REFERENCES materials(id),
    display_name TEXT NOT NULL,
    grade_name TEXT,
    grade_status TEXT NOT NULL DEFAULT 'unknown',
    temper TEXT,
    form_id BIGINT REFERENCES material_forms(id),
    nominal_thickness NUMERIC,
    thickness_unit TEXT,
    surface_treatment TEXT,
    default_card_id BIGINT,
    note TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_grade_status CHECK (
        grade_status IN ('known', 'unknown', 'none', 'not_applicable')
    )
);
```

`default_card_id` は `material_cards.id` を参照するが、循環参照を避けるため初期作成時はNULL許容とする。  
外部キー制約はマイグレーション後段で追加してもよい。

---

### 6.5 companies

仕入先、メーカー、試験会社を管理する。

```sql
CREATE TABLE companies (
    id BIGSERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    company_name_kana TEXT,
    country_region TEXT,
    company_type_note TEXT,
    is_unknown BOOLEAN NOT NULL DEFAULT FALSE,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

### 6.6 material_lots

入手材料やロット情報を管理する。

```sql
CREATE TABLE material_lots (
    id BIGSERIAL PRIMARY KEY,
    material_variant_id BIGINT NOT NULL REFERENCES material_variants(id),
    lot_name TEXT,
    lot_no TEXT,
    supplier_company_id BIGINT REFERENCES companies(id),
    supplier_name_text TEXT,
    manufacturer_company_id BIGINT REFERENCES companies(id),
    manufacturer_name_text TEXT,
    manufacturer_region_hint TEXT,
    manufacturer_confidence TEXT NOT NULL DEFAULT 'unknown',
    purchase_date DATE,
    received_date DATE,
    certificate_document_id BIGINT,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_manufacturer_confidence CHECK (
        manufacturer_confidence IN ('confirmed', 'estimated', 'unknown')
    )
);
```

---

### 6.7 data_sources

試験データ、カタログ値、同定結果などの出典を管理する。

```sql
CREATE TABLE data_sources (
    id BIGSERIAL PRIMARY KEY,
    source_type TEXT NOT NULL,
    source_name TEXT NOT NULL,
    material_lot_id BIGINT REFERENCES material_lots(id),
    testing_company_id BIGINT REFERENCES companies(id),
    tested_by TEXT,
    test_date DATE,
    identification_method TEXT,
    identified_by TEXT,
    identified_at TIMESTAMPTZ,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_source_type CHECK (
        source_type IN (
            'test',
            'catalog',
            'mill_sheet',
            'identification',
            'literature',
            'manual',
            'combined',
            'other'
        )
    )
);
```

---

### 6.8 documents

S3上のファイルを管理する。

```sql
CREATE TABLE documents (
    id BIGSERIAL PRIMARY KEY,
    document_type TEXT NOT NULL,
    document_role TEXT NOT NULL,
    title TEXT,
    original_file_name TEXT NOT NULL,
    s3_bucket TEXT NOT NULL,
    s3_key TEXT NOT NULL,
    s3_version_id TEXT,
    mime_type TEXT,
    file_size BIGINT,
    checksum_sha256 TEXT,
    upload_status TEXT NOT NULL DEFAULT 'pending',
    uploaded_by TEXT,
    uploaded_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_upload_status CHECK (
        upload_status IN ('pending', 'uploaded', 'failed', 'archived')
    )
);
```

---

### 6.9 data_source_documents

出典とファイルを紐づける。

```sql
CREATE TABLE data_source_documents (
    id BIGSERIAL PRIMARY KEY,
    data_source_id BIGINT NOT NULL REFERENCES data_sources(id),
    document_id BIGINT NOT NULL REFERENCES documents(id),
    document_role TEXT NOT NULL,
    note TEXT,
    UNIQUE(data_source_id, document_id)
);
```

---

### 6.10 test_metadata

試験条件メタ情報を管理する。

```sql
CREATE TABLE test_metadata (
    id BIGSERIAL PRIMARY KEY,
    data_source_id BIGINT NOT NULL REFERENCES data_sources(id),
    test_type TEXT,
    test_standard TEXT,
    specimen_direction TEXT,
    strain_rate NUMERIC,
    strain_rate_unit TEXT,
    temperature NUMERIC,
    temperature_unit TEXT,
    humidity NUMERIC,
    specimen_thickness NUMERIC,
    specimen_width NUMERIC,
    specimen_gauge_length NUMERIC,
    dimension_unit TEXT,
    machine_name TEXT,
    extensometer_type TEXT,
    note TEXT
);
```

---

### 6.11 material_base_datasets

MAT024 / MAT125で共通利用する材料データセット。

```sql
CREATE TABLE material_base_datasets (
    id BIGSERIAL PRIMARY KEY,
    material_variant_id BIGINT NOT NULL REFERENCES material_variants(id),
    dataset_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'draft',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by TEXT,
    updated_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    note TEXT,
    CONSTRAINT chk_dataset_status CHECK (
        status IN ('draft', 'active', 'archived')
    )
);
```

---

### 6.12 property_definitions

基本物性値の定義。

```sql
CREATE TABLE property_definitions (
    id BIGSERIAL PRIMARY KEY,
    property_key TEXT NOT NULL UNIQUE,
    lsdyna_field_name TEXT,
    property_label TEXT NOT NULL,
    default_unit TEXT,
    value_type TEXT NOT NULL DEFAULT 'numeric',
    is_required BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INTEGER DEFAULT 0,
    note TEXT
);
```

初期値例：

| property_key | lsdyna_field_name | label | unit |
|---|---|---|---|
| density | RO | 密度 | 任意 |
| young_modulus | E | ヤング率 | MPa |
| poisson_ratio | PR | ポアソン比 | - |
| yield_stress | SIGY | 降伏応力 | MPa |
| tensile_strength | UTS | 引張強度 | MPa |
| tangent_modulus | ETAN | 接線係数 | MPa |
| failure_strain | FAIL | 破断ひずみ | - |

---

### 6.13 base_dataset_properties

共通材料データセットの物性値。

```sql
CREATE TABLE base_dataset_properties (
    id BIGSERIAL PRIMARY KEY,
    base_dataset_id BIGINT NOT NULL REFERENCES material_base_datasets(id),
    property_definition_id BIGINT NOT NULL REFERENCES property_definitions(id),
    value_numeric NUMERIC,
    value_text TEXT,
    unit TEXT,
    data_source_id BIGINT REFERENCES data_sources(id),
    derivation_method TEXT,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(base_dataset_id, property_definition_id)
);
```

---

### 6.14 base_dataset_curves

MAT024用SSカーブなど、DB保存が必要なカーブを管理する。

```sql
CREATE TABLE base_dataset_curves (
    id BIGSERIAL PRIMARY KEY,
    base_dataset_id BIGINT NOT NULL REFERENCES material_base_datasets(id),
    curve_role TEXT NOT NULL,
    curve_name TEXT NOT NULL,
    lcid INTEGER UNIQUE,
    x_label TEXT,
    y_label TEXT,
    x_unit TEXT,
    y_unit TEXT,
    data_source_id BIGINT REFERENCES data_sources(id),
    is_lsdyna_output BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    note TEXT
);
```

`is_lsdyna_output = TRUE` の場合のみLCIDを持たせる。  
MAT125の確認用カーブは保存しないため、このテーブルには登録しない。

---

### 6.15 base_dataset_curve_points

カーブ点列を保存する。

```sql
CREATE TABLE base_dataset_curve_points (
    id BIGSERIAL PRIMARY KEY,
    curve_id BIGINT NOT NULL REFERENCES base_dataset_curves(id) ON DELETE CASCADE,
    point_index INTEGER NOT NULL,
    x_value NUMERIC NOT NULL,
    y_value NUMERIC NOT NULL,
    UNIQUE(curve_id, point_index)
);
```

---

### 6.16 material_model_definitions

LS-DYNA材料モデルの定義。

```sql
CREATE TABLE material_model_definitions (
    id BIGSERIAL PRIMARY KEY,
    mat_no INTEGER NOT NULL UNIQUE,
    model_code INTEGER NOT NULL UNIQUE,
    keyword_name TEXT NOT NULL,
    model_name TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

初期値：

| mat_no | model_code | keyword_name |
|---:|---:|---|
| 24 | 1 | *MAT_024 |
| 125 | 2 | *MAT_125 |

---

### 6.17 material_cards

モデル別材料カード。

```sql
CREATE TABLE material_cards (
    id BIGSERIAL PRIMARY KEY,
    material_variant_id BIGINT NOT NULL REFERENCES material_variants(id),
    base_dataset_id BIGINT NOT NULL REFERENCES material_base_datasets(id),
    material_model_id BIGINT NOT NULL REFERENCES material_model_definitions(id),
    mid INTEGER NOT NULL UNIQUE,
    card_title TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'draft',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by TEXT,
    updated_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    note TEXT,
    CONSTRAINT chk_card_status CHECK (
        status IN ('draft', 'active', 'archived')
    )
);
```

---

### 6.18 material_variant_model_defaults

材料バリアント × 材料モデルごとの標準カード。

```sql
CREATE TABLE material_variant_model_defaults (
    id BIGSERIAL PRIMARY KEY,
    material_variant_id BIGINT NOT NULL REFERENCES material_variants(id),
    material_model_id BIGINT NOT NULL REFERENCES material_model_definitions(id),
    default_card_id BIGINT NOT NULL REFERENCES material_cards(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(material_variant_id, material_model_id)
);
```

---

### 6.19 identification_runs

YUモデルパラメータなどの同定処理を管理する。

```sql
CREATE TABLE identification_runs (
    id BIGSERIAL PRIMARY KEY,
    material_variant_id BIGINT NOT NULL REFERENCES material_variants(id),
    base_dataset_id BIGINT REFERENCES material_base_datasets(id),
    identification_name TEXT NOT NULL,
    model_type TEXT NOT NULL,
    method TEXT,
    objective_function TEXT,
    input_data_source_id BIGINT REFERENCES data_sources(id),
    result_data_source_id BIGINT REFERENCES data_sources(id),
    executed_by TEXT,
    executed_at TIMESTAMPTZ,
    software_name TEXT,
    software_version TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_identification_status CHECK (
        status IN ('draft', 'active', 'archived', 'failed')
    )
);
```

---

### 6.20 yu_parameter_sets

MAT125用YUパラメータセット。

```sql
CREATE TABLE yu_parameter_sets (
    id BIGSERIAL PRIMARY KEY,
    material_card_id BIGINT NOT NULL REFERENCES material_cards(id),
    base_dataset_id BIGINT NOT NULL REFERENCES material_base_datasets(id),
    identification_run_id BIGINT REFERENCES identification_runs(id),
    set_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'draft',
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_yu_set_status CHECK (
        status IN ('draft', 'active', 'archived')
    )
);
```

---

### 6.21 yu_parameter_definitions

YUモデルパラメータ定義。

```sql
CREATE TABLE yu_parameter_definitions (
    id BIGSERIAL PRIMARY KEY,
    parameter_key TEXT NOT NULL UNIQUE,
    lsdyna_field_name TEXT,
    label TEXT NOT NULL,
    default_unit TEXT,
    value_type TEXT NOT NULL DEFAULT 'numeric',
    is_required BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order INTEGER DEFAULT 0,
    note TEXT
);
```

初期値は、社内のMAT125テンプレート・使用LS-DYNAバージョンに合わせて定義する。

---

### 6.22 yu_parameters

YUモデルパラメータ値。

```sql
CREATE TABLE yu_parameters (
    id BIGSERIAL PRIMARY KEY,
    yu_parameter_set_id BIGINT NOT NULL REFERENCES yu_parameter_sets(id),
    yu_parameter_definition_id BIGINT NOT NULL REFERENCES yu_parameter_definitions(id),
    value_numeric NUMERIC,
    value_text TEXT,
    unit TEXT,
    data_source_id BIGINT REFERENCES data_sources(id),
    derivation_method TEXT,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(yu_parameter_set_id, yu_parameter_definition_id)
);
```

---

### 6.23 lsdyna_id_counters

LS-DYNA ID採番カウンター。

```sql
CREATE TABLE lsdyna_id_counters (
    id BIGSERIAL PRIMARY KEY,
    category_code INTEGER NOT NULL,
    model_code INTEGER NOT NULL,
    type_code INTEGER NOT NULL,
    next_seq INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(category_code, model_code, type_code)
);
```

---

### 6.24 lsdyna_id_allocations

採番履歴。

```sql
CREATE TABLE lsdyna_id_allocations (
    id BIGSERIAL PRIMARY KEY,
    lsdyna_id INTEGER NOT NULL UNIQUE,
    category_code INTEGER NOT NULL,
    model_code INTEGER NOT NULL,
    type_code INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    id_kind TEXT NOT NULL,
    assigned_table TEXT,
    assigned_record_id BIGINT,
    status TEXT NOT NULL DEFAULT 'active',
    allocated_by TEXT,
    allocated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    note TEXT,
    CONSTRAINT chk_lsdyna_id_status CHECK (
        status IN ('active', 'archived', 'retired')
    )
);
```

---

## 7. LS-DYNA ID採番設計

### 7.1 IDフォーマット

```text
8桁ID = CC M T NNNN
```

| 要素 | 桁数 | 内容 |
|---|---:|---|
| CC | 2 | 材料カテゴリコード |
| M | 1 | 材料モデルコード |
| T | 1 | ID種別コード |
| NNNN | 4 | 連番 |

### 7.2 採番式

```text
lsdyna_id = category_code * 1,000,000
          + model_code * 100,000
          + type_code * 10,000
          + seq
```

例：

```text
category_code = 11
model_code = 1
type_code = 1
seq = 1

ID = 11*1,000,000 + 1*100,000 + 1*10,000 + 1
   = 11110001
```

### 7.3 採番トランザクション

採番時は `lsdyna_id_counters` を行ロックする。

```sql
SELECT *
FROM lsdyna_id_counters
WHERE category_code = :category_code
  AND model_code = :model_code
  AND type_code = :type_code
FOR UPDATE;
```

その後、`next_seq` を使用し、`lsdyna_id_allocations` に履歴を登録してから `next_seq` をインクリメントする。

---

## 8. S3設計

### 8.1 バケット

環境ごとにバケットを分ける。

```text
material-db-dev
material-db-prod
```

### 8.2 S3キー設計

S3キーはIDベースとする。

```text
{env}/material_variants/variant_id={variant_id}/data_sources/source_id={source_id}/documents/document_id={document_id}/{document_role}/{file_name}
```

例：

```text
prod/material_variants/variant_id=000123/data_sources/source_id=000456/documents/document_id=000789/raw/tensile_raw.csv
```

### 8.3 document_role

| role | 用途 |
|---|---|
| raw | 生データ |
| normalized | 整形済みデータ |
| report | 試験レポート |
| catalog | カタログ |
| mill_sheet | ミルシート |
| identification_input | 同定入力 |
| identification_output | 同定出力 |
| identification_report | 同定レポート |
| graph | グラフ |
| other | その他 |

### 8.4 アップロードフロー

```mermaid
sequenceDiagram
    participant Admin as 管理者
    participant UI as NiceGUI管理画面
    participant API as FastAPI
    participant DB as PostgreSQL
    participant S3 as S3

    Admin->>UI: ファイル選択
    UI->>API: POST /documents/init-upload
    API->>DB: documents作成 status=pending
    API->>S3: presigned URL発行
    API-->>UI: document_id, upload_url
    UI->>S3: ファイルアップロード
    UI->>API: POST /documents/{id}/complete-upload
    API->>DB: status=uploaded, checksum等保存
```

### 8.5 差し替え方針

ファイル差し替えでは既存オブジェクトを上書きしない。  
新しい `document_id` を発行し、旧documentは `archived` または `is_active=false` とする。

---

## 9. API設計

### 9.1 材料カテゴリ

```http
GET /material-categories
POST /material-categories
PUT /material-categories/{category_id}
```

### 9.2 材料

```http
GET /materials
GET /materials/{material_id}
POST /materials
PUT /materials/{material_id}
```

### 9.3 材料バリアント

```http
GET /materials/{material_id}/variants
GET /material-variants/{variant_id}
POST /material-variants
PUT /material-variants/{variant_id}
GET /material-variants/{variant_id}/default-card
GET /material-variants/{variant_id}/models
GET /material-variants/{variant_id}/models/{model_id}/default-card
```

### 9.4 出典・ドキュメント

```http
POST /data-sources
GET /data-sources/{source_id}
PUT /data-sources/{source_id}

POST /documents/init-upload
POST /documents/{document_id}/complete-upload
GET /documents/{document_id}/download-url
DELETE /documents/{document_id}
```

### 9.5 材料カード

```http
POST /material-cards
GET /material-cards/{card_id}
PUT /material-cards/{card_id}
GET /material-cards/{card_id}/keyword-data
GET /material-cards/{card_id}/preview-curves
```

### 9.6 ID採番

```http
POST /lsdyna-ids/allocate
GET /lsdyna-ids/allocations
```

---

## 10. 主要APIレスポンス例

### 10.1 デフォルトカード取得

```http
GET /material-variants/123/default-card
```

```json
{
  "variant_id": 123,
  "display_name": "C5210-H",
  "default_card": {
    "card_id": 2,
    "model": "MAT125",
    "mat_no": 125,
    "mid": 11210001,
    "base_dataset_id": 1
  }
}
```

### 10.2 MAT024 keyword-data

```json
{
  "card_id": 1,
  "model": "MAT024",
  "mid": 11110001,
  "base_properties": {
    "RO": {
      "value": 8.8,
      "unit": "g/cm3",
      "source": "yyy社カタログ値"
    },
    "E": {
      "value": 110000,
      "unit": "MPa",
      "source": "xxx社引張試験"
    },
    "PR": {
      "value": 0.33,
      "unit": "-",
      "source": "yyy社カタログ値"
    },
    "SIGY": {
      "value": 420,
      "unit": "MPa",
      "source": "xxx社引張試験"
    }
  },
  "curves": [
    {
      "role": "ss_curve",
      "lcid": 11120001,
      "x_label": "plastic_strain",
      "y_label": "true_stress"
    }
  ]
}
```

### 10.3 MAT125 keyword-data

```json
{
  "card_id": 2,
  "model": "MAT125",
  "mid": 11210001,
  "base_properties": {
    "RO": {
      "value": 8.8,
      "unit": "g/cm3",
      "source": "yyy社カタログ値"
    },
    "E": {
      "value": 110000,
      "unit": "MPa",
      "source": "xxx社引張試験"
    },
    "PR": {
      "value": 0.33,
      "unit": "-",
      "source": "yyy社カタログ値"
    },
    "SIGY": {
      "value": 420,
      "unit": "MPa",
      "source": "xxx社引張試験"
    }
  },
  "yu_parameters": {
    "B": {
      "value": 448.9,
      "unit": "MPa",
      "source": "YU同定結果 v1"
    },
    "C": {
      "value": 342.2,
      "unit": "MPa",
      "source": "YU同定結果 v1"
    }
  }
}
```

### 10.4 MAT125 preview-curves

```http
GET /material-cards/2/preview-curves
```

```json
{
  "card_id": 2,
  "model": "MAT125",
  "generator": {
    "name": "yu_preview_curve_generator",
    "version": "1.0.0"
  },
  "curves": [
    {
      "role": "preview_tension",
      "x_label": "plastic_strain",
      "y_label": "true_stress",
      "points": [
        [0.0, 420.0],
        [0.001, 435.0],
        [0.002, 448.0]
      ]
    },
    {
      "role": "preview_compression",
      "x_label": "plastic_strain",
      "y_label": "true_stress",
      "points": [
        [0.0, 420.0],
        [0.001, 430.0],
        [0.002, 441.0]
      ]
    }
  ]
}
```

---

## 11. MAT125確認用カーブ生成設計

### 11.1 方針

MAT125の確認用・可視化用カーブはDBに保存しない。  
DBに保存されたYUモデルパラメータをもとにAPI側で都度生成する。

```mermaid
flowchart LR
    DB[(PostgreSQL<br>YU Parameters)] --> API[FastAPI<br>Curve Generator]
    API --> UI[NiceGUI<br>Graph Display]
```

### 11.2 保存するもの

- YUモデルパラメータ
- 同定方法
- 同定者
- 同定日時
- 同定に使った試験データ
- 同定レポート
- generatorバージョン

### 11.3 保存しないもの

- 確認用引張カーブ点列
- 確認用圧縮カーブ点列
- LS-DYNAに出力しない可視化用LCID

---

## 12. 管理画面設計

NiceGUI管理画面は以下のメニュー構成とする。

```text
材料管理
├─ 材料カテゴリ
├─ 材料
├─ 材料バリアント
├─ 形状
├─ ロット・仕入先・メーカー

出典管理
├─ 試験データ
├─ カタログ値
├─ ミルシート
├─ 同定レポート
├─ 添付ファイル

共通材料データ
├─ 基本物性値
├─ MAT024用SSカーブ

材料カード
├─ MAT024
├─ MAT125
├─ 標準カード設定

ID管理
├─ MID / LCID採番履歴

参照
├─ 材料詳細
├─ keyword preview
├─ MAT125確認用カーブ
```

---

## 13. 解析条件設定アプリ連携設計

### 13.1 材料選択フロー

```mermaid
sequenceDiagram
    participant UI as 解析条件設定アプリ
    participant API as 材料DB API
    participant DB as PostgreSQL

    UI->>API: GET /material-categories
    API->>DB: カテゴリ取得
    API-->>UI: カテゴリ一覧

    UI->>API: GET /materials?category_id=...
    API-->>UI: 材料一覧

    UI->>API: GET /materials/{id}/variants
    API-->>UI: バリアント一覧

    UI->>API: GET /material-variants/{variant_id}/default-card
    API-->>UI: 標準カード

    UI->>API: GET /material-cards/{card_id}/keyword-data
    API-->>UI: 解析用材料データ
```

### 13.2 解析条件側に保存する値

解析条件設定アプリ側では以下を保存する。

```text
material_variant_id
material_card_id
material_model_id
mid
lcid
selected_at
```

MAT125のようにLCIDが不要な場合は `lcid = NULL` とする。

---

## 14. 論理削除・履歴管理

### 14.1 論理削除

材料カード、材料バリアント、ファイルは原則物理削除しない。

```text
is_active = false
status = archived
```

を使用する。

### 14.2 ファイル履歴

ファイル差し替えは上書きではなく、新規documentとして登録する。

```text
旧document: status = archived
新document: status = uploaded
```

### 14.3 ID再利用禁止

以下は再利用しない。

- category_code
- MID
- LCID
- document_id
- material_card_id

---

## 15. インデックス設計

主な検索用インデックス。

```sql
CREATE INDEX idx_materials_category_id ON materials(category_id);
CREATE INDEX idx_material_variants_material_id ON material_variants(material_id);
CREATE INDEX idx_material_cards_variant_id ON material_cards(material_variant_id);
CREATE INDEX idx_material_cards_model_id ON material_cards(material_model_id);
CREATE INDEX idx_base_dataset_properties_dataset_id ON base_dataset_properties(base_dataset_id);
CREATE INDEX idx_base_dataset_curves_dataset_id ON base_dataset_curves(base_dataset_id);
CREATE INDEX idx_data_sources_type ON data_sources(source_type);
CREATE INDEX idx_documents_status ON documents(upload_status);
CREATE INDEX idx_documents_active ON documents(is_active);
CREATE INDEX idx_lsdyna_allocations_id ON lsdyna_id_allocations(lsdyna_id);
```

必要に応じて、材料名・表示名には全文検索またはtrigram検索を追加する。

---

## 16. セキュリティ設計

### 16.1 API

- Cognito JWT検証
- CORSは社内ドメインに限定
- admin権限が必要なAPIを明確化
- 入力値バリデーション
- SQLインジェクション対策としてORM・パラメータバインドを使用

### 16.2 S3

- バケットは非公開
- アプリのECSタスクロールのみS3操作可能
- ユーザーにはpresigned URLを発行
- URL有効期限は短く設定
- S3 Versioning有効化推奨
- SSE-S3またはSSE-KMSで暗号化

---

## 17. 運用設計

### 17.1 バックアップ

- RDS自動バックアップ
- 重要タイミングでのスナップショット
- S3 Versioning
- S3 Lifecycle設定は慎重に適用

### 17.2 ログ

CloudWatch Logsに以下を出力する。

- APIアクセスログ
- エラーログ
- ファイルアップロードログ
- ID採番ログ
- 権限エラー
- keyword-data取得ログ

### 17.3 監査

必要に応じて監査ログテーブルを追加する。

```sql
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    actor TEXT,
    action TEXT NOT NULL,
    target_table TEXT,
    target_id BIGINT,
    before_json JSONB,
    after_json JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

## 18. 実装順序

### Phase 1：基盤

1. PostgreSQLスキーマ作成
2. FastAPIプロジェクト作成
3. Cognito JWT検証
4. admin / viewer権限制御
5. ECS Fargateデプロイ基盤整備

### Phase 2：材料マスタ

1. material_categories
2. materials
3. material_forms
4. material_variants
5. companies
6. material_lots

### Phase 3：出典・ファイル

1. data_sources
2. documents
3. S3アップロード
4. presigned URL
5. data_source_documents
6. test_metadata

### Phase 4：共通材料データ

1. material_base_datasets
2. property_definitions
3. base_dataset_properties
4. base_dataset_curves
5. base_dataset_curve_points

### Phase 5：LS-DYNAカード

1. material_model_definitions
2. material_cards
3. lsdyna_id_counters
4. lsdyna_id_allocations
5. MAT024 keyword-data API
6. MAT125 keyword-data API

### Phase 6：MAT125 / YUモデル

1. identification_runs
2. yu_parameter_definitions
3. yu_parameter_sets
4. yu_parameters
5. preview-curves API

### Phase 7：解析条件設定アプリ連携

1. デフォルトカード取得API
2. keyword-data取得API
3. 解析条件設定アプリ側UI接続
4. material_card_id保存

---

## 19. ディレクトリ構成案

### 19.1 FastAPI

```text
material_db_api/
├─ app/
│  ├─ main.py
│  ├─ core/
│  │  ├─ config.py
│  │  ├─ auth.py
│  │  └─ permissions.py
│  ├─ db/
│  │  ├─ session.py
│  │  └─ models/
│  ├─ schemas/
│  ├─ routers/
│  │  ├─ materials.py
│  │  ├─ variants.py
│  │  ├─ data_sources.py
│  │  ├─ documents.py
│  │  ├─ material_cards.py
│  │  └─ lsdyna_ids.py
│  ├─ services/
│  │  ├─ id_allocator.py
│  │  ├─ s3_service.py
│  │  ├─ keyword_exporter.py
│  │  └─ yu_curve_generator.py
│  └─ tests/
├─ alembic/
├─ Dockerfile
└─ pyproject.toml
```

### 19.2 NiceGUI管理画面

```text
material_db_admin/
├─ app/
│  ├─ main.py
│  ├─ pages/
│  │  ├─ categories.py
│  │  ├─ materials.py
│  │  ├─ variants.py
│  │  ├─ sources.py
│  │  ├─ cards.py
│  │  └─ ids.py
│  ├─ components/
│  └─ api_client.py
├─ Dockerfile
└─ pyproject.toml
```

---

## 20. 今後の詳細化ポイント

- MAT125 / YUモデルの正式パラメータ定義
- preview curve生成式
- 単位系の標準化
- LS-DYNA keyword出力フォーマット
- CSVインポート仕様
- データ承認フローの有無
- audit_logsの必須化有無
- バックアップ保持期間
- S3 Lifecycle Policy
- 開発・検証・本番環境の分離方針
