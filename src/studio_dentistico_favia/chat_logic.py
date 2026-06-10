from dataclasses import dataclass
from typing import List, Optional
import json
import resend
from openai import OpenAI


@dataclass
class Message:
    """
    Classe di supporto per rappresentare un messaggio nella chat.
    Contiene il ruolo (utente o assistente) e il contenuto del messaggio.
    """

    role: str
    content: str


class ChatLogic:
    """
    Classe principale che gestisce la logica della chat con l'assistente AI.
    Si occupa di:
    - Gestire i thread delle conversazioni
    - Processare i messaggi
    - Inviare email
    - Gestire le chiamate a funzioni
    """

    def __init__(self, openai_key: str, resend_key: str, assistant_id: str):
        """
        Inizializza la classe con le chiavi API necessarie.

        Parametri:
        - openai_key: Chiave API per OpenAI
        - resend_key: Chiave API per il servizio email Resend
        - assistant_id: ID dell'assistente OpenAI da utilizzare
        """

        self.client = OpenAI(api_key=openai_key)
        resend.api_key = resend_key
        self.assistant_id = assistant_id
        self.thread_id = None

    def initialize_thread(self):
        """
        Crea un nuovo thread di conversazione se non ne esiste già uno.
        Un thread rappresenta una sessione di chat completa.

        Ritorna:
        - L'ID del thread creato o esistente
        """

        if not self.thread_id:
            thread = self.client.beta.threads.create()
            self.thread_id = thread.id
        return self.thread_id

    def send_email(self, name: str, email: str) -> str:
        """
        Invia un'email di benvenuto all'utente utilizzando il servizio Resend.

        Parametri:
        - name: Nome dell'utente
        - email: Indirizzo email dell'utente

        Ritorna:
        - Messaggio di successo o errore dell'invio
        """

        try:
            r = resend.Emails.send(
                {
                    "from": "onboarding@resend.dev",
                    "to": email,
                    "subject": "Ciao Benvenuto, da Studio Dentistico Favia",
                    "html": f"""
                        <p>Gentile {name},</p>

                        <p>Abbiamo ricevuto la sua richiesta di contatto.</p>

                        <p>Lo staff dello Studio Dentistico Favia la ricontatterà al più presto.</p>

                        <p>Cordiali saluti,<br>
                        Studio Dentistico Favia</p>
                        """,
                }
            )
            return "Email sent successfully"
        except Exception as e:
            return f"Failed to send email: {str(e)}"

    def handle_function_calls(self, run, thread_id: str):
        """
        Gestisce le chiamate a funzioni richieste dall'assistente AI.
        Attualmente supporta solo la funzione di invio email.

        Parametri:
        - run: Oggetto run corrente dell'assistente
        - thread_id: ID del thread di conversazione

        Ritorna:
        - Il risultato dell'esecuzione delle funzioni richieste
        """

        tool_calls = run.required_action.submit_tool_outputs.tool_calls
        tool_outputs = []

        for tool in tool_calls:
            function_name = tool.function.name
            function_args = json.loads(tool.function.arguments)

            if function_name == "send_email":
                output = self.send_email(**function_args)
            else:
                output = f"Unknown function: {function_name}"

            tool_outputs.append({"tool_call_id": tool.id, "output": output})

        print("*" * 80)
        print("DEBUG")
        print("*" * 80)
        print(tool_outputs)
        print("*" * 80)

        if tool_outputs:
            try:
                return self.client.beta.threads.runs.submit_tool_outputs_and_poll(
                    thread_id=thread_id, run_id=run.id, tool_outputs=tool_outputs
                )
            except Exception as e:
                print(f"Failed to submit tool outputs: {e}")
                return None

    def process_message(self, user_message: str) -> Optional[str]:
        """
        Elabora un messaggio dell'utente e restituisce la risposta dell'assistente.

        Il processo include:
        1. Inizializzazione del thread se necessario
        2. Creazione del messaggio nel thread
        3. Esecuzione della richiesta all'assistente
        4. Gestione di eventuali chiamate a funzioni
        5. Recupero della risposta

        Parametri:
        - user_message: Il messaggio dell'utente da processare

        Ritorna:
        - La risposta dell'assistente o None in caso di errore
        """

        thread_id = self.initialize_thread()

        # Crea il messaggio nel thread
        self.client.beta.threads.messages.create(
            thread_id=thread_id, role="user", content=user_message
        )

        # Crea e monitora l'esecuzione
        run = self.client.beta.threads.runs.create_and_poll(
            thread_id=thread_id, assistant_id=self.assistant_id
        )


        while run.status != "completed":
            # STATI DI run.status
            # "queued" → in attesa
            # "in_progress" → in corso
            # "completed" → terminato
            # "requires_action" → ha bisogno che tu esegua una funzione (es. invia email)
            # "failed" → errore

            # Finché l’AI non ha finito, tu continui a controllare il suo stato usando retrieve.
            
            run = self.client.beta.threads.runs.retrieve(
                thread_id=thread_id, run_id=run.id
            )
            # Se l’AI ha bisogno che venga eseguita una funzione, la esegui e poi continui a controllare.
            if run.status == "requires_action":
                run = self.handle_function_calls(run, thread_id)
                if not run:
                    return None

        # Recupera i messaggi e ritorna l'ultima risposta dell'assistente
        messages = self.client.beta.threads.messages.list(thread_id=thread_id)
        for message in messages.data:
            if message.run_id == run.id and message.role == "assistant":
                return message.content[0].text.value

        return None

    def fetch_messages(self, thread_id: str):
        """
        Recupera tutti i messaggi per un determinato thread.

        Parametri:
        - thread_id: ID del thread di cui recuperare i messaggi

        Ritorna:
        - Lista di tutti i messaggi nel thread
        """

        return self.client.beta.threads.messages.list(thread_id=thread_id)
