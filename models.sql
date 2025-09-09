-- Пользователи и роли
CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY,
  username TEXT,
  role TEXT DEFAULT 'USER', -- USER | SUPPORT | ADMIN
  faculty TEXT,             -- факультет (опционально)
  is_banned INTEGER DEFAULT 0,
  ban_until INTEGER,        -- unix time до какого момента бан
  warns INTEGER DEFAULT 0,
  mute_until INTEGER        -- unix time мут
);

-- Лимиты отправки (1 обращение/час)
CREATE TABLE IF NOT EXISTS rate_limits (
  user_id INTEGER PRIMARY KEY,
  last_submit_ts INTEGER
);

-- Обращения
CREATE TABLE IF NOT EXISTS tickets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  username TEXT,
  category TEXT,      -- 'complaint' | 'suggestion'
  target TEXT,        -- 'student' | 'teacher'
  faculty TEXT,
  message TEXT,       -- текст обращения
  has_media INTEGER DEFAULT 0,
  created_ts INTEGER,
  status TEXT DEFAULT 'open' -- open|answered|closed
);

-- Онлайновые сессии чата (техподдержка)
CREATE TABLE IF NOT EXISTS chat_sessions (
  user_id INTEGER PRIMARY KEY,
  support_id INTEGER,
  started_ts INTEGER,
  is_active INTEGER DEFAULT 1
);
