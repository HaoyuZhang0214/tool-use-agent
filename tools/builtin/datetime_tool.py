from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from tools.base import BaseTool, ToolResult
from tools.registry import registry


@registry.register
class DateTimeTool(BaseTool):
    name = "datetime"
    description = "Get the current date and time, optionally in a specific timezone."
    parameters = {
        "type": "object",
        "properties": {
            "timezone": {
                "type": "string",
                "description": "IANA timezone name, e.g. 'Asia/Shanghai'. Defaults to UTC.",
            },
            "format": {
                "type": "string",
                "description": "strftime format string. Defaults to ISO format.",
            },
        },
        "required": [],
    }

    async def execute(self, **kwargs: Any) -> ToolResult:
        tz_name = kwargs.get("timezone", "UTC")
        fmt = kwargs.get("format")
        try:
            tz = ZoneInfo(tz_name)
            now = datetime.now(tz)
            output = now.strftime(fmt) if fmt else now.isoformat()
            return ToolResult(success=True, output=output)
        except Exception as exc:
            now = datetime.now(timezone.utc)
            return ToolResult(
                success=False,
                output=now.isoformat(),
                error=f"Invalid timezone '{tz_name}': {exc}",
            )
