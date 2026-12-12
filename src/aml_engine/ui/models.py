"""Pydantic models mirroring the AI SDK UI component contracts.

Every React component in the original library consumes one of these;
the FastAPI/MCP backend emits them as JSON, the NiceGUI layer renders them.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


class ToolState(str, Enum):
    APPROVAL_REQUESTED = "approval-requested"
    APPROVAL_RESPONDED = "approval-responded"
    INPUT_AVAILABLE = "input-available"
    INPUT_STREAMING = "input-streaming"
    OUTPUT_AVAILABLE = "output-available"
    OUTPUT_DENIED = "output-denied"
    OUTPUT_ERROR = "output-error"


class TestStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RUNNING = "running"


class QueueItemStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"


class PlanModel(BaseModel):
    title: str
    description: str
    is_streaming: bool = False
    steps: list[str] = Field(default_factory=list)


class ReasoningModel(BaseModel):
    content: str = ""
    is_streaming: bool = False
    duration_seconds: int | None = None
    default_open: bool | None = None


class ToolPart(BaseModel):
    type: str
    state: ToolState
    input: dict[str, Any] = Field(default_factory=dict)
    output: Any | None = None
    error_text: str | None = None
    tool_name: str | None = None


class TaskItemModel(BaseModel):
    label: str
    files: list[str] = Field(default_factory=list)


class TaskModel(BaseModel):
    title: str
    items: list[TaskItemModel] = Field(default_factory=list)
    default_open: bool = True


class SourceModel(BaseModel):
    title: str
    href: str


class PromptSubmission(BaseModel):
    text: str


class PromptStatus(str, Enum):
    IDLE = "idle"
    SUBMITTED = "submitted"
    STREAMING = "streaming"


class QueueMessagePart(BaseModel):
    type: str
    text: str | None = None
    url: str | None = None
    filename: str | None = None
    media_type: str | None = None


class QueueMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    parts: list[QueueMessagePart] = Field(default_factory=list)


class QueueTodo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str | None = None
    status: QueueItemStatus = QueueItemStatus.PENDING


class SnippetModel(BaseModel):
    code: str
    label: str | None = None


class SchemaParameter(BaseModel):
    name: str
    type: str
    required: bool = False
    description: str | None = None
    location: Literal["path", "query", "header"] | None = None


class SchemaProperty(BaseModel):
    name: str
    type: str
    required: bool = False
    description: str | None = None
    properties: list["SchemaProperty"] = Field(default_factory=list)
    items: "SchemaProperty | None" = None


class SchemaDisplayModel(BaseModel):
    method: HttpMethod
    path: str
    description: str | None = None
    parameters: list[SchemaParameter] = Field(default_factory=list)
    request_body: list[SchemaProperty] = Field(default_factory=list)
    response_body: list[SchemaProperty] = Field(default_factory=list)


class StackFrame(BaseModel):
    raw: str
    function_name: str | None = None
    file_path: str | None = None
    line_number: int | None = None
    column_number: int | None = None
    is_internal: bool = False


class ParsedStackTrace(BaseModel):
    error_type: str | None = None
    error_message: str
    frames: list[StackFrame] = Field(default_factory=list)
    raw: str


class TestResultsSummaryModel(BaseModel):
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    total: int = 0
    duration_ms: int | None = None


class TestCaseModel(BaseModel):
    name: str
    status: TestStatus
    duration_ms: int | None = None
    error_message: str | None = None
    error_stack: str | None = None


class TestSuiteModel(BaseModel):
    name: str
    status: TestStatus
    tests: list[TestCaseModel] = Field(default_factory=list)


class SuggestionModel(BaseModel):
    text: str


class GuardrailViolation(BaseModel):
    kind: Literal["tipping_off", "guilt_determination", "raw_pii", "output_too_large"]
    detail: str


class AgentResult(BaseModel):
    agent: str
    status: Literal["ok", "error", "blocked"]
    started_at: datetime
    duration_ms: int
    output: dict[str, Any] = Field(default_factory=dict)
    violations: list[GuardrailViolation] = Field(default_factory=list)


SchemaProperty.model_rebuild()

# ---------- Chain of thought ----------

class ChainStepStatus(str, Enum):
    COMPLETE = "complete"
    ACTIVE = "active"
    PENDING = "pending"


class ChainSearchResult(BaseModel):
    label: str
    href: str | None = None


class ChainStep(BaseModel):
    label: str
    description: str | None = None
    icon: str = "circle"
    status: ChainStepStatus = ChainStepStatus.COMPLETE
    search_results: list[ChainSearchResult] = Field(default_factory=list)


class ChainImage(BaseModel):
    src: str
    caption: str | None = None


class ChainOfThoughtModel(BaseModel):
    steps: list[ChainStep] = Field(default_factory=list)
    images: list[ChainImage] = Field(default_factory=list)
    default_open: bool = False


# ---------- Confirmation (HITL) ----------

class ToolApproval(BaseModel):
    id: str
    approved: bool | None = None
    reason: str | None = None


# ---------- Inline citation ----------

class CitationSource(BaseModel):
    title: str | None = None
    url: str | None = None
    description: str | None = None
    quote: str | None = None


class InlineCitationModel(BaseModel):
    sources: list[CitationSource] = Field(min_length=1)


# ---------- Message + branches ----------

class MessageBranch(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    content: str


class MessageModel(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    branches: list[MessageBranch] = Field(default_factory=list)
    active_branch: int = 0


# ---------- Context usage ----------

class ContextUsageModel(BaseModel):
    used_tokens: int
    max_tokens: int
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    cache_tokens: int = 0
    model_id: str | None = None
    cost_usd_total: float | None = None


# ---------- Code block ----------

class CodeBlockModel(BaseModel):
    code: str
    language: str = "text"
    filename: str | None = None
    show_line_numbers: bool = False


# ---------- File tree ----------

class FileTreeNode(BaseModel):
    path: str
    name: str
    is_folder: bool = False
    children: list["FileTreeNode"] = Field(default_factory=list)
    icon: str | None = None


# ---------- Checkpoint ----------

class CheckpointModel(BaseModel):
    label: str
    tooltip: str | None = None


# ---------- Model selector ----------

class ModelOption(BaseModel):
    provider: str
    model_id: str
    name: str
    description: str | None = None


# ---------- Environment variables ----------

class EnvVar(BaseModel):
    name: str
    value: str
    required: bool = False


# ---------- Commit / case change ----------

class CommitFile(BaseModel):
    path: str
    status: Literal["added", "modified", "deleted", "renamed"] = "modified"
    additions: int = 0
    deletions: int = 0


class CommitModel(BaseModel):
    hash: str
    message: str
    author: str
    author_initials: str
    date: datetime
    files: list[CommitFile] = Field(default_factory=list)


# ---------- Image ----------

class ImageModel(BaseModel):
    base64: str
    media_type: str = "image/png"
    alt: str = ""


FileTreeNode.model_rebuild()

# ---------- Agent (multi-agent visibility) ----------

class AgentToolSchema(BaseModel):
    name: str
    description: str = ""
    input_schema: dict[str, Any] = Field(default_factory=dict)


class AgentOutputSchema(BaseModel):
    name: str = "Output"
    typescript: str = ""


class AgentModel(BaseModel):
    name: str
    model: str | None = None
    instructions: str | None = None
    tools: list[AgentToolSchema] = Field(default_factory=list)
    output_schema: AgentOutputSchema | None = None
    status: Literal["pending", "running", "ok", "error", "blocked"] = "ok"
    duration_ms: int | None = None


# ---------- Artifact (SAR/STR draft deliverable) ----------

class ArtifactModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str | None = None
    content: str = ""
    content_type: Literal["markdown", "text", "json", "pdf_url"] = "markdown"
    status: Literal["draft", "pending_review", "approved", "rejected", "filed"] = "draft"
    downloadable_url: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ArtifactAction(BaseModel):
    id: str
    label: str
    icon: str = "open_in_new"
    tooltip: str | None = None
    kind: Literal["primary", "secondary", "danger"] = "secondary"


# ---------- Attachments (evidence) ----------

class AttachmentMediaCategory(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    SOURCE = "source"
    UNKNOWN = "unknown"


class AttachmentVariant(str, Enum):
    GRID = "grid"
    INLINE = "inline"
    LIST = "list"


class AttachmentModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    filename: str
    media_type: str = "application/octet-stream"
    url: str | None = None
    title: str | None = None
    size_bytes: int | None = None
    source: Literal["file", "source-document"] = "file"

    @property
    def category(self) -> AttachmentMediaCategory:
        if self.source == "source-document":
            return AttachmentMediaCategory.SOURCE
        m = self.media_type
        if m.startswith("image/"):
            return AttachmentMediaCategory.IMAGE
        if m.startswith("video/"):
            return AttachmentMediaCategory.VIDEO
        if m.startswith("audio/"):
            return AttachmentMediaCategory.AUDIO
        if m.startswith("application/") or m.startswith("text/"):
            return AttachmentMediaCategory.DOCUMENT
        return AttachmentMediaCategory.UNKNOWN

    @property
    def label(self) -> str:
        if self.source == "source-document":
            return self.title or self.filename or "Source"
        return self.filename or ("Image" if self.category == AttachmentMediaCategory.IMAGE else "Attachment")


# ---------- Audio evidence ----------

class AudioEvidenceModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = "Audio evidence"
    src: str | None = None
    base64: str | None = None
    media_type: str = "audio/mpeg"
    duration_seconds: float | None = None

    @property
    def url(self) -> str | None:
        if self.src:
            return self.src
        if self.base64:
            return f"data:{self.media_type};base64,{self.base64}"
        return None
