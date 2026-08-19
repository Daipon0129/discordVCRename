import os
TOKEN = os.getenv("TOKEN")

# ====== だいぽんのチャンネルID ======
GAME_LIST_CHANNEL_ID = 1539424343090536509   # #ゲームリスト
NOTICE_CHANNEL_ID = 1058150283466776667      # #開始通知

# ====== Botトークン ======
TOKEN ="MTUzOTQ0ODAzNDc4MDUxNjQ4Mg.GiD0bu.0QnrmgCUqYE4wC9HiAP_Y_Lc_NaxFlLmWmp83o"

# ====== VC対象（VC1 / VC2） ======
VC1_ID = 1080123317517820004
VC2_ID = 1257819428561621032
TARGET_VC_IDS = {VC1_ID, VC2_ID}

# VC2 の初期名（戻さない）
VC2_INITIAL_NAME = "VC2｜通知OFF"


# ====== ゲームリスト読み取り ======
async def load_games(bot):
    channel = bot.get_channel(GAME_LIST_CHANNEL_ID)
    messages = [message async for message in channel.history(limit=50)]
    games = [m.content.strip() for m in messages if m.content.strip()]
    return games


# ====== ボタン生成 ======
class GameSelect(discord.ui.View):
    def __init__(self, games):
        super().__init__(timeout=None)
        for g in games:
            self.add_item(GameButton(g))


class GameButton(discord.ui.Button):
    def __init__(self, title):
        super().__init__(label=title, style=discord.ButtonStyle.primary)
        self.title = title

    async def callback(self, interaction):
        await change_vc_name(interaction, self.title)


# ====== VC名変更処理 ======
async def change_vc_name(interaction, title):
    user = interaction.user

    if not user.voice or not user.voice.channel:
        await interaction.response.send_message("VCに入ってから押してね！", ephemeral=True)
        return

    vc = user.voice.channel

    if vc.id not in TARGET_VC_IDS:
        await interaction.response.send_message("このVCではゲーム選択は使えないよ！", ephemeral=True)
        return

    # VC名変更
    base = extract_base_name(vc.name)
    await vc.edit(name=f"{base}｜{title}")

    # 変更したよ！（1分後に消える）
    await interaction.response.send_message(
        f"VC名を **{title}** に変更したよ！",
        delete_after=60
    )


# ====== VC名のベース抽出 ======
def extract_base_name(name: str):
    separators = ["｜", "|", " ", "-", "_"]
    for sep in separators:
        if sep in name:
            return name.split(sep)[0]
    return name


# ====== 人間だけカウント（Bot除外） ======
def human_count(channel):
    return sum(1 for m in channel.members if not m.bot)


# ====== VC入退室イベント ======
bot = commands.Bot(command_prefix="/", intents=discord.Intents.all())

@bot.event
async def on_voice_state_update(member, before, after):

    # ====== VC入室（VC1 / VC2） ======
    if after.channel and after.channel.id in TARGET_VC_IDS:
        if not before.channel or before.channel.id not in TARGET_VC_IDS:
            games = await load_games(bot)
            text_channel = bot.get_channel(NOTICE_CHANNEL_ID)

            await text_channel.send(
                f"{member.display_name} がVCに入りました。ゲームを選択してね👇",
                view=GameSelect(games),
                delete_after=60
            )

    # ====== VC退出（VC1 / VC2） ======
    if before.channel and before.channel.id in TARGET_VC_IDS:
        if human_count(before.channel) == 0:
            vc = before.channel

            # VC2 の初期名なら戻さない（通知OFF維持）
            if vc.id == VC2_ID and vc.name == VC2_INITIAL_NAME:
                return

            # ゲーム名が付いている時だけ戻す
            base = extract_base_name(vc.name)
            if vc.name != base:
                await vc.edit(name=base)


# ====== Bot起動 ======
@bot.event
async def on_ready():
    print("Bot起動完了")
    await bot.tree.sync()

bot.run(TOKEN)
