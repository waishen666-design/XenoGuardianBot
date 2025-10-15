from keep_alive import keep_alive
import discord
from discord.ext import commands
import aiohttp, asyncio, re, os, datetime

keep_alive()

TOKEN = os.getenv("TOKEN")
OWNER_ID =1379001565079146550# 改成你的 Discord 用户 ID
LOG_CHANNEL_NAME = "xeno-logs"
DELETE_THRESHOLD = 3
TIME_WINDOW = 10

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)
recent_deletes = {}
bad_words = ["nigger", "chink", "faggot", "retard", "bitch", "whore", "slut", "gay"]

async def log_message(guild, message):
    channel = discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)
    if not channel:
        channel = await guild.create_text_channel(LOG_CHANNEL_NAME)
    await channel.send(f"[{datetime.datetime.now()}] {message}")

@bot.event
async def on_ready():
    print(f"🛡️ Xeno Guardian 已上线：{bot.user}")
    for guild in bot.guilds:
        await log_message(guild, f"✅ 机器人已启动并保护服务器：{guild.name}")
    await bot.change_presence(activity=discord.Game(name="守护服务器安全中"))

@bot.event
async def on_guild_channel_delete(channel):
    async for entry in channel.guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
        if entry.user.id == OWNER_ID:
            return
        user = entry.user
        guild = channel.guild
        if user.id not in recent_deletes:
            recent_deletes[user.id] = []
        recent_deletes[user.id].append(asyncio.get_event_loop().time())
        recent_deletes[user.id] = [t for t in recent_deletes[user.id] if asyncio.get_event_loop().time() - t < TIME_WINDOW]
        if len(recent_deletes[user.id]) >= DELETE_THRESHOLD:
            await guild.ban(user, reason="疑似Nuke攻击")
            await log_message(guild, f"⚠️ 用户 {user} 被封禁（疑似Nuke攻击）")
            recent_deletes[user.id].clear()

async def check_image(url):
    api_url = "https://api.moderatecontent.com/moderate/"
    params = {"url": url, "key": "demo"}  # 替换 demo 为你的 ModerateContent API Key
    async with aiohttp.ClientSession() as session:
        async with session.get(api_url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                rating = data.get("rating_label", "unknown")
                if rating in ["adult", "violence"]:
                    return True
    return False

@bot.event
async def on_message(message):
    if message.author.bot or message.author.id == OWNER_ID:
        return
    if any(re.search(rf"\\b{word}\\b", message.content.lower()) for word in bad_words):
        await message.delete()
        await message.channel.send(f"🚫 {message.author.mention}，请注意用词。", delete_after=5)
        await log_message(message.guild, f"🗣️ 侮辱性消息已删除：{message.author}")
        return
    if message.attachments:
        for file in message.attachments:
            if any(file.filename.lower().endswith(ext) for ext in [".jpg", ".png", ".jpeg", ".gif", ".webp"]):
                flagged = await check_image(file.url)
                if flagged:
                    await message.delete()
                    await message.channel.send(f"🚫 {message.author.mention}，你的图片不符合内容规范。", delete_after=5)
                    await log_message(message.guild, f"🩸 已删除违规图片：{file.filename}（{message.author}）")
                    return
    await bot.process_commands(message)

@bot.command()
async def whitelist(ctx, user: discord.User):
    global OWNER_ID
    OWNER_ID = user.id
    await ctx.send(f"✅ {user.name} 已加入白名单（不会被误封）。")

@bot.command()
async def ping(ctx):
    await ctx.send("🏓 Pong! 系统正常运行中。")

@bot.command()
async def status(ctx):
    await ctx.send(f"🧠 Xeno Guardian 正在守护 {len(bot.guilds)} 个服务器。")

bot.run(TOKEN)