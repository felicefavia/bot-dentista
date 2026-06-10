import os
import chainlit as cl
from dotenv import load_dotenv

from chat_logic import ChatLogic

# Carica le variabili d'ambiente
load_dotenv()

OPENAI_KEY = os.getenv("OPEN_API_KEY")
RESEND_KEY = os.getenv("RESEND_KEY")
ASSISTANT_ID = os.getenv("ASSISTANT_ID")


@cl.on_chat_start
async def on_chat_start():

    # Messaggio di benvenuto
    await cl.Message(
        content="""
🦷 Benvenuto nello Studio Dentistico Favia.

Sono Giulia, l'assistente virtuale dello studio.

Posso aiutarti con:

• Informazioni sui trattamenti
• Implantologia
• Ortodonzia
• Igiene dentale
• Sbiancamento
• Richieste di appuntamento

Come posso aiutarti oggi?
"""
    ).send()

    # Inizializzazione logica chat
    cl.user_session.set(
        "chat_logic",
        ChatLogic(
            openai_key=OPENAI_KEY,
            resend_key=RESEND_KEY,
            assistant_id=ASSISTANT_ID,
        ),
    )


@cl.on_message
async def main(message: cl.Message):

    user_message = message.content

    chat_logic = cl.user_session.get("chat_logic")

    try:

        response = chat_logic.process_message(user_message)

        await cl.Message(
            author="Giulia",
            content=response
        ).send()

    except Exception as e:

        await cl.Message(
            author="Sistema",
            content=f"Si è verificato un errore: {str(e)}"
        ).send()