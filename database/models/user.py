from tortoise import fields, Model


class User(Model):
    id = fields.UUIDField(pk=True)
    telegram_id = fields.BigIntField()
    username = fields.CharField(max_length=32)
    is_registered = fields.BooleanField(default=False)

    name = fields.CharField(max_length=64)
    surname = fields.CharField(max_length=64)
    number = fields.IntField(default=0)

    want_to_receive = fields.CharField(max_length=256, default="")

    child = fields.ForeignKeyField("models.User", related_name="parents", null=True)

    class Meta:
        table = "users"

    @classmethod
    async def get_user(cls, telegram_id: int) -> 'User':
        return await cls.get(telegram_id=telegram_id)

    @classmethod
    async def set_child(cls, child: 'User') -> bool:
        if cls.child:
            return False
        cls.child = child
        await cls.save()
        return True
    
    @classmethod
    async def activate_user(cls):
        cls.is_registered = True
        await cls.save()
    