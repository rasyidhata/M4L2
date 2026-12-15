import discord
from discord.ext import commands, tasks
from logic import DatabaseManager, hide_img
from config import TOKEN, DATABASE
import os

intents = discord.Intents.default()
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

manager = DatabaseManager(DATABASE)
manager.create_tables()
manager.fill_prizes()

# Perintah untuk user melakukan registrasi
@bot.command()
async def start(ctx):
    user_id = ctx.author.id
    if user_id in manager.get_users():
        await ctx.send("Kamu sudah terdaftar!")
    else:
        manager.add_user(user_id, ctx.author.name)
        await ctx.send("""Hai! Selamat datang! Kamu telah berhasil terdaftar! Kamu akan menerima gambar baru setiap menit, dan kamu akan memiliki kesempatan untuk mendapatkannya! Untuk melakukan ini, kamu perlu mengklik tombol 'Dapatkan!' Hanya tiga pengguna pertama yang mengklik tombol 'Dapatkan!' yang akan mendapatkan gambar! =)""")

# Perintah untuk menampilkan rating
@bot.command()
async def rating(ctx):
    res = manager.get_rating()
    res = [f'| @{x[0]:<11} | {x[1]:<11}|\n{"_"*26}' for x in res]
    res = '\n'.join(res)
    res = f'|USER_NAME    |COUNT_PRIZE|\n{"_"*26}\n' + res
    await ctx.send(f"```\n{res}\n```")

# Tugas terjadwal untuk mengirim gambar
@tasks.loop(minutes=1)
async def send_message():
    prize = manager.get_random_prize()
    if prize is None:
        print('Semua hadiah sudah dibagikan.')
        return
    # Satu hadiah yang sama dikirim ke semua user dalam satu putaran
    prize_id, img = prize[:2]
    hide_img(img)
    for user_id in manager.get_users():
        try:
            user = await bot.fetch_user(user_id)
            await send_image(user, f'hidden_img/{img}', prize_id)
        except discord.HTTPException as e:
            print(f'Gagal mengirim ke {user_id}: {e}')
    manager.mark_prize_used(prize_id)

async def send_image(user, image_path, prize_id):
    with open(image_path, 'rb') as img:
        file = discord.File(img)
        button = discord.ui.Button(label="Dapatkan!", custom_id=str(prize_id))
        view = discord.ui.View()
        view.add_item(button)
        await user.send(file=file, view=view)

@bot.event
async def on_interaction(interaction):
    if interaction.type == discord.InteractionType.component:
        custom_id = interaction.data.get('custom_id', '')
        if not custom_id.isdigit():
            return
        custom_id = int(custom_id)
        user_id = interaction.user.id

        if manager.get_winners_count(custom_id) < 3:
            res = manager.add_winner(user_id, custom_id)
            if res:
                img = manager.get_prize_img(custom_id)
                with open(f'img/{img}', 'rb') as photo:
                    file = discord.File(photo)
                    await interaction.response.send_message(file=file, content="Selamat! Kamu mendapatkan gambar!")
            else:
                await interaction.response.send_message(content="Kamu sudah mendapatkan gambar ini!", ephemeral=True)
        else:
            await interaction.response.send_message(content="Maaf, gambar sudah diambil oleh pemenang lain...", ephemeral=True)

@bot.event
async def on_ready():
    print(f'Masuk sebagai {bot.user}!')
    if not send_message.is_running():
        send_message.start()

bot.run('')