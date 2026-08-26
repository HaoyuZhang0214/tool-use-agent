from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolResult
from tools.registry import registry

MAX_FILE_SIZE = 32_768


@registry.register
class FileReaderTool(BaseTool):
    name = "file_reader"
    description = "Read the contents of a text file from the project workspace."
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path to the file within the workspace.",
            }
        },
        "required": ["path"],
    }

    async def execute(self, **kwargs: Any) -> ToolResult:
        rel_path = kwargs.get("path", "")
        try:
            file_path = Path(rel_path).resolve()
            workspace = Path.cwd().resolve()
            if not str(file_path).startswith(str(workspace)):
                return ToolResult(success=False, output="", error="Access denied: path outside workspace")
            if not file_path.exists():
                return ToolResult(success=False, output="", error=f"File not found: {rel_path}")
            if file_path.stat().st_size > MAX_FILE_SIZE:
                return ToolResult(success=False, output="", error="File too large (max 32KB)")
            content = file_path.read_text(encoding="utf-8")
            return ToolResult(success=True, output=content)
        except Exception as exc:
            return ToolResult(success=False, output="", error=str(exc))
