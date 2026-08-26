from conf.config import Settings

from agent.base import BaseAgent


class Planner(BaseAgent):
    def __init__(self, settings: Settings):
        super().__init__(settings)
