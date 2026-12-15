from tortoise import Model, fields

NO_DORMITORY_VALUE = "Не живёт в общежитии"

COURSE_GROUP_FRESHMAN = "freshman"
COURSE_GROUP_OTHER = "other"

COURSE_GROUP_LABELS = {
    COURSE_GROUP_FRESHMAN: "1 курс (пекусы)",
    COURSE_GROUP_OTHER: "Остальные курсы",
}


class User(Model):
    id = fields.UUIDField(pk=True)
    telegram_id = fields.BigIntField(unique=True)
    username = fields.CharField(max_length=64, null=True, default=None)
    email = fields.CharField(max_length=255, null=True, unique=True, default=None)
    is_registered = fields.BooleanField(default=False)

    name = fields.CharField(max_length=64)
    surname = fields.CharField(max_length=64, default="")

    course_group = fields.CharField(max_length=16, null=True, default=None)
    dormitory = fields.CharField(max_length=128, null=True, default=None)
    room_number = fields.CharField(max_length=32, null=True, default=None)
    want_to_receive = fields.TextField(default="")

    child = fields.ForeignKeyField(
        "models.User",
        related_name="parents",
        null=True,
        on_delete=fields.SET_NULL,
    )

    class Meta:
        table = "users"

    @property
    def full_name(self) -> str:
        return f"{self.name} {self.surname}".strip()

    @property
    def display_username(self) -> str:
        return f"@{self.username}" if self.username else "без username"

    @property
    def course_group_label(self) -> str:
        if self.course_group is None:
            return "не указан"
        return COURSE_GROUP_LABELS.get(self.course_group, self.course_group)

    def format_location(self) -> str:
        if self.dormitory is None:
            return "не указано"
        if self.dormitory == NO_DORMITORY_VALUE:
            return NO_DORMITORY_VALUE
        if self.room_number:
            return f"{self.dormitory}, комн. {self.room_number}"
        return f"{self.dormitory} (комната не указана)"

    @classmethod
    async def get_by_telegram_id(cls, telegram_id: int) -> "User | None":
        return await cls.get_or_none(telegram_id=telegram_id)

    @classmethod
    async def get_santa_for(cls, recipient: "User") -> "User | None":
        return await cls.get_or_none(child_id=recipient.id)
