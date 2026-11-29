from modules.meetings.report_tool import ReportTool


class ReportEditor(ReportTool):
    """Modifie le texte du compte rendu : à la main, ou en demandant une correction à l'IA."""

    def __init__(self, meeting_store, llm_client, details_reader, report_writer, correct_context):
        super().__init__(meeting_store=meeting_store)
        self.llm_client = llm_client
        self.details_reader = details_reader
        self.report_writer = report_writer
        self.correct_context = correct_context

        self.max_text_length = 8000
        self.max_instruction_length = 1000


    def edit(self, meeting_id, text=None, decisions=None, open_points=None):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        if text is not None:
            text = text.strip()

            if not text:
                raise ValueError("Le compte rendu ne peut pas être vide.")

            if len(text) > self.max_text_length:
                raise ValueError("Le compte rendu est trop long.")

            report["text"] = text

        if decisions is not None:
            report["decisions"] = self.details_reader.clean_text_list(raw_list=decisions)

        if open_points is not None:
            report["open_points"] = self.details_reader.clean_text_list(raw_list=open_points)

        self.mark_as_draft(report=report)
        self.save_meeting(meeting_id=meeting_id)

        return report


    def check_instruction(self, instruction):

        instruction = (instruction or "").strip()

        if not instruction:
            raise ValueError("Dis-moi ce que je dois corriger.")

        if len(instruction) > self.max_instruction_length:
            raise ValueError("La correction est trop longue : résume-la en quelques phrases.")

        return instruction


    def ask_correction(self, meeting, report, instruction):
        """Demande à l'IA le texte corrigé du compte rendu."""

        new_text = self.llm_client.ask_paced(
            context=self.correct_context,
            text_interaction=(
                self.report_writer.get_meeting_header(meeting=meeting)
                + "\n\n## Compte rendu actuel\n\n" + report["text"]
                + "\n\n## Correction demandée\n\n" + instruction
            ),
        ).strip()

        if not new_text:
            raise RuntimeError("La correction n'a pas pu être appliquée.")

        return new_text


    def refresh_details(self, meeting, report):
        """Relit les décisions et actions dans le texte corrigé ; sinon, signale qu'elles sont à vérifier."""

        meeting_text = (
            self.report_writer.get_meeting_header(meeting=meeting)
            + "\n\n## Notes prises pendant la réunion\n\n" + report["text"]
        )
        details, details_available = self.report_writer.read_details(meeting_text=meeting_text)

        if details_available:
            report["decisions"] = details["decisions"]
            report["actions"] = details["actions"]
            report["open_points"] = details["open_points"]
        else:
            report["details_outdated"] = True


    def correct(self, meeting_id, instruction):

        meeting, report = self.get_meeting_and_report(meeting_id=meeting_id)

        if meeting is None:
            return None

        instruction = self.check_instruction(instruction=instruction)

        report["text"] = self.ask_correction(meeting=meeting, report=report, instruction=instruction)
        report["details_outdated"] = False
        self.refresh_details(meeting=meeting, report=report)

        self.mark_as_draft(report=report)
        self.save_meeting(meeting_id=meeting_id)

        return report