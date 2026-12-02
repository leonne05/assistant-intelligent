from modules.base_module import BaseModule
import json
import re


class CommunicationModule(BaseModule):
    """Module Communications (Elyna).

    Lire les messages autorisés, distinguer les homonymes, rédiger un message
    et ne jamais l'envoyer sans la confirmation de l'utilisateur.
    Les messages viennent des applis que l'utilisateur a connectées
    (Démo, Telegram, WhatsApp Business, Microsoft Teams) : voir connectors/.
    """

    name = "Communications"
    owner = "Elyna"

    MODEL = "ministral-8b-latest"
    YES_WORDS = {"oui", "ouais", "envoie", "envoie-le", "valide", "confirme", "ok", "vas-y", "d'accord"}
    NO_WORDS = {"non", "annule", "stop", "laisse", "n'envoie pas"}
    NO_APP = "Aucune messagerie n'est connectée. Choisis tes applis dans les réglages de JARVIS."
    MIN_CONTENT_WORDS = 3   # en dessous, la phrase ne contient que le nom du contact

    def __init__(self, mistral_client, connection_manager):
        super().__init__()
        self.mistral_client = mistral_client
        self.connection_manager = connection_manager
        # Carnet d'adresses : donne la relation (client, collègue...) et le numéro de chaque contact.
        self.address_book = self.read_json(file_path="./data/contacts.json")
        self.pending_action = None
        self.actions = {
            "SEND_MESSAGE": self.send_message,
            "SUMMARIZE_GROUP": self.summarize_group,
            "READ_MESSAGES": self.read_messages,
        }

    @property
    def demo(self):
        # La mention "(Démo, données fictives)" n'apparaît que si seule la démo est connectée.
        return self.connection_manager.only_demo()

    @staticmethod
    def read_json(file_path):
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def words(text_interaction):
        return set(re.findall(r"[\w'-]+", text_interaction.lower()))

    def ask_llm(self, system_prompt, user_prompt):
        return self.mistral_client.chat.complete(
            model=self.MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        ).choices[0].message.content.strip()

    # ---------- Conversations des applis connectées ----------

    def conversations(self):
        return self.connection_manager.list_conversations()

    @property
    def contacts(self):
        """Le carnet d'adresses + les personnes avec qui on a une conversation dans une appli."""
        contacts = list(self.address_book)
        known = {contact["name"].lower() for contact in contacts}
        for conversation in self.conversations():
            if conversation["type"] == "contact" and conversation["name"].lower() not in known:
                # Pas de relation connue : on met le nom de l'appli ("Marc sur Teams" marchera).
                contacts.append({"name": conversation["name"], "relation": conversation["app"]})
                known.add(conversation["name"].lower())
        return contacts

    def get_conversation(self, name):
        for conversation in self.conversations():
            if conversation["type"] == "contact" and conversation["name"].lower() == name.lower():
                return conversation
        return None

    # ---------- Consulter les messages autorisés ----------

    def read_messages(self, entities, text_interaction):
        if not self.connection_manager.connected():
            return self.NO_APP

        contacts = self.find_contacts(entities.get("contact") or text_interaction)
        if len(contacts) != 1:
            return "De qui veux-tu lire les messages ? Donne-moi le prénom et le nom."

        name = contacts[0]["name"]
        conversation = self.get_conversation(name)
        if conversation is None:
            return f"Je ne trouve aucune conversation avec {name} dans tes applis connectées."
        if not conversation["authorized"]:
            return f"Je n'ai pas l'autorisation de lire les messages de {name}."

        messages = self.connection_manager.get_messages(conversation, limit=10)
        if not messages:
            return f"Il n'y a pas encore de message avec {name}."

        last_message = messages[-1]
        return (f"Dernier message de la conversation avec {name} sur {conversation['app']}, "
                f"de {last_message['sender']} : {last_message['content']}")

    # ---------- Distinguer les homonymes ----------

    def find_contacts(self, text_interaction, contacts=None):
        """Renvoie les contacts qui correspondent le mieux (nom, prénom ou relation)."""
        contacts = contacts or self.contacts
        text_words = self.words(text_interaction)

        scores = []
        for contact in contacts:
            contact_words = self.words(contact["name"]) | self.words(contact["relation"])
            scores.append(len(contact_words & text_words))

        best_score = max(scores, default=0)
        if best_score == 0:
            return []
        return [contact for contact, score in zip(contacts, scores) if score == best_score]

    @staticmethod
    def describe(contacts):
        return " ou ".join(f"{contact['name']} ({contact['relation']})" for contact in contacts)

    def extract_content(self, text_interaction, contact):
        """Ce qui reste de la phrase une fois le nom du contact enlevé.
        Ex : "Marc Martin, dis-lui que je serai en retard" -> "dis-lui que je serai en retard".
        Renvoie None si la phrase ne contient que le nom."""
        contact_words = self.words(contact["name"]) | self.words(contact["relation"])
        remaining = [word for word in re.findall(r"[\w'-]+", text_interaction)
                     if word.lower() not in contact_words]
        if len(remaining) < self.MIN_CONTENT_WORDS:
            return None
        return " ".join(remaining)

    # ---------- Rédiger une réponse ----------

    def draft(self, contact, content):
        return self.ask_llm(
            system_prompt=(
                "Tu rédiges un message court (1 à 3 phrases) à envoyer de la part de l'utilisateur, à la première personne. "
                "Règles de ton selon la relation : "
                "client, professeur ou supérieur : vouvoiement, poli et professionnel, commence par 'Bonjour' ; "
                "collègue : tutoiement, cordial ; "
                "ami ou famille : tutoiement, chaleureux. "
                "N'invente AUCUNE information que l'utilisateur n'a pas donnée (heure, raison, lieu...). "
                "Ne mets ni signature, ni prénom, ni texte entre crochets. "
                "Réponds uniquement avec le texte du message, sans guillemets."
            ),
            user_prompt=f"Destinataire : {contact['name']} ({contact['relation']})\nCe que l'utilisateur veut dire : {content}",
        )

    def is_new_request(self, text_interaction, action):
        """Pendant la confirmation : la phrase corrige-t-elle le message, ou est-ce une autre demande ?"""
        # 1. Si l'utilisateur nomme un autre contact connu, c'est une nouvelle demande.
        other_contacts = [contact for contact in self.find_contacts(text_interaction)
                          if contact["name"] != action["contact"]["name"]]
        if other_contacts:
            return True
        # 2. Sinon, on demande à l'IA de trancher.
        answer = self.ask_llm(
            system_prompt=(
                "JARVIS vient de proposer un message et attend que l'utilisateur le valide. "
                "Réponds MODIFIER si la phrase de l'utilisateur corrige ou change ce message. "
                "Réponds NOUVELLE si c'est une autre demande (écrire à quelqu'un d'autre, poser une question...). "
                "Réponds par un seul mot."
            ),
            user_prompt=f"Message proposé à {action['contact']['name']} : {action['draft']}\nPhrase de l'utilisateur : {text_interaction}",
        )
        return "NOUVELLE" in answer.upper()

    def propose(self, contact, content, conversation=None):
        conversation = conversation or self.get_conversation(contact["name"]) \
            or self.connection_manager.start_conversation(contact)
        if conversation is None:
            self.pending_action = None
            return f"Je ne peux écrire à {contact['name']} avec aucune de tes applis connectées."

        draft = self.draft(contact, content)
        self.pending_action = {"step": "confirm", "contact": contact, "conversation": conversation, "draft": draft}
        return f"Voici le message pour {contact['name']} sur {conversation['app']} : {draft}. Je l'envoie ?"

    def ask_content_or_propose(self, contact, content):
        """Si on ne sait pas encore quoi écrire, on le demande au lieu d'inventer."""
        if not content:
            self.pending_action = {"step": "content", "contact": contact}
            return f"Que veux-tu dire à {contact['name']} ?"
        return self.propose(contact, content)

    def send_message(self, entities, text_interaction):
        if not self.connection_manager.connected():
            return self.NO_APP

        # Pas de "or text_interaction" : si l'utilisateur n'a pas dit quoi écrire, on lui demandera.
        content = entities.get("message_content")
        name = entities.get("contact")
        if not name:
            self.pending_action = {"step": "contact", "candidates": self.contacts, "content": content}
            return "À qui veux-tu envoyer ce message ?"

        contacts = self.find_contacts(name)
        if not contacts:
            return f"Je ne trouve pas {name} dans tes contacts."

        if len(contacts) > 1:
            self.pending_action = {"step": "contact", "candidates": contacts, "content": content}
            return f"Lequel ? {self.describe(contacts)} ?"

        return self.ask_content_or_propose(contacts[0], content)

    # ---------- Demander confirmation avant envoi ----------

    def has_pending(self):
        return self.pending_action is not None

    def handle_pending(self, text_interaction):
        text_words = self.words(text_interaction)
        action = self.pending_action

        if action["step"] == "content":
            # Ici la phrase EST le message : on n'annule que si elle ne contient qu'un mot comme "non" ou "annule".
            if text_words and text_words <= self.NO_WORDS:
                self.pending_action = None
                return "D'accord, je n'envoie rien."
            return self.propose(action["contact"], text_interaction)

        if text_words & self.NO_WORDS:
            self.pending_action = None
            return "D'accord, je n'envoie rien."

        if action["step"] == "contact":
            contacts = self.find_contacts(text_interaction, action["candidates"])
            if len(contacts) != 1:
                return f"Je n'ai pas compris. {self.describe(action['candidates'][:3])} ?"
            contact = contacts[0]
            # Si la réponse contient aussi le message ("Marc Martin, dis-lui que..."), il remplace l'ancien.
            content = self.extract_content(text_interaction, contact) or action["content"]
            return self.ask_content_or_propose(contact, content)

        # action["step"] == "confirm"
        if text_words & self.YES_WORDS:
            self.pending_action = None
            name = action["contact"]["name"]
            try:
                self.connection_manager.send(action["conversation"], action["draft"])
            except Exception as error:
                print(f"[JARVIS] Envoi impossible à {name} : {error}", flush=True)
                return f"Je n'ai pas réussi à envoyer le message à {name} sur {action['conversation']['app']}."
            return f"C'est envoyé à {name} sur {action['conversation']['app']}."

        # Ni oui ni non : soit l'utilisateur passe à autre chose, soit il corrige le message.
        if self.is_new_request(text_interaction, action):
            self.pending_action = None
            return (f"D'accord, je n'envoie pas le message à {action['contact']['name']}. "
                    "Redis-moi ta nouvelle demande.")

        return self.propose(action["contact"], f"{action['draft']}\nModification demandée : {text_interaction}",
                            action["conversation"])

    # ---------- Résumé de groupe ----------

    def groups(self):
        return [c for c in self.conversations() if c["type"] == "group" and c["authorized"]]

    def find_group(self, entities, text_interaction):
        searched = f"{entities.get('topic', '')} {entities.get('contact', '')} {text_interaction}".lower()
        for group in self.groups():
            if group["name"].lower() in searched:
                return group
        return None

    def summarize_group(self, entities, text_interaction):
        if not self.connection_manager.connected():
            return self.NO_APP

        group = self.find_group(entities, text_interaction)
        if group is None:
            names = ", ".join(group["name"] for group in self.groups()) or "aucun groupe"
            return f"Quel groupe veux-tu que je résume ? J'ai accès à : {names}."

        number = re.search(r"\d+", text_interaction)
        limit = int(number.group()) if number else 50
        messages = self.connection_manager.get_messages(group, limit=limit)
        if not messages:
            return f"Il n'y a aucun message à résumer dans le groupe {group['name']}."

        text = "\n".join(f"{message['sender']} : {message['content']}" for message in messages)
        return self.ask_llm(
            system_prompt=(
                "Tu résumes une conversation de groupe en français, pour une lecture à voix haute. "
                "Deux à quatre phrases, sans liste ni markdown. "
                "Termine par les actions à faire : qui doit faire quoi."
            ),
            user_prompt=text,
        )