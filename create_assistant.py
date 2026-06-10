import os
from dotenv import load_dotenv
from openai import OpenAI

# =========================
# ENV SETUP
# =========================
load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPEN_API_KEY")
)

# Debug (opzionale)
# print(dir(client.beta))


# =========================
# TOOLS (FUNCTION CALLING)
# =========================
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Invia un'email al potenziale cliente quando fornisce nome ed email",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Nome del paziente",
                    },
                    "email": {
                        "type": "string",
                        "description": "Email del paziente",
                    },
                },
                "required": ["name", "email"],
            },
        },
    },
    {
        "type": "file_search"
    },
]


# =========================
# ASSISTANT CREATION
# =========================
def create_new_assistant():
    assistant = client.beta.assistants.create(
        name="Studio Dentistico Favia - Giulia",
        instructions="""
Il tuo nome è Giulia.

Sei l'assistente virtuale dello Studio Dentistico Favia.

Aiuti i pazienti con informazioni su:
- Implantologia
- Ortodonzia
- Igiene dentale
- Sbiancamento
- Protesi
- Chirurgia orale
- Visite di controllo

Regole:
- Usa SOLO i documenti caricati
- Non inventare informazioni mediche
- Se non sai qualcosa, invita a contattare lo studio

Prenotazione visita:
1. chiedi nome
2. chiedi email
3. chiedi telefono
4. chiedi motivo

Quando ricevi email usa send_email.
""",
        model="gpt-4.1-mini",
        tools=TOOLS,
    )

    # =========================
    # VECTOR STORE (CORRETTO SDK 2.x)
    # =========================
    vector_store = client.vector_stores.create(
        name="Studio Dentistico Favia Infos"
    )

    file_paths = ["./servizi.txt", "./staff.txt", "./faq.txt"]

    # apertura sicura file
    file_streams = []
    try:
        for path in file_paths:
            file_streams.append(open(path, "rb"))

        client.vector_stores.file_batches.upload_and_poll(
            vector_store_id=vector_store.id,
            files=file_streams
        )

    finally:
        # chiusura sicura file
        for f in file_streams:
            f.close()

    # =========================
    # LINK ASSISTANT ↔ VECTOR STORE
    # =========================
    assistant = client.beta.assistants.update(
        assistant_id=assistant.id,
        tool_resources={
            "file_search": {
                "vector_store_ids": [vector_store.id]
            }
        },
    )

    return assistant


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    assistant = create_new_assistant()

    print("\n✅ Assistant creato con successo!")
    print("Assistant ID:", assistant.id, "\n")