class RevisionDayBuilder:
    """Prépare le programme d'une journée de révision : leçon(s) du jour, points faibles, ou veille d'examen."""

    def __init__(self):
        self.recall_minutes = 10
        self.quiz_minutes = 15
        self.max_weak_topics = 6


    def lesson_label(self, entries):

        numbers = [str(entry["lesson_number"]) for entry in entries]

        if len(numbers) == 1:
            return f"la leçon {numbers[0]}"

        return "les leçons " + ", ".join(numbers[:-1]) + " et " + numbers[-1]


    def lesson_title(self, entries, step):

        title = self.lesson_label(entries=entries).replace("la leçon", "Leçon").replace("les leçons", "Leçons")

        return title if step == 0 else f"{title} ({step + 1}e passage)"


    def split_minutes(self, total, parts):

        share = total // parts

        return [share + (total - share * parts if index == parts - 1 else 0) for index in range(parts)]


    def build_study_day(self, entries, step, previous_entries, weak_topics, minutes_per_day):

        sessions = []
        recall = min(self.recall_minutes, minutes_per_day // 5) if previous_entries else 0

        if recall:
            sessions.append({
                "minutes": recall,
                "task": f"Rappel express : sans regarder tes notes, redis à voix haute les points clés de {self.lesson_label(entries=previous_entries)}.",
            })

        remaining = minutes_per_day - recall
        read_total = round(remaining * 0.5)
        quiz_total = remaining - read_total

        for entry, minutes in zip(entries, self.split_minutes(total=read_total, parts=len(entries))):
            label = self.lesson_label(entries=[entry])

            if step == 0:
                task = f"Lis la synthèse de {label}, puis son résumé complet : souligne ce que tu ne sais pas expliquer."
            else:
                task = f"Reprends {label} : refais le résumé de mémoire, puis compare avec la synthèse."

            weak = weak_topics.get(entry["course_id"], [])

            if weak:
                task += " Points faibles à retravailler : " + ", ".join(weak[:4]) + "."

            sessions.append({"minutes": minutes, "task": task})

        sessions.append({
            "minutes": quiz_total,
            "task": f"Quiz : fais un quiz avec JARVIS sur {self.lesson_label(entries=entries)}, puis note les questions ratées.",
        })

        return {"title": self.lesson_title(entries=entries, step=step), "sessions": sessions, "note": None}


    def collect_weak_topics(self, entries, weak_topics):
        """Les points faibles de toutes les leçons, sans doublon, en gardant les premiers."""

        topics = []

        for entry in entries:
            for topic in weak_topics.get(entry["course_id"], []):
                if topic not in topics:
                    topics.append(topic)

        return topics[:self.max_weak_topics]


    def build_weak_day(self, entries, weak_topics, minutes_per_day):

        topics = self.collect_weak_topics(entries=entries, weak_topics=weak_topics)
        quiz_minutes = min(self.quiz_minutes, minutes_per_day // 3)
        sessions = []

        if topics:
            for topic, minutes in zip(topics, self.split_minutes(total=minutes_per_day - quiz_minutes, parts=len(topics))):
                sessions.append({
                    "minutes": minutes,
                    "task": f"Reprends la notion « {topic} » : relis le passage du cours, puis explique-la avec tes propres mots.",
                })

            sessions.append({
                "minutes": quiz_minutes,
                "task": "Quiz ciblé : demande à JARVIS un quiz centré sur ces notions, puis corrige-toi.",
            })
        else:
            sessions.append({
                "minutes": minutes_per_day,
                "task": "Aucun point faible enregistré pour l'instant : fais un quiz par leçon avec JARVIS pour les repérer, puis retravaille les erreurs.",
            })

        return {"title": "Points faibles", "sessions": sessions, "note": None}


    def build_final_day(self, entries, minutes_per_day):

        read_minutes = round(minutes_per_day * 0.6)
        quiz_minutes = minutes_per_day - read_minutes

        return {
            "title": "Révision générale",
            "sessions": [
                {"minutes": read_minutes, "task": f"Relis les synthèses de {self.lesson_label(entries=entries)}, une par une."},
                {"minutes": quiz_minutes, "task": "Fais un quiz sur chaque leçon, ou un quiz mélangé, puis corrige-toi."},
            ],
            "note": "Veille d'examen : pas de nouvelle notion, et couche-toi tôt.",
        }