import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager


class StoryManager:
    def __init__(self):
        # 数据库文件放在项目根目录（core 的上一级）
        self.db_path = Path(__file__).parent.parent / "story_app.db"
        self._init_db()

    @contextmanager
    def _get_conn(self):
        """打开连接，用完自动提交并关闭，避免 Windows 文件锁"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self):
        """如果表不存在，就自动创建"""
        with self._get_conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS stories (
                    story_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    user_prompt TEXT
                );

                CREATE TABLE IF NOT EXISTS chapters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    story_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (story_id) REFERENCES stories(story_id) ON DELETE CASCADE
                );
                
                CREATE TABLE IF NOT EXISTS story_memories(
                     story_id TEXT PRIMARY KEY,
                     plot_summary TEXT NOT NULL DEFAULT '',
                     character_state TEXT NOT NULL DEFAULT '',
                     updated_at TEXT NOT NULL,
                     FOREIGN KEY (story_id) REFERENCES stories(story_id) ON DELETE CASCADE
                )
                """
            )

    def save_new_story(self, title, user_prompt, ai_content):
        """保存一个全新的故事，返回 story_id"""
        story_id = time.strftime("%Y%m%d_%H%M%S")
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        with self._get_conn() as conn:
            exists = conn.execute(
                "SELECT 1 FROM stories WHERE story_id = ?", (story_id,)
            ).fetchone()
            if exists:
                story_id = f"{story_id}_{int(time.time() * 1000) % 1000}"

            conn.execute(
                "INSERT INTO stories (story_id, title, created_at, user_prompt) VALUES (?, ?, ?, ?)",
                (story_id, title, now, user_prompt)
            )
            conn.execute(
                "INSERT INTO chapters (story_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (story_id, "user", user_prompt, now)
            )
            conn.execute(
                "INSERT INTO chapters (story_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (story_id, "assistant", ai_content, now)
            )

        return story_id

    def append_chapter(self, story_id, user_prompt, ai_content):
        """给已有的故事添加新章节"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        with self._get_conn() as conn:
            exists = conn.execute(
                "SELECT 1 FROM stories WHERE story_id = ?", (story_id,)
            ).fetchone()
            if not exists:
                return False

            conn.execute(
                "INSERT INTO chapters (story_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (story_id, "user", user_prompt, now)
            )
            conn.execute(
                "INSERT INTO chapters (story_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (story_id, "assistant", ai_content, now)
            )
        return True

    def get_all_stories(self):
        """获取所有故事列表，按照最新的排在最前面"""
        with self._get_conn() as conn:
            story_rows = conn.execute(
                "SELECT story_id, title, created_at FROM stories ORDER BY created_at DESC"
            ).fetchall()

            stories = []
            for row in story_rows:
                chapter_rows = conn.execute(
                    "SELECT role, content FROM chapters WHERE story_id = ? ORDER BY id ASC",
                    (row["story_id"],)
                ).fetchall()

                stories.append({
                    "story_id": row["story_id"],
                    "title": row["title"],
                    "created_at": row["created_at"],
                    "chapters": [
                        {"role": c["role"], "content": c["content"]}
                        for c in chapter_rows
                    ]
                })
            return stories

    def get_story(self, story_id):
        """读取特定故事的详情"""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT story_id, title, created_at FROM stories WHERE story_id = ?",
                (story_id,)
            ).fetchone()
            if not row:
                return None

            chapter_rows = conn.execute(
                "SELECT role, content FROM chapters WHERE story_id = ? ORDER BY id ASC",
                (story_id,)
            ).fetchall()

            return {
                "story_id": row["story_id"],
                "title": row["title"],
                "created_at": row["created_at"],
                "chapters": [
                    {"role": c["role"], "content": c["content"]}
                    for c in chapter_rows
                ]
            }

    def delete_story(self,story_id):
        """根据 story_id 删除故事，章节会随外键级联自动删除"""
        with self._get_conn() as conn:
            cur = conn.execute(
                "DELETE FROM stories WHERE story_id = ?",
                (story_id,)
            )
            return cur.rowcount >0


    def get_story_memory(self,story_id):
        """获取故事的长期记忆，没有则返回空"""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT plot_summary,character_state,updated_at "
                "FROM story_memories WHERE story_id = ?",
                (story_id,)
            ).fetchone()
            if not row:
                return {
                    "plot_summary":"",
                    "character_state":"",
                    "updated_at":""
                }
            return {
                "plot_summary":row["plot_summary"],
                "character_state":row["character_state"],
                "updated_at":row["updated_at"]
            }

    def upsert_story_memory(self,story_id,plot_summary,character_state):
        """新增或更新故事记忆"""
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        with self._get_conn() as conn:
            exists = conn.execute(
                "SELECT 1 FROM stories WHERE story_id = ?", (story_id,)
            ).fetchone()
            if not exists:
                return False

            conn.execute(
                """
                INSERT INTO story_memories (story_id, plot_summary, character_state, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(story_id) DO UPDATE SET
                    plot_summary = excluded.plot_summary,
                    character_state = excluded.character_state,
                    updated_at = excluded.updated_at
                """,
                (story_id, plot_summary, character_state, now)
            )
        return True



