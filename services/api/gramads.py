import asyncio

import aiohttp

from config_data.config import Config, load_config

config: Config = load_config()


async def get_views(chat_id: int):
    url = "https://api.gramads.net/ad/SendPost"
    headers = {
        "Authorization": f"bearer {config.gramads.api_key}",
        "Content-Type": "application/json"
    }
    payload = {"SendToChatId": chat_id}
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload) as resp:
            if not resp.ok:
                return False
            data = await resp.text()
            print(data)


#asyncio.run(get_views(8005178596))