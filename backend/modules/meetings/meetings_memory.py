from modules.sqlite_memory import SqliteMemory


class MeetingsMemory(SqliteMemory):
    """Mémoire des réunions : une table, une réunion complète en JSON par ligne."""

    def create_tables(self):
        self.create_json_table(table="meetings", key_column="meeting_id")


    def save_meeting(self, meeting_id, meeting):
        self.save_json(table="meetings", key_column="meeting_id", key=meeting_id, data=meeting)


    def load_all_meetings(self):
        return self.load_all_json(table="meetings", key_column="meeting_id")


    def delete_meeting(self, meeting_id):
        self.delete_by_key(table="meetings", key_column="meeting_id", key=meeting_id)