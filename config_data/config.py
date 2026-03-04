from dataclasses import dataclass

from environs import Env

'''
    При необходимости конфиг базы данных или других сторонних сервисов
'''


@dataclass
class tg_bot:
    token: str
    admin_ids: list[int]


@dataclass
class DB:
    dns: str


@dataclass
class NatsConfig:
    servers: list[str]


@dataclass
class OpenAi:
    token: str


@dataclass
class Proxy:
    login: str
    password: str
    ip: str
    port: int


@dataclass
class Subgram:
    api_key: str


@dataclass
class Flyer:
    api_key: str


@dataclass
class GramAds:
    api_key: str


@dataclass
class Config:
    bot: tg_bot
    db: DB
    nats: NatsConfig
    openai: OpenAi
    proxy: Proxy
    subgram: Subgram
    flyer: Flyer
    gramads: GramAds


def load_config(path: str | None = None) -> Config:
    env: Env = Env()
    env.read_env(path)

    return Config(
        bot=tg_bot(
            token=env('token'),
            admin_ids=list(map(int, env.list('admins')))
            ),
        db=DB(
            dns=env('dns')
        ),
        nats=NatsConfig(
            servers=env.list('nats')
        ),
        openai=OpenAi(
            token=env('openai_token')
        ),
        proxy=Proxy(
            login=env('login'),
            password=env('password'),
            ip=env('ip'),
            port=int(env('port'))
        ),
        subgram=Subgram(
            api_key=env('subgram_api_key')
        ),
        flyer=Flyer(
            api_key=env('flyer_api_key')
        ),
        gramads=GramAds(
            api_key=env('gramads_api_key')
        )
    )
