# internal-faq-rag

社内FAQを対象とした、Retrieval-Augmented Generation（RAG）の学習用プロジェクト。質問に対して関連ドキュメントを検索し、LLMが回答する仕組みを、検索・生成・評価まで一通り作って理解することが目的。

## 位置づけと注意

- プライベートの勉強用プロジェクト。実務のデータは使っておらず、実際のユーザもいない。
- 評価対象のコーパスは架空の経費精算マニュアルで、正答もその文書から作っている。データが架空でも、検索と生成の仕組みの評価は本番と同じ形で測れる、という進め方。
- ポートフォリオの位置づけは「基幹×AIの導入アーキテクト」を目指す実践の第2弾。第1弾はTurbofan異常検知のMLOps構成。
- 進捗（2026-12-10時点）：Day80まで完了。Day81（PostgreSQL＋pgvector導入）は着手段階で、コードは未push。RetrieverとLLMをつなぐRAGパイプライン統合はDay83以降の予定で未完了。検索側の評価は評価セット60問（原文30問＋言い換え30問）まで実走済みで、Chunkingの採用方式は決定済み（実装は今後）。結果は後述。

## 目標アーキテクチャ

```text
社内ドキュメント（PDF / Word / Excel）
→ Document Loader → Text Extraction → Chunker
→ Embedding → PostgreSQL + pgvector
→ Retriever → Retrieved Context → Prompt Template
→ Claude API → Structured Answer
```

※ 目標構成。現在の完成済み構成ではない。

## 技術スタック

| 分類 | 技術 | 状況 |
|---|---|---|
| 言語 | Python | メイン開発言語 |
| LLM | Anthropic Claude API | 実装済み |
| Embedding | Sentence Transformers（paraphrase-multilingual-MiniLM-L12-v2、384次元、多言語） | 実装済み |
| 類似度 | Cosine Similarity | 実装済み |
| Chunking | 見出し付与＋箇条書き分割（採用方式）／Paragraphは比較対象 | 採用決定・実装はPC枠 |
| VectorDB | PostgreSQL 16 + pgvector | Day81で着手 |
| DB Driver | psycopg | Day81で設計 |
| 評価 | Recall@1 / Recall@3 / Recall@5 | 実装済み |
| 開発環境 | Windows / Python / VSCode・Cursor、仮想環境は `.venv` | — |

## 進捗

| 期間 | 内容 | 状況 |
|---|---|---|
| Day71〜75 | Claude APIクライアント、Prompt Template、Structured Output、Function Calling | 完了 |
| Day76〜80 | Embedding、Cosine Similarity、Chunking評価 | 完了 |
| Day81 | PostgreSQL＋pgvector導入、VectorRepository設計 | 着手（未完了） |
| Day82（予定） | Vector Similarity Search、Retrieverへの接続準備 | 未着手 |
| Day83以降（予定） | Retriever＋Claude APIのRAG統合、根拠表示、回答品質評価 | 未着手 |

## Chunking評価の結果（Day80）

評価用の質問4問、文書4件での比較。サンプルが小さいため、方式の優劣は確定していない。

| Chunking方式 | Chunk数 | Recall@1 | Recall@3 |
|---|---|---|---|
| fixed_100 | 4 | 1.00 | 1.00 |
| fixed_50 | 8 | 1.00 | 1.00 |
| paragraph | 12 | 1.00 | 1.00 |

- 4問では3方式とも差が出ず、最適方式の確定には至っていない。暫定の第一候補はParagraph方式（段落という意味の単位を保てるため）だが、根拠はまだ弱い。
- このため評価データを増やして再評価した（質問数30問への拡張は下記の評価セットの節。Recall@5は言い換え測定で算出済み）。
- その後の30問・言い換え測定を受け、採用方式を確定した（下記）。

## 評価セット（ゴールデンセット）

- 検索が正しい章を取れているかを測るための、正答付きの評価セット。コーパスは架空の経費精算マニュアル（全10章）。当初の5問（正答は2026-11-24に確定）から、全10章をカバーする30問に拡張した。新規24問の正答はマニュアル本文からの転記で、本文と照合済み。
- 言い換え版30問は2026-12-10に正式追加（合計60問）。言い換えは1問1通りの叩き台である留保は維持する。Chunking変更の判定は60問で行う。
- 混同しやすい対を意図的に含めている（起票期限の翌月1営業日／出張申請の3営業日前／仮払申請の5営業日前、承認者の課長／部長／所属長、問い合わせ先の経理部／情報システム部など）。
- 30問での検索側の結果（2026-12-07実走）：

| Chunking方式 | チャンク数 | Recall@1 | Recall@3 |
|---|---|---|---|
| Paragraph（比較対象） | 22 | 0.900 | 1.000 |
| 箇条書き分割のみ | 41 | 0.867 | 1.000 |
| 見出し付与＋箇条書き分割（採用方式） | 31 | 1.000 | 1.000 |

- Paragraphで1位を外した3問は、箇条書きを束ねた長い章チャンクが、短く焦点の合った別章のチャンクに負けたケースだった。分割だけではParagraphよりわずかに悪くなり、効いているのは見出し付与のほうだと分かった。
- ただし上の質問文はマニュアルの言い回しに寄せている。30問すべてを口語・同義語寄りに言い換えて再測定した結果（2026-12-08）が、実際の問い合わせに近い数値になる：

| Chunking方式 | 言い換え Recall@1 | 言い換え Recall@3 | 言い換え Recall@5 |
|---|---|---|---|
| Paragraph（比較対象） | 0.733 | 0.933 | 0.967 |
| 箇条書き分割のみ | 0.800 | 1.000 | 1.000 |
| 見出し付与＋箇条書き分割（採用方式） | 0.867 | 0.967 | 1.000 |

- 言い換えでも採用方式がRecall@1で最良（0.867）。30問中2問分の差で断定はできないが、原文・言い換えとも同じ向きのため採用を決めた。R@3の差1問はk=5で解消する（言い換えR@5=1.000）。採用方式で1位を外した4問のうち3問は上位3件内に入り、残る1問（短い質問で正解チャンクも短いケース）も5位のため、上位5件をLLMへ渡す形なら全問が候補に入る。
- 生成側の評価（AIの回答と正答の差異、検索／生成の切り分け）は、RAG統合が済んでから回す二段構え。検索側のRecall@1だけで最終精度は語らない。

## 使い方

### 前提

- Python 3.11 以上（`pyproject.toml` の `requires-python = ">=3.11"` による）。
- Windows ローカル環境を想定。仮想環境名は `.venv` に統一する。

### セットアップ

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install anthropic pydantic-settings sentence-transformers
```

※ 依存関係は `pyproject.toml` に記載の3件（バージョン指定なし）。`[project]` テーブルはあるが `[build-system]` の宣言がないため、`pip install -e .` が確実に通るかは未確認。確実な手順として上記の直接インストールを書く。

### APIキーの設定

```powershell
copy .env.example .env
```

`.env` に以下を設定する（値は各自のものを使う）。

- `ANTHROPIC_API_KEY`：Claude API のキー
- `ANTHROPIC_MODEL`：使用するモデル名

### 実行スクリプト（`scripts/`）

いずれもコマンドライン引数はなし。`faq_rag` を `src` から import するため、リポジトリ直下では `PYTHONPATH=src` を付けるか、`pip install -e .` でパッケージを入れてから実行する（`pyproject.toml` の pytest 設定 `pythonpath = ["src"]` と import 文からの推論）。

| スクリプト | 用途 | 実行方法 |
|---|---|---|
| `ask_llm.py` | Prompt を切り替えて Claude API に質問する（対話式。Prompt の番号を選んでから質問を入力） | `python scripts/ask_llm.py` |
| `ask_structured.py` | 構造化出力で Claude API に質問する（対話式。質問を入力） | `python scripts/ask_structured.py` |
| `evaluate_chunking.py` | Chunking 方式の評価（Recall@1 / Recall@3）を実行する（実行するとすぐ評価が走る。評価ケース4件と3方式をハードコード） | `python scripts/evaluate_chunking.py` |

### テスト

`pyproject.toml` には pytest の設定（`pythonpath = ["src"]`、`testpaths = ["tests"]`）があるが、`tests/` ディレクトリはリポジトリに存在しないため、現状 `pytest` を実行してもテストは収集できない。`scripts/` 配下の `test_chunking.py` / `test_embedding.py` / `test_similarity.py` / `test_similarity2.py` は各機能の動作確認用スクリプトだが、pytest の設定対象外であり、内容と実行方法は未確認。

## 今後の予定

1. 採用方式（見出し付与＋箇条書き分割）の実装。Day81より先に固め、k=5を基準にする。60問で再測定し、言い換えR@1≧0.867・R@5=1.000維持を合格条件とする
2. Day81の完了確認（PostgreSQL起動、pgvector拡張、384次元Embeddingの保存・読み戻し、重複登録の制御、最低限の自動テスト）
3. Day82：Vector Similarity SearchとRetrieverの実装
4. Day83以降：RAG統合、回答への根拠付与、検索精度・回答品質の評価（既知の弱点4問を生成側でも再確認する）
5. 評価セットは60問体制（言い換え版30問を2026-12-10に正式追加）。Chunking変更の判定は60問で行う

## 既知の課題

- 評価セットは60問（30問＋言い換え30問）まで増えたが、言い換えは1問1通りの叩き台で、実際の問い合わせ文の分布ではない。方式間の差（30問中2問分）は、この規模では確定できない。
- Paragraph方式では、箇条書きを束ねた長い章チャンクが検索で薄まり、短い別章のチャンクに負けるケースがある。採用方式は見出し付与＋箇条書き分割で、言い換えでも最良だったが、短い質問と短い正解チャンクの組み合わせ（紙の用紙の問）など既知の弱点が4問残る。
- LLMの `confidence` は生成された値であり、実測の正答確率ではない。信頼度として使うには別途キャリブレーションが必要。
- Document Loader（PDF / Word / Excel別）の完成状況は未確認。API化・運用監視（FastAPI、認証、CI/CD、LLMOps）は将来の拡張候補。

## Day81 — PostgreSQL 16 + pgvector 永続化（実DB検証待ち）

上部の進捗は2026年12月時点の記録。現在は既存の compose.yaml と
`faq_rag.vector_repository` を使用する。Windows PowerShell でリポジトリ直下から実行する。
Docker Desktop と Python 3.11 以上が必要。接続先は開発専用DBを使用する。

```powershell
docker compose up -d --wait db
docker compose exec db pg_isready -U faq_user -d faq_rag
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e . pytest ruff
$env:DATABASE_URL = 'postgresql://faq_user@127.0.0.1:5433/faq_rag'
$env:PGPASSWORD = [Net.NetworkCredential]::new('', (Read-Host 'Compose DB password' -AsSecureString)).Password
@'
from faq_rag.vector_repository import VectorRecord, VectorRepository
repo = VectorRepository()
repo.initialize()
record = VectorRecord("demo", "001", "FAQ", [1.0] + [0.0] * 383)
repo.save(record)
assert repo.get("demo", "001") == record
print("OK")
'@ | python -
docker compose exec db psql -U faq_user -d faq_rag -c "SELECT version(), extversion FROM pg_extension WHERE extname='vector';"
python -m pytest -q tests --ignore-glob='*integration*'
python -m pytest -q tests -k integration
Remove-Item Env:PGPASSWORD
docker compose down
```

Ubuntu CI では既存の PostgreSQL 16 + pgvector サービスの起動を待ち、
接続先を DATABASE_URL に設定して上記の pytest 2 コマンドを .venv で実行する。
Compose を使う場合は同じ起動コマンドとホスト側ポート 5433 を使う。
統合テストは自動で initialize() を実行し、UUID ごとのテスト行を削除する。
DB 未設定・接続失敗時もスキップしない。固定ベクトルのためモデル取得や Claude API は不要。

- initialize() は vector 拡張と faq_chunks を未作成の場合に作成する。作成権限が必要。既存スキーマの移行は行わない。
- 文書IDとチャンクIDの組を呼び出し側で固定する。同じ組の再登録は本文とベクトルを一括更新する。get() は該当なしなら None を返す。
- save() は空白のみのID・本文、384次元以外（空を含む）、非有限値を ValueError とする。EmbeddingClient.embed() の戻り値をそのまま渡せる。保存精度は単精度。
- 操作ごとに接続し、DB エラー時はトランザクションをロールバックして psycopg の例外を呼び出し元に返す。自動再試行、類似度検索、RAG 連携は対象外。Compose の名前付きボリュームには停止後もデータが残る。
