import re


class MarkFormatter:
    """Met en forme les passages marqués : les met en gras dans un texte et en fait une petite liste."""

    def build_section(self, marks):

        if not marks:
            return ""

        lines = [f"- **{mark['text']}**" for mark in marks]

        return "## Passages marqués par toi\n\n" + "\n".join(lines)


    def apply_bold(self, text, marks):

        for mark in marks:
            words = mark["text"].split()

            if not words:
                continue

            pattern = re.compile(r"\s+".join(re.escape(word) for word in words), re.IGNORECASE)

            def bold(match):
                before = match.string[max(0, match.start() - 2):match.start()]
                after = match.string[match.end():match.end() + 2]

                if before == "**" and after == "**":
                    return match.group(0)

                return f"**{match.group(0)}**"

            text = pattern.sub(bold, text)

        return text


    def apply(self, text, marks):

        if not marks:
            return text

        marked_text = self.apply_bold(text=text, marks=marks)

        return marked_text.rstrip() + "\n\n" + self.build_section(marks=marks)