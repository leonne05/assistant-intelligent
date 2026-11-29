import re


class DocumentBuilder:
    """Classe mère des fabricants de documents (PDF, Word) : elle ne s'utilise pas directement.

    Elle découpe un texte Markdown en blocs (titres, paragraphes, listes) et repère le gras.
    Chaque classe fille transforme ces blocs en un vrai fichier.
    """

    def __init__(self):

        if type(self) is DocumentBuilder:
            raise TypeError("DocumentBuilder est une classe mère : crée plutôt une de ses classes filles.")


    def build_blocks(self, blocks, title):
        raise NotImplementedError("La classe fille doit transformer les blocs en fichier.")


    def build(self, markdown, title):
        return self.build_blocks(blocks=self.parse_markdown(markdown=markdown), title=title)


    def parse_markdown(self, markdown):

        blocks = []
        paragraph_lines = []

        def flush_paragraph():
            if paragraph_lines:
                blocks.append({"type": "paragraph", "text": " ".join(paragraph_lines)})
                paragraph_lines.clear()

        for raw_line in markdown.split("\n"):
            line = raw_line.rstrip()
            stripped = line.strip()

            heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            bullet = re.match(r"^(\s*)[-*•]\s+(.*)$", line)
            number = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", line)

            if not stripped:
                flush_paragraph()
            elif re.match(r"^[-*_]{3,}$", stripped):
                flush_paragraph()
            elif heading:
                flush_paragraph()
                blocks.append({"type": "heading", "level": min(len(heading.group(1)), 4), "text": heading.group(2)})
            elif bullet:
                flush_paragraph()
                level = min(len(bullet.group(1)) // 2, 2)
                blocks.append({"type": "bullet", "level": level, "text": bullet.group(2)})
            elif number:
                flush_paragraph()
                level = min(len(number.group(1)) // 2, 2)
                blocks.append({"type": "number", "level": level, "number": number.group(2), "text": number.group(3)})
            else:
                paragraph_lines.append(stripped)

        flush_paragraph()

        return blocks


    def split_bold(self, text):

        parts = text.replace("`", "").split("**")

        return [(part, index % 2 == 1) for index, part in enumerate(parts) if part]