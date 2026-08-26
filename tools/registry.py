from typing import Type

from tools.base import BaseTool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool_cls: Type[BaseTool]) -> Type[BaseTool]:
        tool = tool_cls()
        self._tools[tool.name] = tool
        return tool_cls

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def to_openai_schemas(self) -> list[dict]:
        return [tool.to_openai_schema() for tool in self._tools.values()]


registry = ToolRegistry()
