from pathlib import PurePosixPath


def build_document_key(
    *,
    env: str,
    variant_id: int,
    source_id: int,
    document_id: int,
    document_role: str,
    file_name: str,
) -> str:
    """Build the canonical S3 object key for MaterialDB documents."""
    return str(
        PurePosixPath(env)
        / "material_variants"
        / f"variant_id={variant_id:06d}"
        / "data_sources"
        / f"source_id={source_id:06d}"
        / "documents"
        / f"document_id={document_id:06d}"
        / document_role
        / file_name
    )
