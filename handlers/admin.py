import random
from uuid import uuid4
from aiogram import Router, F
from aiogram.types import Message, ReactionTypeEmoji
from aiogram.filters import Command

from database import User
from config import config


router = Router()


@router.message(Command("redeem"), lambda m: m.from_user.id == config.admin_id)
async def redeem(message: Message):
    msg = await message.answer("<i>Подождите...</i>")

    users = await User.filter(is_registered=True).filter(child=None).all()
    if len(users) <= 1:
        return await message.answer("Недостаточно участников для жеребьевки.")
    
    random.shuffle(users)
    
    for i in range(len(users)):
        user = users[i]
        pair = users[(i + 1) % len(users)]
        user.child = pair
        await user.save()

        m = await message.bot.send_message(
            chat_id=user.telegram_id,
            text=f"""<b>🎉 Нашел для тебя цель!</b>
            
🙂 Цель: <code>{pair.name} {pair.surname}</code> (@{pair.username})
✉️ Пожелания: <code>{pair.want.to_receive}</code>
💠 Номер шкафчика: <b>{pair.number}</b>"""
        )
        await m.pin(disable_notification=True)
        
    await msg.edit_text("Успешно, каждый получил свою пару.")


@router.message(Command("adduser"), lambda m: m.from_user.id == config.admin_id)
async def add_user(message: Message):
    user = await User.create(
        id=uuid4(),
        telegram_id=message.text.split()[1],
        username=message.text.split()[2],
        name=message.text.split()[3],
        surname=message.text.split()[4],
    )
    await message.reply("✅")


@router.message(Command("send"), lambda m: m.from_user.id == config.admin_id)
async def send_to_everyone(message: Message):
    msg = await message.answer("⏳")
    users = await User.filter(is_registered=True).all()
    for user in users:
        await message.bot.send_message(
            chat_id=user.telegram_id,
            text=message.text.replace("/send ", "")
        )
    await msg.edit_text("✅")
    

@router.message(Command("export"), lambda m: m.from_user.id == config.admin_id)
async def export_users(message: Message):
    users = await User.filter(is_registered=True).all()
    text = "<b>Список пользователей</b>\n\n"
    for user in users:
        child = await User.get(id=user.child_id)
        text += f"@{user.username} ({user.name} {user.surname}) -> @{child.username} ({child.name} {child.surname})\n"
    await message.reply(text)
