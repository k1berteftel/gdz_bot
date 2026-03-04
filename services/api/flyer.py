import asyncio

from flyerapi import Flyer
from flyerapi.flyerapi import Flyer

from config_data.config import Config, load_config

config: Config = load_config()


flyer = Flyer(config.flyer.api_key)


async def get_tasks(user_id: int, limit: int = 10) -> list[dict]:
    tasks = await flyer.get_tasks(user_id=user_id, limit=limit)
    links = []
    for task in tasks:
        task_links = task.get('links') or []
        if task.get('status') == 'incomplete' and task_links:
            links.append({
                'link': task_links[0],
                'type': 'flyer',
                'signature': task.get('signature')
            })
    return links


async def check_task(user_id: int, signature: str):
    response = await flyer.check_task(user_id, signature)

    if isinstance(response, dict):
        status = str(response.get('status', '')).lower()
    else:
        status = str(response).lower()

    print(f'flyer task check ({signature}): {status}')

    completed_statuses = {'waiting', 'completed', 'complete', 'done', 'success'}
    return status in completed_statuses


#asyncio.run(get_tasks(8005178596))
#print(asyncio.run(check_task(8005178596, 'ed6cac6e8e')))