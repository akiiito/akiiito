'use strict';
/**
 * 保存先の切り替え
 * - DATABASE_URL があれば PostgreSQL（Render の無料DBなど。サーバーが停止・再起動しても消えない）
 * - なければ DATA_DIR 配下のファイル（ローカル開発・永続ディスクがある環境向け）
 */
const fs = require('fs');
const path = require('path');

function fileStore(dataDir) {
  const EVENTS = path.join(dataDir, 'events');
  const UPLOADS = path.join(dataDir, 'uploads');
  const evPath = (id) => path.join(EVENTS, `${id}.json`);
  return {
    kind: 'file',
    async init() {
      await fs.promises.mkdir(EVENTS, { recursive: true });
      await fs.promises.mkdir(UPLOADS, { recursive: true });
    },
    async getEvent(id) {
      try {
        return JSON.parse(await fs.promises.readFile(evPath(id), 'utf8'));
      } catch {
        return null;
      }
    },
    async exists(id) {
      return fs.existsSync(evPath(id));
    },
    async saveEvent(ev) {
      const tmp = evPath(ev.id) + '.tmp';
      await fs.promises.writeFile(tmp, JSON.stringify(ev));
      await fs.promises.rename(tmp, evPath(ev.id));
    },
    async putImage(name, mime, buf) {
      await fs.promises.writeFile(path.join(UPLOADS, name), buf);
    },
    async getImage(name) {
      try {
        return { buf: await fs.promises.readFile(path.join(UPLOADS, name)) };
      } catch {
        return null;
      }
    },
  };
}

function pgStore(url) {
  const { Pool } = require('pg');
  // Render の内部URL（dpg-xxx-a）はSSL不要、外部URLはSSL必須
  const needSsl = /render\.com|sslmode=require/.test(url) || process.env.PGSSL === '1';
  const pool = new Pool({ connectionString: url, max: 5, ssl: needSsl ? { rejectUnauthorized: false } : undefined });
  return {
    kind: 'postgres',
    async init() {
      await pool.query(`
        CREATE TABLE IF NOT EXISTS pq_events (id TEXT PRIMARY KEY, data JSONB NOT NULL, updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
        CREATE TABLE IF NOT EXISTS pq_images (name TEXT PRIMARY KEY, event_id TEXT, mime TEXT NOT NULL, data BYTEA NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
      `);
    },
    async getEvent(id) {
      const r = await pool.query('SELECT data FROM pq_events WHERE id = $1', [id]);
      return r.rows[0] ? r.rows[0].data : null;
    },
    async exists(id) {
      const r = await pool.query('SELECT 1 FROM pq_events WHERE id = $1', [id]);
      return r.rowCount > 0;
    },
    async saveEvent(ev) {
      await pool.query(
        `INSERT INTO pq_events (id, data, updated_at) VALUES ($1, $2, now())
         ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data, updated_at = now()`,
        [ev.id, JSON.stringify(ev)]
      );
    },
    async putImage(name, mime, buf, eventId) {
      await pool.query('INSERT INTO pq_images (name, event_id, mime, data) VALUES ($1, $2, $3, $4)', [name, eventId, mime, buf]);
    },
    async getImage(name) {
      const r = await pool.query('SELECT mime, data FROM pq_images WHERE name = $1', [name]);
      return r.rows[0] ? { mime: r.rows[0].mime, buf: r.rows[0].data } : null;
    },
  };
}

module.exports = function createStore() {
  return process.env.DATABASE_URL
    ? pgStore(process.env.DATABASE_URL)
    : fileStore(process.env.DATA_DIR || path.join(__dirname, 'data'));
};
