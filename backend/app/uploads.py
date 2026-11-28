"""사진 업로드 공용 검증. 크기와 실제 파일 형식(매직 바이트)을 함께 본다."""
from fastapi import HTTPException, UploadFile

MAX_BYTES = 5 * 1024 * 1024


def _is_image(content: bytes, content_type: str) -> bool:
    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if content_type == "image/webp":
        return content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    return False


async def read_image(file: UploadFile) -> bytes:
    content = await file.read(MAX_BYTES + 1)  # 메모리에서만 처리하고 저장하지 않는다
    if len(content) > MAX_BYTES:
        raise HTTPException(400, "사진이 너무 커요. 5MB 이하로 올려 주세요.")
    if not _is_image(content, file.content_type or ""):
        raise HTTPException(400, "PNG, JPG, WEBP 사진만 올릴 수 있어요.")
    return content
