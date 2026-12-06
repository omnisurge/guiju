-- 规矩 guiju · schema v2（2026-10-30 重建）
--
-- 建模要点：公告（现实存在物）与版本号（引用主体）分层，二者是 M:N + 角色。
-- 旧模型以公告为主、编号为附属索引，导致 39% 无编号公告无法寻址、同号多版本无法表达。

CREATE TABLE IF NOT EXISTS announcement (
    id            INTEGER PRIMARY KEY,
    url           TEXT NOT NULL UNIQUE,
    legacy_url    TEXT,
    published_on  TEXT,
    title         TEXT NOT NULL,
    doc_name      TEXT,
    category      TEXT NOT NULL DEFAULT 'other',
    body_sha256   TEXT,
    fetched_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_ann_date ON announcement(published_on);
CREATE INDEX IF NOT EXISTS idx_ann_name ON announcement(doc_name);

-- 同一公告下的可下载文档（上海地标的上下册/附录/分册/局部修订）。
-- announcement 仍是编号级身份；document 只承载正文文件，不改变 which/cite 的编号语义。
CREATE TABLE IF NOT EXISTS document (
    id            INTEGER PRIMARY KEY,
    ann_id        INTEGER NOT NULL REFERENCES announcement(id) ON DELETE CASCADE,
    source        TEXT NOT NULL DEFAULT '',
    doc_key       TEXT NOT NULL,
    file_id       TEXT,
    title         TEXT NOT NULL,
    part          TEXT NOT NULL DEFAULT '',
    role          TEXT NOT NULL DEFAULT 'main',
    download_url  TEXT,
    published_on  TEXT NOT NULL DEFAULT '',
    implement_on  TEXT NOT NULL DEFAULT '',
    status        TEXT NOT NULL DEFAULT 'current',
    fetched_at    TEXT NOT NULL DEFAULT '',
    UNIQUE(ann_id, doc_key)
);
CREATE INDEX IF NOT EXISTS idx_document_ann ON document(ann_id);

CREATE TABLE IF NOT EXISTS edition (
    code_key      TEXT PRIMARY KEY,
    code_display  TEXT NOT NULL,
    title         TEXT,
    mandatory     INTEGER NOT NULL DEFAULT 0,
    status        TEXT NOT NULL DEFAULT 'unknown',
    replaces      TEXT,
    replaced_by   TEXT,
    confidence    TEXT NOT NULL DEFAULT 'parsed'
);

CREATE TABLE IF NOT EXISTS mention (
    ann_id        INTEGER NOT NULL REFERENCES announcement(id) ON DELETE CASCADE,
    code_key      TEXT NOT NULL REFERENCES edition(code_key),
    role          TEXT NOT NULL,
    evidence      TEXT,
    -- 按公告的置信度（v1.2.0a4 增列）：edition.confidence 是跨公告的全局值，
    -- 不能代表某条公告自己的解析结果。NULL = 老数据，读路径回退 edition.confidence。
    confidence    TEXT,
    PRIMARY KEY (ann_id, code_key)
);
CREATE INDEX IF NOT EXISTS idx_mention_code ON mention(code_key);

-- 已扫过详情页的公告（正文无编号时也要留痕，避免反复重抓）
CREATE TABLE IF NOT EXISTS scan (
    ann_id        INTEGER PRIMARY KEY REFERENCES announcement(id) ON DELETE CASCADE,
    scanned_at    TEXT NOT NULL,
    codes_found   INTEGER NOT NULL DEFAULT 0
);

-- 每次出站请求的韧性台账（M4 观测的数据源）
CREATE TABLE IF NOT EXISTS probe (
    id            INTEGER PRIMARY KEY,
    source        TEXT,
    url           TEXT,
    status        INTEGER,
    bytes         INTEGER,
    outcome       TEXT,
    note          TEXT,
    at            TEXT
);

CREATE TABLE IF NOT EXISTS corpus_meta (k TEXT PRIMARY KEY, v TEXT);

-- 注：原 currency_cache 表已于 v1.3.0 退役（时效缓存统一由 DiskCurrencyCache 承担）；
-- 存量库中遗留的旧表保留为无害孤儿表，不降/升 schema 版本。
