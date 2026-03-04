import datetime
from typing import Literal

from sqlalchemy import BigInteger, VARCHAR, ForeignKey, DateTime, Boolean, Column, Integer, String, func, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncAttrs


class Base(AsyncAttrs, DeclarativeBase):
    pass


class UsersTable(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    username: Mapped[str] = mapped_column(VARCHAR)
    name: Mapped[str] = mapped_column(VARCHAR)
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    premium: Mapped[bool] = mapped_column(Boolean, nullable=True)

    referral: Mapped[int] = mapped_column(BigInteger, default=None, nullable=True)
    join: Mapped[str] = mapped_column(VARCHAR, default=None, nullable=True)
    refs: Mapped[int] = mapped_column(Integer, default=0)
    earn: Mapped[int] = mapped_column(Integer, default=0)
    op: Mapped[bool] = mapped_column(Boolean, default=False)

    balance: Mapped[int] = mapped_column(Integer, default=1)
    sub: Mapped["UserSubTable"] = relationship("UserSubTable", lazy="selectin", cascade='all, delete', uselist=False)
    free_gens: Mapped[int] = mapped_column(Integer, default=1)

    active: Mapped[int] = mapped_column(Integer, default=1)
    activity: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=False), default=func.now())

    entry: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=False), default=func.now())
    last_op: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=False), nullable=True, default=None)


class UserSubTable(Base):
    __tablename__ = 'user-sub'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey('users.user_id', ondelete='CASCADE'))
    sub_id: Mapped[int] = mapped_column(BigInteger)
    days_remain: Mapped[int] = mapped_column(Integer)


class OpTable(Base):
    __tablename__ = 'op'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    chat_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(VARCHAR)
    link: Mapped[str] = mapped_column(VARCHAR)


class ViewsTable(Base):
    __tablename__ = 'views'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    msg_id: Mapped[int] = mapped_column(BigInteger)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    text: Mapped[str] = mapped_column(VARCHAR, nullable=True)
    url: Mapped[str] = mapped_column(VARCHAR, nullable=True)
    limit: Mapped[int] = mapped_column(Integer)
    views: Mapped[int] = mapped_column(Integer, default=0)


class TasksTable(Base):
    __tablename__ = 'tasks'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    chat_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(VARCHAR)
    link: Mapped[str] = mapped_column(VARCHAR)


class RequestsRateTable(Base):
    __tablename__ = 'request-rates'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    amount: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int] = mapped_column(Integer)


class SubsRateTable(Base):
    __tablename__ = 'sub-rates'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    amount: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int] = mapped_column(Integer)
    period: Mapped[str] = mapped_column(Integer)


class DeeplinksTable(Base):
    __tablename__ = 'deeplinks'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    name: Mapped[str] = mapped_column(VARCHAR)
    link: Mapped[str] = mapped_column(VARCHAR)
    divider: Mapped[float] = mapped_column(Float, default=None, nullable=True)
    entry: Mapped[int] = mapped_column(BigInteger, default=0)
    earned: Mapped[int] = mapped_column(Integer, default=0)
    today: Mapped[int] = mapped_column(Integer, default=0)
    week: Mapped[int] = mapped_column(Integer, default=0)

    gens: Mapped[int] = mapped_column(Integer, default=0)

    create: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=False), default=func.now())


class AdminsTable(Base):
    __tablename__ = 'admins'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(VARCHAR)


class SponsorsTable(Base):
    __tablename__ = 'sponsors'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(BigInteger)


class OneTimeLinksIdsTable(Base):
    __tablename__ = 'links'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    link: Mapped[str] = mapped_column(VARCHAR)


class OpSettingsTable(Base):
    __tablename__ = 'op-settings'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    mode: Mapped[Literal['subgram', 'flyer', 'static', 'combo']] = mapped_column(VARCHAR, default='combo')
    subgram_slots: Mapped[int] = mapped_column(Integer, default=2)
    flyer_slots: Mapped[int] = mapped_column(Integer, default=2)
    period: Mapped[int] = mapped_column(Integer, default=1)


class TasksSettingsTable(Base):
    __tablename__ = 'tasks-settings'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    mode: Mapped[Literal['subgram', 'flyer', 'static', 'combo']] = mapped_column(VARCHAR, default='combo')
    subgram_slots: Mapped[int] = mapped_column(Integer, default=2)
    flyer_slots: Mapped[int] = mapped_column(Integer, default=2)
    period: Mapped[int] = mapped_column(Integer, default=1)


class StaticTable(Base):
    __tablename__ = 'static'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    total: Mapped[int] = mapped_column(Integer, default=0)
    today: Mapped[int] = mapped_column(Integer, default=0)
    week: Mapped[int] = mapped_column(Integer, default=0)
    month: Mapped[int] = mapped_column(Integer, default=0)

    gens: Mapped[int] = mapped_column(Integer, default=0)

