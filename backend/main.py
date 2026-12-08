import logging as lg
import sys

import fastapi as fa

import config.config as cn
import database.database as db
from routers.chat import chat_router
from routers.optimize import optimize_router
from routers.performance import performance_router
from routers.score import score_router
from services.rag import make_ragdb

lg.basicConfig(
    level=lg.INFO,
    format="%(asctime)s - [%(name)s] - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
    handlers=[lg.StreamHandler(sys.stdout)],
)
log = lg.getLogger(__name__)

if __name__ == "__main__":
    log.info("main is a server and should not be run as main")

else:
    log.info("Starting backend")
    db.make_database()
    cn.make_scoring()
    make_ragdb()
    log.info("Database ready")
    app = fa.FastAPI()
    app.include_router(performance_router)
    app.include_router(score_router)
    app.include_router(optimize_router)
    app.include_router(chat_router)
    log.info("Server started")
