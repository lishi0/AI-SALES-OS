from __future__ import annotations

import asyncio
import re
import zipfile
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from core.exceptions import BadRequestError


@dataclass(slots=True)
class ParsedDocument:
    document_id: str
    file_name: str
    file_type: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class DocumentParser:
    """文档解析器，支持 PDF、Word、TXT。"""

    async def parse(
        self,
        *,
        file_name: str,
        content: bytes,
        metadata: dict[str, Any] | None = None,
    ) -> ParsedDocument:
        suffix = Path(file_name).suffix.lower()
        resolved_metadata = dict(metadata or {})
        resolved_metadata["source_file_name"] = file_name

        if suffix == ".pdf":
            text = await asyncio.to_thread(self._parse_pdf, content)
            file_type = "pdf"
        elif suffix in {".docx", ".doc"}:
            text = await asyncio.to_thread(self._parse_word, content, suffix)
            file_type = "word"
        elif suffix in {".txt", ".md"}:
            text = await asyncio.to_thread(self._parse_text, content)
            file_type = "text"
        else:
            raise BadRequestError(f"unsupported file type: {suffix or 'unknown'}")

        normalized = self._normalize_text(text)
        if not normalized:
            raise BadRequestError("document content is empty after parsing")

        resolved_metadata["char_count"] = len(normalized)
        resolved_metadata["file_type"] = file_type
        return ParsedDocument(
            document_id=self._build_document_id(file_name, content),
            file_name=file_name,
            file_type=file_type,
            text=normalized,
            metadata=resolved_metadata,
        )

    def _parse_pdf(self, content: bytes) -> str:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(content))
        parts: list[str] = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return "\n".join(parts)

    def _parse_word(self, content: bytes, suffix: str) -> str:
        if suffix == ".docx":
            return self._parse_docx(content)
        return self._parse_legacy_doc(content)

    def _parse_docx(self, content: bytes) -> str:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            xml_parts: list[str] = []
            for name in archive.namelist():
                if name in {"word/document.xml"} or (
                    name.startswith("word/header") and name.endswith(".xml")
                ) or (
                    name.startswith("word/footer") and name.endswith(".xml")
                ):
                    xml_parts.append(archive.read(name).decode("utf-8", errors="ignore"))

        texts: list[str] = []
        for xml_content in xml_parts:
            root = ElementTree.fromstring(xml_content)
            texts.extend(part.strip() for part in root.itertext() if part and part.strip())
        return "\n".join(texts)

    def _parse_legacy_doc(self, content: bytes) -> str:
        # 对 .doc 做最佳努力提取，优先尝试 UTF-16LE，其次回退到 latin-1 中的可打印字符串。
        utf16_text = content.decode("utf-16le", errors="ignore")
        utf16_segments = re.findall(r"[\w\u4e00-\u9fff][\w\u4e00-\u9fff\s,.;:!?()/-]{3,}", utf16_text)
        if utf16_segments:
            return "\n".join(segment.strip() for segment in utf16_segments)

        latin_text = content.decode("latin-1", errors="ignore")
        latin_segments = re.findall(r"[A-Za-z0-9\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff\s,.;:!?()/-]{3,}", latin_text)
        return "\n".join(segment.strip() for segment in latin_segments)

    def _parse_text(self, content: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise BadRequestError("failed to decode text document")

    def _normalize_text(self, text: str) -> str:
        lines = [line.strip() for line in text.replace("\x00", " ").splitlines()]
        cleaned = [line for line in lines if line]
        return "\n".join(cleaned)

    def _build_document_id(self, file_name: str, content: bytes) -> str:
        stem = Path(file_name).stem.strip().replace(" ", "_") or "document"
        return f"{stem}_{len(content)}"
