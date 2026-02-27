import logging

from redis import Redis
from rq import Connection, Queue, Worker

from app.config import get_settings

logging.basicConfig(level=logging.INFO)


def run_worker() -> None:
    settings = get_settings()
    redis_conn = Redis.from_url(settings.redis_url)
    with Connection(redis_conn):
        worker = Worker([Queue('default')])
        worker.work()


if __name__ == '__main__':
    run_worker()
