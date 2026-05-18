import discord
from discord import app_commands
import asyncio
import os

# ==================================================
# >>>>>>>>>>>>>>>>>>>>> НАСТРОЙКИ <<<<<<<<<<<<<<<<<<<
# ==================================================
# !!! ЗАМЕНИТЕ ЭТИ СТРОЧКИ НА СВОИ ДАННЫЕ !!!

# 1. ТОКЕН БОТА (из Discord Developer Portal)
TOKEN = 'TOKEN'

# 2. ID КАНАЛА, КУДА БУДУТ ЛЕТЕТЬ АНКЕТЫ (число, без кавычек)
CHANNEL_ID = 1506024318566400140

# 3. РОЛЬ МОДЕРАТОРОВ (кто может одобрять/отклонять)
STAFF_ROLE_ID = 1505230224810577954  # ID роли модераторов

# 4. ТЕКСТ АЙПИ (отправится в личку при одобрении)
SERVER_IP = 'ваш.айпи.сервера'
# Пример: SERVER_IP = 'play.silentpeak.ru'

# ==================================================
# ==================================================

class MyModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Анкета для входа на SilentPeak")

        self.add_item(discord.ui.TextInput(
            label="Ваш игровой ник",
            placeholder="Введите ваш ник в Minecraft",
            required=True
        ))
        self.add_item(discord.ui.TextInput(
            label="Сколько вам лет?",
            placeholder="Напишите цифрами",
            required=True
        ))
        self.add_item(discord.ui.TextInput(
            label="Откуда узнали о нас?",
            placeholder="YouTube / Друг / Реклама / Другое",
            required=True
        ))
        self.add_item(discord.ui.TextInput(
            label="Чем собираетесь заниматься на сервере?",
            placeholder="Строительство / Выживание / Общение",
            style=discord.TextStyle.paragraph,
            required=True
        ))
        self.add_item(discord.ui.TextInput(
            label="Прочитав правила, согласны ли с ними?",
            placeholder="Да / Нет",
            required=True
        ))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        nickname = self.children[0].value
        age = self.children[1].value
        how_know = self.children[2].value
        plans = self.children[3].value
        rules_agree = self.children[4].value
        
        if rules_agree.lower() not in ['да', 'yes', 'ага', '+', 'конечно', 'дс']:
            await interaction.followup.send(
                "❌ Вы не согласились с правилами. Анкета отклонена.\n"
                "Пожалуйста, прочитайте правила и отправьте анкету заново.",
                ephemeral=True
            )
            return
        
        # Создаём embed с анкетой
        embed = discord.Embed(
            title="📋 Новая анкета!",
            description=f"**От:** {interaction.user.mention} (@{interaction.user.name})",
            color=discord.Color.gold()
        )
        embed.add_field(name="🎮 Игровой ник", value=nickname, inline=False)
        embed.add_field(name="🎂 Возраст", value=age, inline=True)
        embed.add_field(name="📢 Откуда узнал?", value=how_know, inline=True)
        embed.add_field(name="🏗️ Чем будет заниматься?", value=plans, inline=False)
        embed.add_field(name="✅ Согласие с правилами", value=rules_agree, inline=True)
        embed.set_footer(text=f"ID пользователя: {interaction.user.id} | Используйте кнопки ниже для обработки")
        
        # Создаём кнопки
        view = ApplicationButtons(interaction.user.id, nickname)
        
        channel = interaction.client.get_channel(CHANNEL_ID)
        if channel:
            await channel.send(embed=embed, view=view)
            await interaction.followup.send(
                "✅ Анкета отправлена на рассмотрение! Администрация свяжется с вами.",
                ephemeral=True
            )
        else:
            print(f"Ошибка: Канал с ID {CHANNEL_ID} не найден!")
            await interaction.followup.send("❌ Ошибка: канал для анкет не найден.", ephemeral=True)


class ApplicationButtons(discord.ui.View):
    def __init__(self, applicant_id: int, minecraft_nick: str):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id
        self.minecraft_nick = minecraft_nick

    @discord.ui.button(label="✅ Принять", style=discord.ButtonStyle.success, custom_id="approve_button")
    async def approve_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Проверка прав: только модераторы (или автор, если хочешь)
        if not interaction.user.guild_permissions.administrator:
            staff_role = interaction.guild.get_role(STAFF_ROLE_ID)
            if staff_role not in interaction.user.roles:
                await interaction.response.send_message("❌ У вас нет прав для этой операции.", ephemeral=True)
                return
        
        await interaction.response.defer()
        
        # Получаем пользователя, который подал заявку
        applicant = await interaction.client.fetch_user(self.applicant_id)
        
        if applicant:
            # Отправляем IP в личку
            try:
                await applicant.send(
                    f"✅ **Ваша заявка на сервер SilentPeak одобрена!**\n\n"
                    f"🎮 **IP сервера:** `{SERVER_IP}`\n"
                    f"🔧 **Версия:** 1.21.11\n\n"
                    f"Добро пожаловать! Ждём вас на SilentPeak! 🏔️"
                )
                await interaction.followup.send(f"✅ Заявка от {applicant.mention} одобрена! Игроку отправлен IP в личные сообщения.")
            except discord.Forbidden:
                await interaction.followup.send(f"⚠️ Не удалось отправить сообщение {applicant.mention}. У пользователя закрыты личные сообщения.")
        else:
            await interaction.followup.send("❌ Не удалось найти пользователя.")
        
        # Изменяем embed: показываем, что заявка одобрена
        embed = interaction.message.embeds[0]
        embed.color = discord.Color.green()
        embed.title = "✅ ЗАЯВКА ОДОБРЕНА"
        embed.add_field(name="👤 Модератор", value=interaction.user.mention, inline=False)
        await interaction.message.edit(embed=embed, view=None)

    @discord.ui.button(label="❌ Отказать", style=discord.ButtonStyle.danger, custom_id="deny_button")
    async def deny_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Проверка прав
        if not interaction.user.guild_permissions.administrator:
            staff_role = interaction.guild.get_role(STAFF_ROLE_ID)
            if staff_role not in interaction.user.roles:
                await interaction.response.send_message("❌ У вас нет прав для этой операции.", ephemeral=True)
                return
        
        # Открываем модальное окно для указания причины отказа
        modal = DenyModal(self.applicant_id, interaction.message)
        await interaction.response.send_modal(modal)


class DenyModal(discord.ui.Modal):
    def __init__(self, applicant_id: int, message):
        super().__init__(title="Отказ в заявке")
        self.applicant_id = applicant_id
        self.message = message
        
        self.add_item(discord.ui.TextInput(
            label="Причина отказа",
            placeholder="Напишите причину отказа...",
            style=discord.TextStyle.paragraph,
            required=True
        ))
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        reason = self.children[0].value
        
        applicant = await interaction.client.fetch_user(self.applicant_id)
        
        if applicant:
            try:
                await applicant.send(
                    f"❌ **Ваша заявка на сервер SilentPeak отклонена.**\n\n"
                    f"📝 **Причина:** {reason}\n\n"
                    f"Если вы считаете, что это ошибка, вы можете подать заявку повторно."
                )
                await interaction.followup.send(f"✅ Отказ отправлен пользователю.")
            except discord.Forbidden:
                await interaction.followup.send(f"⚠️ Не удалось отправить сообщение пользователю. У него закрыты ЛС.")
        
        embed = self.message.embeds[0]
        embed.color = discord.Color.red()
        embed.title = "❌ ЗАЯВКА ОТКЛОНЕНА"
        embed.add_field(name="👤 Модератор", value=interaction.user.mention, inline=False)
        embed.add_field(name="📝 Причина отказа", value=reason, inline=False)
        await self.message.edit(embed=embed, view=None)


class MyClient(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()
        print(f"Слэш-команды синхронизированы для бота {self.user}")

    async def on_ready(self):
        print(f'✅ Бот {self.user} успешно запущен и готов к работе!')


client = MyClient()


@client.tree.command(name="anketa", description="Заполнить анкету для входа на сервер")
async def anketa(interaction: discord.Interaction):
    await interaction.response.send_modal(MyModal())


if __name__ == "__main__":
    client.run(TOKEN)