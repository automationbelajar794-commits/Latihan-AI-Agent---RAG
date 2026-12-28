import os
import discord
from dotenv import load_dotenv
from groq import AsyncGroq, RateLimitError

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not DISCORD_TOKEN or not GROQ_API_KEY:
    raise SystemExit("DISCORD_TOKEN dan GROQ_API_KEY harus diisi di .env")

SYSTEM_PROMPT = (
    "Kamu adalah asisten AI di Discord. "
    "Jawab dalam Bahasa Indonesia yang santai, jelas, dan membantu. "
    "Jawaban jangan terlalu panjang kecuali diminta."
)

groq_client = AsyncGroq(api_key=GROQ_API_KEY)

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

# nyimpen riwayat chat per channel
history = {}

@client.event
async def on_ready():
    print(f"Bot nyala sebagai {client.user}")

@client.event
async def on_message(message):
    # jangan bales diri sendiri
    if message.author == client.user:
        return

    # bot cuma bales kalau di-mention atau diawali !ai
    is_mentioned = client.user in message.mentions
    is_command = message.content.lower().startswith("!ai ")

    if not is_mentioned and not is_command:
        return

    # bersihin teks pertanyaan
    pertanyaan = message.content
    pertanyaan = pertanyaan.replace(f"<@{client.user.id}>", "")
    pertanyaan = pertanyaan.replace(f"<@!{client.user.id}>", "")
    if is_command:
        pertanyaan = pertanyaan[4:]
    pertanyaan = pertanyaan.strip()

    if not pertanyaan:
        await message.reply("Tanya apa bro? Contoh: `!ai jelasin apa itu RAG`")
        return

    channel_id = message.channel.id
    if channel_id not in history:
        history[channel_id] = []

    history[channel_id].append({"role": "user", "content": pertanyaan})
    # simpen 10 chat terakhir aja biar gak boros token
    history[channel_id] = history[channel_id][-10:]

    async with message.channel.typing():
        try:
            response = await groq_client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT}
                ] + history[channel_id],
                temperature=0.7,
                max_tokens=1000,
            )

            jawaban = response.choices[0].message.content

        except RateLimitError:
            jawaban = "Lagi kena limit Groq bro, tunggu bentar terus coba lagi."
        except Exception as e:
            jawaban = f"Error cok: {e}"

    history[channel_id].append({"role": "assistant", "content": jawaban})

    # Discord max 2000 karakter per pesan
    for i in range(0, len(jawaban), 1900):
        await message.reply(jawaban[i:i+1900])

client.run(DISCORD_TOKEN)