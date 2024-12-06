from tortoise import BaseDBAsyncClient


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE "user" ADD "name" VARCHAR(64) NOT NULL;
        ALTER TABLE "user" ADD "surname" VARCHAR(64) NOT NULL;"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE "user" DROP COLUMN "name";
        ALTER TABLE "user" DROP COLUMN "surname";"""
