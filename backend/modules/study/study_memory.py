import json

from modules.sqlite_memory import SqliteMemory


class StudyMemory(SqliteMemory):
    """Mémoire des études : cours, échanges, quiz, résultats, matières et plans de révision."""

    def create_tables(self):
        self.create_json_table(table="courses", key_column="course_id")
        self.create_table(
            table="messages",
            columns="id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL",
        )
        self.create_table(
            table="quizzes",
            columns="quiz_id TEXT PRIMARY KEY, course_id TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL",
        )
        self.create_table(
            table="attempts",
            columns=(
                "id INTEGER PRIMARY KEY AUTOINCREMENT, quiz_id TEXT NOT NULL, course_id TEXT NOT NULL, "
                "topic TEXT NOT NULL, correct INTEGER NOT NULL, answered_at TEXT NOT NULL"
            ),
        )
        self.create_table(table="subjects", columns="name TEXT PRIMARY KEY, created_at TEXT NOT NULL")
        self.create_table(
            table="plans",
            columns="plan_id TEXT PRIMARY KEY, subject TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL",
        )


    # --- Cours ---

    def save_course(self, course_id, course):
        self.save_json(table="courses", key_column="course_id", key=course_id, data=course)


    def load_all_courses(self):
        return self.load_all_json(table="courses", key_column="course_id")


    def delete_course(self, course_id):
        self.delete_by_key(table="courses", key_column="course_id", key=course_id)


    # --- Échanges avec JARVIS ---

    def add_message(self, role, content):
        self.write(
            sql="INSERT INTO messages (role, content, created_at) VALUES (?, ?, ?)",
            parameters=(role, content, self.now()),
        )


    def get_recent_messages(self, limit):
        rows = self.read(
            sql="SELECT role, content, created_at FROM messages ORDER BY id DESC LIMIT ?",
            parameters=(limit,),
        )

        return [{"role": role, "content": content, "created_at": created_at} for role, content, created_at in reversed(rows)]


    def clear_messages(self):
        self.write(sql="DELETE FROM messages")


    # --- Quiz et résultats ---

    def save_quiz(self, quiz_id, course_id, quiz):
        self.write(
            sql="INSERT OR REPLACE INTO quizzes (quiz_id, course_id, data, created_at) VALUES (?, ?, ?, ?)",
            parameters=(quiz_id, course_id, json.dumps(quiz, ensure_ascii=False), self.now()),
        )


    def load_quiz(self, quiz_id):
        row = self.read_one(sql="SELECT data FROM quizzes WHERE quiz_id = ?", parameters=(quiz_id,))

        return json.loads(row[0]) if row is not None else None


    def delete_quizzes(self, course_id):
        self.write(sql="DELETE FROM quizzes WHERE course_id = ?", parameters=(course_id,))


    def list_quizzes(self):
        rows = self.read(sql="SELECT quiz_id, course_id, data, created_at FROM quizzes ORDER BY created_at DESC")

        return [
            {"quiz_id": quiz_id, "course_id": course_id, "created_at": created_at, "quiz": json.loads(data)}
            for quiz_id, course_id, data, created_at in rows
        ]


    def delete_quiz(self, quiz_id):
        return self.write(sql="DELETE FROM quizzes WHERE quiz_id = ?", parameters=(quiz_id,)) > 0


    def save_attempts(self, quiz_id, course_id, results):
        answered_at = self.now()

        self.write_many(
            sql="INSERT INTO attempts (quiz_id, course_id, topic, correct, answered_at) VALUES (?, ?, ?, ?, ?)",
            parameters_list=[(quiz_id, course_id, topic, 1 if correct else 0, answered_at) for topic, correct in results],
        )


    def get_attempts(self, course_id=None):

        if not course_id:
            return self.read(sql="SELECT course_id, topic, correct, answered_at FROM attempts ORDER BY id")

        return self.read(
            sql="SELECT course_id, topic, correct, answered_at FROM attempts WHERE course_id = ? ORDER BY id",
            parameters=(course_id,),
        )


    def delete_attempts(self, course_id):
        self.write(sql="DELETE FROM attempts WHERE course_id = ?", parameters=(course_id,))


    def clear_attempts(self):
        self.write(sql="DELETE FROM attempts")


    # --- Matières ---

    def add_subject(self, name):
        self.write(sql="INSERT OR IGNORE INTO subjects (name, created_at) VALUES (?, ?)", parameters=(name, self.now()))


    def list_subjects(self):
        rows = self.read(sql="SELECT name FROM subjects ORDER BY name COLLATE NOCASE")

        return [name for (name,) in rows]


    def delete_subject(self, name):
        self.write(sql="DELETE FROM subjects WHERE name = ?", parameters=(name,))


    # --- Plans de révision ---

    def save_plan(self, plan_id, subject, plan):
        self.write(
            sql="INSERT OR REPLACE INTO plans (plan_id, subject, data, created_at) VALUES (?, ?, ?, ?)",
            parameters=(plan_id, subject, json.dumps(plan, ensure_ascii=False), plan["created_at"]),
        )


    def load_plan(self, plan_id):
        row = self.read_one(sql="SELECT data FROM plans WHERE plan_id = ?", parameters=(plan_id,))

        return json.loads(row[0]) if row is not None else None


    def list_plans(self, subject=None):

        if subject:
            rows = self.read(sql="SELECT data FROM plans WHERE subject = ? ORDER BY created_at DESC", parameters=(subject,))
        else:
            rows = self.read(sql="SELECT data FROM plans ORDER BY created_at DESC")

        return [json.loads(data) for (data,) in rows]


    def delete_plan(self, plan_id):
        return self.write(sql="DELETE FROM plans WHERE plan_id = ?", parameters=(plan_id,)) > 0


    def delete_plans(self, subject):
        self.write(sql="DELETE FROM plans WHERE subject = ?", parameters=(subject,))